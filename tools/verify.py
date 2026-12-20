"""Verify the download contract, legacy fidelity, gallery links, PDF navigation and package isolation."""

import argparse
import base64
import hashlib
import html as markup
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import parse_qs, urlsplit
import zipfile

import fitz
from PIL import Image, ImageChops, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.catalog import (
    CHAT_SIZE, CHAT_STYLES, CHAT_TOPS, GAME_CAPTURE_NAME, HOST_INSET, HOST_SOURCES, PACKS,
    SLOT_BINDINGS, TYPE_FAMILIES, chat_rail, chat_viewport, geometry, square_legacy_host,
)
sys.path.insert(0, str(ROOT / "tools"))
from import_legacy import DEFAULT as LEGACY_ORIGIN, STREAM_SUFFIX, VIDEO_SCALE

ALLOWED = {"image_source", "scene", "window_capture", "color_source", "browser_source", "text_gdiplus"}
CHAT_DIR = ROOT / "Streaming" / "chat"
CHAT_FILES = ("widget.html", "widget.css", "widget.js", "SETUP.txt")
ART_DIR = ROOT / "Streaming" / "art"
ITEM_KEYS = ("name", "source_uuid", "visible", "locked", "align", "bounds_type", "bounds_align",
             "crop_left", "crop_top", "crop_right", "crop_bottom", "rot", "id")


def check_legacy(data):
    """Compare the shipped collection with the creator's original files, item by item."""
    snapshot = json.loads((ROOT / "Streaming" / "legacy" / "kardboard-code.json").read_text(encoding="utf-8"))
    by_uuid = {s["uuid"]: s for s in data["sources"]}
    for src in snapshot["sources"]:
        expected = src
        if src["id"] == "scene":
            expected_items = [
                square_legacy_host(it) if it["name"] in HOST_SOURCES else it
                for it in src["settings"]["items"]
            ]
            expected = {**src, "settings": {**src["settings"], "items": expected_items}}
        assert by_uuid[src["uuid"]] == expected, src["name"]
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
                if want["name"] in HOST_SOURCES:
                    same = set(ITEM_KEYS) - {"align", "bounds_type", "bounds_align"}
                    assert all(got[k] == want[k] for k in same if k in want), (src["name"], want["name"])
                    check_square_host(got)
                    compared += 1
                    continue
                assert all(got[k] == want[k] for k in ITEM_KEYS if k in want), (src["name"], want["name"])
                for k in ("pos", "scale", "bounds"):
                    for axis in ("x", "y"):
                        assert abs(got[k][axis] - want[k][axis] * factor) < 1e-3, (src["name"], want["name"], k)
                compared += 1
    assert [s["name"] for s in data["scene_order"][:len(snapshot["scene_order"])]] == snapshot["scene_order"]
    return compared


def check_square_host(item):
    side = item["bounds"]["x"]
    assert 0 < side == item["bounds"]["y"], item["name"]
    assert item["bounds_type"] == 3 and item["bounds_crop"], item["name"]
    assert item["align"] == 5 and item["bounds_align"] == 0, item["name"]
    assert 0 <= item["pos"]["x"] <= 1920 - side and 0 <= item["pos"]["y"] <= 1080 - side, item["name"]


def check_card(z, prefix, src, rect, portrait=None):
    asset = src["settings"]["file"].replace("__GALLERY_ASSETS__", "assets")
    with Image.open(io.BytesIO(z.read(prefix + asset))) as host:
        assert host.size == rect[2:] and host.width == host.height, src["name"]
        assert host.convert("RGBA").getchannel("A").getextrema() == (255, 255), src["name"]
        if portrait is not None:
            interior = host.crop((HOST_INSET, HOST_INSET, host.width - HOST_INSET, host.height - HOST_INSET))
            expected = ImageOps.fit(portrait, interior.size, Image.Resampling.LANCZOS)
            assert ImageChops.difference(interior.convert("RGB"), expected).getbbox() is None, src["name"]


def check_gaming(z, prefix, data, lookup, scenes):
    assert data["current_program_scene"] == "Starting Soon"
    assert data["current_transition"] == "Cut"
    assert "DesktopAudioDevice1" not in data and "AuxAudioDevice1" not in data
    assert {src["id"] for src in lookup.values()} == {"scene", "image_source", "game_capture", "browser_source"}
    game, = (src for src in lookup.values() if src["id"] == "game_capture")
    assert game["name"] == GAME_CAPTURE_NAME
    assert game["settings"] == {
        "capture_mode": "window", "window": "", "priority": 1,
        "capture_cursor": False, "capture_overlays": False, "capture_audio": False,
    }
    layouts = {
        "Gameplay Clean": ["image_source", "game_capture"],
        "Gameplay + Facecam": ["image_source", "game_capture", "image_source"],
        "Gameplay + Chat": ["image_source", "game_capture"],
    }
    for key, name, *_ in PACKS["gaming"]["scenes"]:
        items = scenes[name]["settings"]["items"]
        kinds = [lookup[it["source_uuid"]]["id"] for it in items]
        if key in CHAT_TOPS["gaming"]:
            assert kinds[-1] == "browser_source", name
            items, kinds = items[:-1], kinds[:-1]
        assert kinds == layouts.get(name, ["image_source"]), name
        assert lookup[items[0]["source_uuid"]]["settings"]["file"] == f"__GALLERY_ASSETS__/{key}-stage.jpg", name
        assert [it["visible"] for it in items] == [kind == "image_source" for kind in kinds], name
        assert all(it["locked"] == it["visible"] for it in items), name
        if name in layouts:
            capture = items[1]
            assert capture["source_uuid"] == game["uuid"], name
            rect = (28, 117, 1504, 846) if name == "Gameplay + Chat" else (0, 0, 1920, 1080)
            assert capture["pos"] == dict(zip(("x", "y"), rect[:2])), name
            assert capture["bounds"] == dict(zip(("x", "y"), rect[2:])) and capture["bounds_type"] == 2, name
            assert not any(capture[f"crop_{side}"] for side in ("left", "top", "right", "bottom")), name
        if name == "Gameplay + Facecam":
            frame = items[2]
            asset = lookup[frame["source_uuid"]]
            assert asset["settings"]["file"] == "__GALLERY_ASSETS__/gameplay-facecam-frame.png"
            assert frame["pos"] == {"x": 28, "y": 716} and frame["bounds_type"] == 0
            check_card(z, prefix, asset, (28, 716, 336, 336))


def check_chat(slug, pack, lookup, scenes):
    chat, = (src for src in lookup.values() if src["id"] == "browser_source" and src["name"].endswith(" / Live Chat"))
    settings = chat["settings"]
    assert settings["url"] == "" and not settings["is_local_file"] and "local_file" not in settings
    assert (settings["width"], settings["height"]) == CHAT_SIZE
    assert not settings["shutdown"] and not settings["restart_when_active"]
    assert chat["muted"] and settings["reroute_audio"] and settings["webpage_control_level"] == 0
    crop, = chat["filters"]
    assert crop["id"] == "crop_filter" and crop["enabled"]
    assert crop["settings"] == {"relative": False, "left": 0, "top": 0, "cx": 312, "cy": 552}

    visited = set()
    for key, name, _, _, _, slots, _ in pack["scenes"]:
        items = scenes[name]["settings"]["items"]
        refs = [it for it in items if it["source_uuid"] == chat["uuid"]]
        rail = chat_rail(slug, key)
        if rail is None:
            assert not refs, name
            continue
        visited.add(key)
        ref, = refs
        assert ref == items[-1] and not ref["visible"] and ref["locked"], name
        x, y, w, h = chat_viewport(rail)
        assert ref["pos"] == {"x": x, "y": y}, name
        assert ref["bounds"] == {"x": w, "y": h} and ref["bounds_type"] == 2, name
        x, y, w, h = rail
        assert 0 <= x < x + w <= 1920 and 0 <= y < y + h <= 1080, name
        captures, host = geometry(slug, key, slots)
        for left, top, width, height in captures + ([host] if host else []):
            assert x + w <= left or left + width <= x or y + h <= top or top + height <= y, name
    assert visited == set(CHAT_TOPS[slug]), slug


def versioned_url(out, path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    return f"{path.relative_to(out).as_posix()}?v={digest}"


def check_widget_css(css, gaming):
    common = (CHAT_DIR / "widget.css").read_text(encoding="utf-8").encode()
    css = css.replace(b"\r\n", b"\n")
    if gaming:
        font = base64.b64encode((ART_DIR / "Oxanium.ttf").read_bytes())
        assert css.startswith(b'@font-face { font-family: Oxanium;')
        assert b"data:font/ttf;base64," + font in css and css.endswith(common)
    else:
        assert css == common


def check_gallery(out, html):
    streaming = html.split('<section id="streaming"', 1)[1].split('id="recording"', 1)[0]
    cards = re.findall(r'<a class="collection-card" id="([^"]+)" href="([^"]+)"', streaming)
    preview_only = {"arc", "arc-workshop"} if (out / "arc" / "index.html").is_file() else set()
    assert len(cards) == len(PACKS) + len(preview_only) and {slug for slug, _ in cards} == PACKS.keys() | preview_only
    assert "<article" not in html, "The landing page lists collections, not individual scenes."
    pages = {}
    for slug, href in cards:
        page = out / slug / "index.html"
        assert href == versioned_url(out, page), slug
        if slug in preview_only:
            detail = page.read_text(encoding="utf-8")
            assert detail.count("<article id=") == 10 and detail.count("YouTube example") == detail.count("Twitch example") == 10
            assert "download" not in detail and f"../vertical/{slug}/index.html" in detail
            for still in page.parent.glob("*.webp"):
                assert versioned_url(page.parent, still) in detail
                with Image.open(still) as image:
                    assert image.size == (1280, 720) and not image.info.keys() & {"exif", "xmp", "icc_profile"}
            continue
        font = markup.escape(TYPE_FAMILIES[PACKS[slug]["typeface"]])
        assert f'--collection-font: {font}' in streaming.split(f'id="{slug}"', 1)[1].split(">", 1)[0], slug
        pages[slug] = page.read_text(encoding="utf-8")
        assert f'<h1>{markup.escape(PACKS[slug]["name"])}</h1>' in pages[slug], slug
        assert 'href="../index.html#collections"' in pages[slug], slug
        assert f'href="../{versioned_url(out, out / "gallery.css")}"' in pages[slug], slug
    assert 'No dedicated recording collections are published yet.' in html
    assert versioned_url(out, out / "chat-preview.html") in html
    assert versioned_url(out, out / "gallery.css") in html
    demo = (out / "chat-preview.html").read_text(encoding="utf-8")
    assert "__STAGE_" not in demo
    data = json.loads(demo.split('id="scene-data">', 1)[1].split("</script>", 1)[0])
    scenes = {scene["id"]: scene for scene in data["scenes"]}
    expected = {f"{slug}-{path.stem}" for slug in PACKS for path in (out / slug).glob("*.webp")}
    assert len(data["scenes"]) == len(scenes) and scenes.keys() == expected
    assert data["default"] in scenes and set(data["messages"]) == {"twitch", "youtube"}
    for slug, page in pages.items():
        ids = re.findall(r'<article id="([^"]+)">', page)
        expected_ids = {id_ for id_ in expected if id_.startswith(f"{slug}-")}
        assert set(ids) == expected_ids and len(ids) == len(expected_ids), slug
    demo_url = versioned_url(out, out / "chat-preview.html")
    for id_, scene in scenes.items():
        slug = next(slug for slug in PACKS if id_.startswith(f"{slug}-"))
        detail = pages[slug]
        assert f'<option value="{id_}">' in demo, id_
        assert set(scene["stills"]) == {"twitch", "youtube"}, id_
        ready = any(id_ == f"{slug}-{key}" for slug in PACKS for key in CHAT_TOPS[slug])
        assert bool(scene["style"]) == ready, id_
        urls = {scene["art"], *scene["stills"].values()}
        assert len(urls) == (3 if ready else 1), id_
        for url in urls:
            path = out / url.split("?", 1)[0]
            assert path.resolve().is_relative_to(out.resolve()) and url == versioned_url(out, path), url
            with Image.open(path) as preview:
                assert preview.size == (1280, 720), url
                preview.verify()
        for platform in scene["stills"]:
            target = f"{demo_url}&scene={id_}&platform={platform}"
            assert f'href="../{markup.escape(target)}"' in detail, target
        assert f'src="../{scene["stills"]["twitch"]}"' in detail, id_
    for path in ("gallery.css", "chat-preview.css", "chat-preview.js", "chat-widget.css", "chat-widget.js"):
        assert versioned_url(out, out / path) in demo, path
    check_widget_css((out / "chat-widget.css").read_bytes(), gaming=True)
    for dest, source in (("chat-widget.js", CHAT_DIR / "widget.js"), ("chat-font-license.txt", ART_DIR / "OFL-Oxanium.txt")):
        assert (out / dest).read_bytes() == source.read_text(encoding="utf-8").encode(), dest
    font = out / "Oxanium.ttf"
    assert font.read_bytes() == (ART_DIR / font.name).read_bytes()
    assert versioned_url(out, font) in (out / "gallery.css").read_text(encoding="utf-8")
    return pages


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
        _, accent, row = CHAT_STYLES[slug]
        for name in CHAT_FILES:
            path = f"chat/{name}"
            expected.add(path)
            if name == "widget.css":
                check_widget_css(z.read(prefix + path), gaming=slug == "gaming")
                continue
            content = (CHAT_DIR / name).read_bytes()
            if name == "widget.html":
                face = markup.escape(TYPE_FAMILIES[pack["typeface"]])
                content = (content.replace(b"__CHAT_ACCENT__", accent.encode()).replace(b"__CHAT_ROW__", row.encode())
                           .replace(b"__CHAT_FACE__", face.encode()))
            assert z.read(prefix + path) == content, path
        if slug == "gaming":
            expected.add("chat/OFL-Oxanium.txt")
            assert z.read(prefix + "chat/OFL-Oxanium.txt") == (ART_DIR / "OFL-Oxanium.txt").read_bytes()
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
        check_chat(slug, pack, lookup, scenes)
        if slug == "gaming":
            check_gaming(z, prefix, data, lookup, scenes)
            exclude = re.compile(r"KardboardCode|\bKC\b|VTuber|PNGTuber", flags=re.I)
            assert not exclude.search(text)
            assert not exclude.search(z.read(prefix + "START-HERE.txt").decode())
        else:
            with Image.open(ART_DIR / "avatar.png") as image:
                portrait = image.convert("RGB")
        for key, name, _, _, _, slots, _ in ([] if slug == "gaming" else pack["scenes"]):
            items = scenes[name]["settings"]["items"]
            if key in CHAT_TOPS[slug]:
                items = items[:-1]
            n = len(slots)
            kinds = [lookup[i["source_uuid"]]["id"] for i in items]
            assert kinds[0] == kinds[n + 1] == "image_source", name
            captures, avatar_rect = geometry(slug, key, slots)
            assert all(y == 28 for _, y, _, _ in captures), name
            check_card(z, prefix, lookup[items[n + 1]["source_uuid"]], avatar_rect, portrait)
            assert all(k == "window_capture" for k in kinds[1:n + 1] + kinds[n + 2:]), name
            for idx, it in enumerate(items):
                shown = idx in (0, n + 1)
                assert it["visible"] == it["locked"] == shown, (name, it["name"])
                if not shown:
                    assert it["pos"]["x"] + it["bounds"]["x"] <= 1920 and it["pos"]["y"] + it["bounds"]["y"] <= 1080
            bound = [i["name"] for i in items[1:n + 1]]
            for live in items[n + 2:]:
                check_square_host(live)
                x, y, side, _ = avatar_rect
                assert live["bounds"]["x"] == side - 2 * HOST_INSET, name
                assert live["pos"] == {"x": x + HOST_INSET, "y": y + HOST_INSET}, name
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
            assert len(pdf) == len(order) + 3
            assert len(pdf.get_toc()) == len(pdf)
            assert sorted(link["page"] for link in pdf[0].get_links()) == list(range(1, len(order) + 2))
            assert "Connect live chat" in pdf[len(order) + 1].get_text()
            assert len(pdf[len(order) + 1].get_images()) == 1
            for idx, page in enumerate(pdf):
                if slug == "gaming":
                    assert not exclude.search(page.get_text()), idx
                if 0 < idx <= len(order):
                    assert order[idx - 1] in page.get_text(), order[idx - 1]
                    assert len(page.get_images()) == 1
                    links = [parse_qs(urlsplit(link["uri"]).query) for link in page.get_links() if link["kind"] == fitz.LINK_URI]
                    assert sorted(q["platform"][0] for q in links) == ["twitch", "youtube"], order[idx - 1]
                    example_id, = {q["scene"][0] for q in links}
                    assert example_id.startswith(f"{slug}-") and f'id="{example_id}"' in html
                if idx:
                    assert [link["page"] for link in page.get_links() if link["kind"] == fitz.LINK_GOTO] == [0]
                for block in page.get_text("blocks"):
                    assert page.rect.contains(fitz.Rect(block[:4])), (slug, idx, block)
        for webp in dest.glob("*.webp"):
            url = versioned_url(out, webp)
            assert f'href="../{url}"' in html, url
            with Image.open(webp) as preview:
                assert preview.size == (1280, 720)
                preview.verify()
        assert len(list(dest.glob("*.webp"))) == len(order)
        for file in (archive, path):
            url = versioned_url(out, file)
            assert f'href="../{url}"' in html, url
    extra = f", {compared} original items checked including square VTuber transforms" if compared else ""
    print(f"{slug}: {len(order)} scenes, package, PDF and gallery verified{extra}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    html = (args.out / "index.html").read_text(encoding="utf-8")
    pages = check_gallery(args.out, html)
    for slug, pack in PACKS.items():
        verify(args.out, slug, pack, pages[slug])
