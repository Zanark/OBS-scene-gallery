"""Verify the download contract, legacy fidelity, gallery links, PDF navigation and package isolation."""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.catalog import GAME_CAPTURE_NAME, PACKS, SLOT_BINDINGS, geometry
sys.path.insert(0, str(ROOT / "tools"))
from import_legacy import DEFAULT as LEGACY_ORIGIN, STREAM_SUFFIX, VIDEO_SCALE

ALLOWED = {"image_source", "scene", "window_capture", "color_source", "browser_source", "text_gdiplus"}
ITEM_KEYS = ("name", "source_uuid", "visible", "locked", "align", "bounds_type", "bounds_align",
             "crop_left", "crop_top", "crop_right", "crop_bottom", "rot", "id")


def check_legacy(data):
    """Compare the shipped collection with the creator's original files, item by item."""
    snapshot = json.loads((ROOT / "legacy" / "kardboard-code.json").read_text(encoding="utf-8"))
    by_uuid = {s["uuid"]: s for s in data["sources"]}
    for src in snapshot["sources"]:
        assert by_uuid[src["uuid"]] == src, src["name"]
    for key, value in snapshot["collection"].items():
        assert data[key] == value, key
    origin = {n: LEGACY_ORIGIN / f"KardboardCode_{n}.json" for n in ("Video", "Stream")}
    if not all(p.exists() for p in origin.values()):
        print("kardboard-code: original collections not on this machine; checked against the snapshot only")
        return 0
    for name, path in origin.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == snapshot["provenance"][name]["sha256"], f"{name} changed; re-run import_legacy.py"
    video, stream = (json.loads(origin[n].read_text(encoding="utf-8")) for n in ("Video", "Stream"))
    by_name = {s["name"]: s for s in data["sources"]}
    compared = 0
    for original, factor, suffix in ((video, VIDEO_SCALE, ""), (stream, 1.0, STREAM_SUFFIX)):
        for src in original["sources"]:
            if src["id"] != "scene":
                shipped = by_uuid[src["uuid"]]
                assert shipped["id"] == src["id"] and shipped["name"] == src["name"]
                assert [f["id"] for f in shipped.get("filters", [])] == [f["id"] for f in src.get("filters", [])]
                if src["id"] == "window_capture" and original is video:
                    assert shipped["settings"] == src["settings"], src["name"]
                continue
            shipped = by_name[src["name"] + suffix]
            items = shipped["settings"]["items"]
            assert len(items) == len(src["settings"]["items"]), src["name"]
            for got, want in zip(items, src["settings"]["items"]):
                assert all(got[k] == want[k] for k in ITEM_KEYS if k in want), (src["name"], want["name"])
                for k in ("pos", "scale", "bounds"):
                    for axis in ("x", "y"):
                        assert abs(got[k][axis] - want[k][axis] * factor) < 1e-3, (src["name"], want["name"], k)
                compared += 1
    assert [s["name"] for s in data["scene_order"][:len(snapshot["scene_order"])]] == snapshot["scene_order"]
    return compared


def check_card(z, prefix, src, rect):
    asset = src["settings"]["file"].replace("__GALLERY_ASSETS__", "assets")
    with Image.open(io.BytesIO(z.read(prefix + asset))) as host:
        assert host.size == rect[2:], src["name"]
        assert host.convert("RGBA").getchannel("A").getextrema() == (255, 255), src["name"]


def check_gaming(z, prefix, data, lookup, scenes):
    assert data["current_program_scene"] == "Starting Soon"
    assert data["current_transition"] == "Cut"
    assert "DesktopAudioDevice1" not in data and "AuxAudioDevice1" not in data
    assert {src["id"] for src in lookup.values()} == {"scene", "image_source", "game_capture"}
    game, = (src for src in lookup.values() if src["id"] == "game_capture")
    assert game["name"] == GAME_CAPTURE_NAME
    assert game["settings"] == {
        "capture_mode": "window", "window": "", "priority": 1,
        "capture_cursor": False, "capture_overlays": False, "capture_audio": False,
    }
    layouts = {
        "Gameplay Clean": ["image_source", "game_capture"],
        "Gameplay + Facecam": ["image_source", "game_capture", "image_source"],
    }
    for key, name, *_ in PACKS["gaming"]["scenes"]:
        items = scenes[name]["settings"]["items"]
        kinds = [lookup[it["source_uuid"]]["id"] for it in items]
        assert kinds == layouts.get(name, ["image_source"]), name
        assert lookup[items[0]["source_uuid"]]["settings"]["file"] == f"__GALLERY_ASSETS__/{key}-stage.jpg", name
        assert [it["visible"] for it in items] == [kind == "image_source" for kind in kinds], name
        assert all(it["locked"] == it["visible"] for it in items), name
        if name in layouts:
            capture = items[1]
            assert capture["source_uuid"] == game["uuid"], name
            assert capture["pos"] == {"x": 0, "y": 0}, name
            assert capture["bounds"] == {"x": 1920, "y": 1080} and capture["bounds_type"] == 2, name
            assert not any(capture[f"crop_{side}"] for side in ("left", "top", "right", "bottom")), name
        if name == "Gameplay + Facecam":
            frame = items[2]
            asset = lookup[frame["source_uuid"]]
            assert asset["settings"]["file"] == "__GALLERY_ASSETS__/gameplay-facecam-frame.png"
            assert frame["pos"] == {"x": 28, "y": 836} and frame["bounds_type"] == 0
            check_card(z, prefix, asset, (28, 836, 336, 216))


def verify(out, slug, pack, html):
    dest = out / slug
    archive = out / f"{slug}.zip"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() in html
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        prefix = f"{slug}/"
        members = {member.removeprefix(prefix) for member in z.namelist()}
        assert all(m.startswith(prefix) and ".." not in PurePosixPath(m).parts for m in z.namelist())
        raw = z.read(prefix + "collection.template")
        prepare = z.read(prefix + "Prepare.html").decode()
        assert f'link.download = "{slug}.json";' in prepare
        assert f"Join-Path $PSScriptRoot '{slug}.json'" in z.read(prefix + "Prepare-Windows.ps1").decode()
        assert json.loads(prepare.split('type="application/json">')[1].split("</script>")[0]) == json.loads(raw)
        text = raw.decode()
        assert not re.search(r"[A-Za-z]:[\\/]+Users|6klabs|https?://", text), "private path or URL leaked"
        data = json.loads(raw)
        assert data["name"] == pack["name"]
        new_names = [name for _, name, *_ in pack["scenes"]]
        order = [s["name"] for s in data["scene_order"]]
        assert order[-len(new_names):] == new_names and len(set(order)) == len(order)
        assert data["current_scene"] == data["current_program_scene"] == order[0]
        lookup = {s["uuid"]: s for s in data["sources"]}
        assert len(lookup) == len(data["sources"]) == len({s["name"] for s in data["sources"]})
        expected = {"collection.template", "Prepare.html", "Prepare-Windows.ps1", "manual.pdf", "START-HERE.txt"}
        for src in lookup.values():
            assert src["id"] in ALLOWED or (slug == "gaming" and src["id"] == "game_capture"), src["id"]
            if src["id"] == "browser_source":
                assert src["settings"].get("url", "") == ""
            if src["id"] == "image_source":
                asset = src["settings"]["file"]
                assert re.fullmatch(r"__GALLERY_ASSETS__/[a-z0-9-]+\.(jpg|png)", asset)
                expected.add(asset.replace("__GALLERY_ASSETS__", "assets"))
            if src["id"] == "scene":
                items = src["settings"]["items"]
                assert len({i["id"] for i in items}) == len(items)
                for i in items:
                    assert lookup[i["source_uuid"]]["name"] == i["name"]
        scenes = {s["name"]: s for s in data["sources"] if s["id"] == "scene"}
        assert set(scenes) == set(order)
        if slug == "gaming":
            check_gaming(z, prefix, data, lookup, scenes)
            exclude = re.compile(r"KardboardCode|\bKC\b|VTuber|PNGTuber", flags=re.I)
            assert not exclude.search(text)
            assert not exclude.search(z.read(prefix + "START-HERE.txt").decode())
        for key, name, _, _, _, slots, _ in ([] if slug == "gaming" else pack["scenes"]):
            items = scenes[name]["settings"]["items"]
            n = len(slots)
            kinds = [lookup[i["source_uuid"]]["id"] for i in items]
            assert kinds[0] == kinds[n + 1] == "image_source", name
            _, avatar_rect = geometry(slug, key, slots)
            check_card(z, prefix, lookup[items[n + 1]["source_uuid"]], avatar_rect)
            assert all(k == "window_capture" for k in kinds[1:n + 1] + kinds[n + 2:]), name
            for idx, it in enumerate(items):
                shown = idx in (0, n + 1)
                assert it["visible"] == it["locked"] == shown, (name, it["name"])
                if not shown:
                    assert it["pos"]["x"] + it["bounds"]["x"] <= 1920 and it["pos"]["y"] + it["bounds"]["y"] <= 1080
            bound = [i["name"] for i in items[1:n + 1]]
            if slug == "kardboard-code":
                assert bound == [SLOT_BINDINGS[s] for s in slots], name
                assert [i["name"] for i in items[n + 2:]] == ["VTuberFeed", "PNGTuber+"]
            else:
                assert all(lookup[i["source_uuid"]]["settings"] == {"window": ""} for i in items[1:n + 1])
        compared = check_legacy(data) if slug == "kardboard-code" else 0
        assert expected == members, expected ^ members
        path = dest / "manual.pdf"
        assert z.read(prefix + "manual.pdf") == path.read_bytes()
        with fitz.open(path) as pdf:
            assert len(pdf) == len(order) + 2
            assert len(pdf.get_toc()) == len(pdf)
            assert sorted(link["page"] for link in pdf[0].get_links()) == list(range(1, len(order) + 1))
            for idx, page in enumerate(pdf):
                if slug == "gaming":
                    assert not exclude.search(page.get_text()), idx
                if 0 < idx <= len(order):
                    assert order[idx - 1] in page.get_text(), order[idx - 1]
                    assert len(page.get_images()) == 1
                if idx:
                    assert [link["page"] for link in page.get_links()] == [0]
                for block in page.get_text("blocks"):
                    assert page.rect.contains(fitz.Rect(block[:4])), (slug, idx, block)
        for webp in dest.glob("*.webp"):
            digest = hashlib.sha256(webp.read_bytes()).hexdigest()[:16]
            url = f"{slug}/{webp.name}?v={digest}"
            assert f'href="{url}"' in html and f'src="{url}"' in html, url
            with Image.open(webp) as preview:
                assert preview.size == (1280, 720)
                preview.verify()
        assert len(list(dest.glob("*.webp"))) == len(order)
        for file in (archive, path):
            digest = hashlib.sha256(file.read_bytes()).hexdigest()[:16]
            url = f"{file.relative_to(out).as_posix()}?v={digest}"
            assert f'href="{url}"' in html, url
    extra = f", {compared} original scene items matched" if compared else ""
    print(f"{slug}: {len(order)} scenes, package, PDF and gallery verified{extra}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    html = (args.out / "index.html").read_text(encoding="utf-8")
    for slug, pack in PACKS.items():
        verify(args.out, slug, pack, html)
