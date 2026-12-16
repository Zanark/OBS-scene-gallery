"""Verify the download contract, gallery links, PDF navigation and package isolation."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catalog import PACKS


def verify(out, slug, pack, html):
    dest = out / slug
    archive = out / f"{slug}.zip"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() in html
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        prefix = f"{slug}/"
        members = {member.removeprefix(prefix) for member in z.namelist()}
        assert all(m.startswith(prefix) and ".." not in PurePosixPath(m).parts for m in z.namelist())
        data = z.read(prefix + "collection.template")
        prepare = z.read(prefix + "Prepare.html").decode()
        assert json.loads(prepare.split('type="application/json">')[1].split("</script>")[0]) == json.loads(data)
        data = json.loads(data)
        assert data["name"] == pack["name"]
        names = [name for _, name, *_ in pack["scenes"]]
        assert [s["name"] for s in data["scene_order"]] == names
        assert data["current_scene"] == data["current_program_scene"] == names[0]
        lookup = {s["uuid"]: s for s in data["sources"]}
        assert len(lookup) == len(data["sources"])
        expected = {"collection.template", "Prepare.html", "Prepare-Windows.ps1", "manual.pdf", "START-HERE.txt"}
        for src in lookup.values():
            assert src["id"] in {"image_source", "scene", "window_capture"}
            if src["id"] == "image_source":
                assert set(src["settings"]) == {"file"}
                asset = src["settings"]["file"]
                assert re.fullmatch(r"__GALLERY_ASSETS__/[a-z0-9-]+\.(jpg|png)", asset)
                expected.add(asset.replace("__GALLERY_ASSETS__", "assets"))
            if src["id"] == "scene":
                items = src["settings"]["items"]
                assert len({i["id"] for i in items}) == len(items)
                for idx, item in enumerate(items):
                    linked = lookup[item["source_uuid"]]
                    assert linked["name"] == item["name"]
                    assert item["visible"] == item["locked"] == (idx < 2)
                    assert linked["id"] == ("image_source" if idx < 2 else "window_capture")
                    if idx >= 2:
                        assert linked["settings"] == {"window": ""}
                        assert item["pos"]["x"] + item["bounds"]["x"] <= 1920
                        assert item["pos"]["y"] + item["bounds"]["y"] <= 1080
        assert expected == members
        path = dest / "manual.pdf"
        assert z.read(prefix + "manual.pdf") == path.read_bytes()
        with fitz.open(path) as pdf:
            assert len(pdf) == len(names) + 2
            assert len(pdf.get_toc()) == len(pdf)
            assert sorted(link["page"] for link in pdf[0].get_links()) == list(range(1, len(names) + 1))
            for idx, page in enumerate(pdf):
                if 0 < idx <= len(names):
                    assert names[idx - 1] in page.get_text()
                    assert len(page.get_images()) == 1
                if idx:
                    assert [link["page"] for link in page.get_links()] == [0]
                for block in page.get_text("blocks"):
                    assert page.rect.contains(fitz.Rect(block[:4])), (slug, idx, block)
        for key, *_ in pack["scenes"]:
            assert f'{slug}/{key}.webp"' in html
            with Image.open(dest / f"{key}.webp") as preview:
                assert preview.size == (1280, 720)
                preview.verify()
        for link in (f"{slug}.zip", f"{slug}/manual.pdf"):
            assert f'href="{link}"' in html
    print(f"{slug}: {len(names)} scenes, package reachability, PDF and gallery verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "docs")
    args = parser.parse_args()
    html = (args.out / "index.html").read_text(encoding="utf-8")
    for slug, pack in PACKS.items():
        verify(args.out, slug, pack, html)
