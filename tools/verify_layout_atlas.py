"""Verify the Atlas's packs, distinct scene geometry and all published content addresses."""
import argparse
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import itertools
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
import zipfile

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.layout_atlas import PACKS


class Links(HTMLParser):
    def __init__(self, path, root):
        super().__init__()
        self.path, self.root = path, root

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key not in {"href", "src"} or not value or value.startswith("#"):
                continue
            ref = urlsplit(value)
            if ref.scheme:
                assert ref.scheme == "https" and ref.hostname in {"www.twitch.tv", "www.youtube.com"}, value
                continue
            target = (self.path.parent / ref.path).resolve()
            assert target.is_relative_to(self.root) and target.is_file(), (self.path, value)
            if ref.query:
                assert ref.query == f"v={sha256(target.read_bytes()).hexdigest()[:16]}", value


def verify(root):
    all_names, signatures = set(), set()
    routes = []
    for slug, title, _, _, _, recipe in PACKS:
        target = root / "atlas" / slug
        route = []
        archive = target / f"{slug}.zip"
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            read = lambda path: z.read(f"{slug}/{path}")
            data = json.loads(read("collection.template"))
            assert json.loads(read("Prepare.html").decode().split('type="application/json">')[1].split("</script>")[0]) == data
            assert title not in all_names and data["name"] == title
            all_names.add(title)
            sources = {s["name"]: s for s in data["sources"]}
            assert len(sources) == len(data["sources"]) == len({s["uuid"] for s in sources.values()})
            assert [v["name"] for v in data["scene_order"]] == [v[0] for v in recipe]
            assert set(s["id"] for s in sources.values()) <= {"scene", "image_source", "game_capture", "window_capture", "browser_source"}
            for name, _, slots in recipe:
                items = sources[name]["settings"]["items"]
                assert [v["name"] for v in items[1:]] == [v[0] for v in slots]
                assert items[0]["visible"] and not any(v["visible"] for v in items[1:])
                bounds = []
                for it in items:
                    src = sources[it["name"]]
                    assert it["source_uuid"] == src["uuid"]
                    if src["id"] == "image_source":
                        ref = src["settings"]["file"]
                        assert ref.startswith("__GALLERY_ASSETS__/")
                        with Image.open(BytesIO(read(ref.replace("__GALLERY_ASSETS__", "assets")))) as im:
                            assert im.size == (1920,1080)
                    else:
                        x, y = it["pos"].values()
                        w, h = it["bounds"].values()
                        assert 0 <= x < x+w <= 1920 and 0 <= y < y+h <= 1080
                        assert not src["settings"].get("url") and not src["settings"].get("window")
                        bounds.append((x,y,w,h))
                signature = tuple(sorted(bounds))
                assert signature not in signatures, (slug,name,signature)
                signatures.add(signature)
                route.append(tuple(sorted((round(x/192),round(y/108),round(w/192),round(h/108)) for x,y,w,h in bounds)))
            assert read("manual.pdf") == (target/"manual.pdf").read_bytes()
        routes.append((slug,tuple(route)))
        with fitz.open(target/"manual.pdf") as pdf:
            assert pdf.page_count == 3 and len(pdf.get_toc()) == 3
            for i,page in enumerate(pdf):
                assert recipe[i][0].replace("’","'") in page.get_text()
                assert len(page.get_images()) == 1
                assert all(page.rect.contains(fitz.Rect(b[:4])) for b in page.get_text("blocks"))
        for filename in target.glob("*.webp"):
            with Image.open(filename) as im:
                assert im.size==(1280,720) and not {"exif","xmp","icc_profile"} & im.info.keys()
        assert len(list(target.glob("*.webp"))) == 9
    for (a,route_a),(b,route_b) in itertools.combinations(routes,2):
        assert len(set(route_a) & set(route_b)) <= 1, (a,b,"routes share multiple coarse compositions")
    for path in (root/"atlas").rglob("*.html"):
        Links(path,root).feed(path.read_text(encoding="utf-8"))
    assert len(signatures) == 60 and len(all_names) == 20
    print("20 distinct packs, 60 distinct layouts, 190 pairwise route comparisons, 60 PDF pages, 180 previews and all links verified.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,default=ROOT/"docs")
    verify(cli.parse_args().out.resolve())
