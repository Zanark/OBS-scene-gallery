"""Publish only flattened portrait examples and gallery metadata."""
import argparse
import hashlib
import html
from io import BytesIO
import json
from pathlib import Path
import re
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Streaming.catalog import CHAT_STYLES, PACKS, TYPE_FAMILIES

COVERS = {"certz-desk": 3, "kardboard-code": 14, "gaming": 4, "arc": 2, "arc-workshop": 2}
COUNTS = {"certz-desk": 8, "kardboard-code": 19, "gaming": 8, "arc": 10, "arc-workshop": 10}
ARC_TITLES = {"arc": "The Algorithm Arc", "arc-workshop": "The Algorithm Arc | Workshop"}
PLATFORMS = ("youtube", "twitch")


def title(slug):
    return ARC_TITLES[slug] if slug in ARC_TITLES else PACKS[slug]["name"]


def style(slug):
    if slug == "arc":
        family, accent, weight = '"Segoe UI", sans-serif', "#36D9FF", 650
    else:
        themed = "kardboard-code" if slug == "arc-workshop" else slug
        family = TYPE_FAMILIES[PACKS[themed]["typeface"]]
        accent, weight = CHAT_STYLES[themed][1], 650 if slug == "gaming" else 400
    return html.escape(f"--collection-font:{family};--collection-accent:{accent};--collection-weight:{weight}")


def text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def versioned(path, href):
    return f"{href}?v={hashlib.sha256(path.read_bytes()).hexdigest()[:16]}"


def import_previews(previews, output):
    catalog = {}
    for slug, count in COUNTS.items():
        src = previews / slug
        rows = json.loads((src / "manifest.json").read_bytes())["scenes"]
        if len(rows) != count:
            raise ValueError(f"{slug} should have {count} scenes")
        catalog[slug] = []
        for index, row in enumerate(rows, 1):
            name = row["name"]
            if not isinstance(name, str) or not re.fullmatch(r"[\w \-+/.·]{1,120}", name):
                raise ValueError(f"Unexpected public scene name: {name!r}")
            catalog[slug].append(name)
            for platform in PLATFORMS:
                relative = row["examples"][platform]
                if not re.fullmatch(rf"Previews/{index:02d}-[a-z0-9-]+-{platform}\.webp", relative):
                    raise ValueError(f"Unexpected preview path: {relative}")
                candidate = (src / relative).resolve(strict=True)
                if candidate.parent != (src / "Previews").resolve():
                    raise ValueError(f"Preview escapes designated folder: {relative}")
                with Image.open(candidate, formats=["WEBP"]) as image:
                    if image.size != (540, 960) or image.n_frames != 1:
                        raise ValueError(f"Unexpected preview format: {relative}")
                    pixels = Image.new("RGB", image.size)
                    pixels.paste(image.convert("RGB"))
                encoded = BytesIO()
                pixels.save(encoded, format="WEBP", quality=89)
                target = output / slug / f"{index:02d}-{platform}.webp"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded.getvalue())
    text(output / "scenes.json", json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")


def page(page_title, body, navigation, css, portrait_css):
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)} – OBS Scene Gallery</title>
  <link rel="stylesheet" href="{css}">
  <link rel="stylesheet" href="{portrait_css}">
</head>
<body>
  <a class="skip" href="#previews">Skip to previews</a>
  <header class="mast"><nav aria-label="Gallery">{navigation}</nav></header>
  <main class="portrait-main" id="previews">{body}</main>
  <footer><p>OBS Scene Gallery · Fictional examples, not live broadcasts.</p></footer>
</body>
</html>
"""


def build(docs, previews=None):
    output = docs / "vertical"
    if previews:
        import_previews(previews, output)
    catalog = json.loads((output / "scenes.json").read_bytes())
    text(output / "vertical.css", (ROOT / "web" / "vertical.css").read_text(encoding="utf-8"))
    gallery_css = docs / "gallery.css"
    portrait_css = output / "vertical.css"
    cards = []
    for slug, count in COUNTS.items():
        names = catalog[slug]
        assert len(names) == count
        display = html.escape(title(slug))
        pack_style = style(slug)
        grid = []
        for index, name in enumerate(names, 1):
            youtube, twitch = (versioned(output / slug / f"{index:02d}-{p}.webp", f"{index:02d}-{p}.webp") for p in PLATFORMS)
            safe_name = html.escape(name)
            grid.append(f'<article id="scene-{index:02d}"><a href="{youtube}">'
                        f'<img src="{youtube}" width="540" height="960" loading="lazy" decoding="async" alt="{safe_name}: portrait example">'
                        f'</a><div><h2>{safe_name}</h2><p><a href="{youtube}">YouTube example</a>'
                        f'<a href="{twitch}">Twitch example</a></p></div></article>')
        back = '<a href="../../index.html">OBS Scene Gallery</a><a href="../index.html">All vertical previews</a>'
        if (docs / slug / "index.html").is_file():
            back += '<a href="../../' + slug + '/index.html">Horizontal collection</a>'
        detail = (f'<header class="portrait-intro" style="{pack_style}"><p class="eyebrow">VERTICAL · 9:16 · {count} SCENES</p>'
                  f'<h1>{display}</h1><p>Fictional 1080 × 1920 layouts. Open either platform example for a full portrait view.</p>'
                  f'</header><div class="portrait-grid">{"".join(grid)}</div>')
        dest = output / slug / "index.html"
        text(dest, page(title(slug), detail, back, versioned(gallery_css, "../../gallery.css"),
                        versioned(portrait_css, "../vertical.css")))
        cover = f"{COVERS[slug]:02d}-youtube.webp"
        cards.append(f'<a class="collection-card" href="{versioned(dest, f"{slug}/index.html")}" style="{pack_style}">'
                     f'<img src="{versioned(output / slug / cover, f"{slug}/{cover}")}" width="540" height="960" alt="">'
                     f'<div><p class="eyebrow">{count} SCENES · 9:16</p><h3>{display}</h3>'
                     '<span class="collection-cta">View scenes &rarr;</span></div></a>')
    landing = ('<header class="portrait-intro"><p class="eyebrow">PORTRAIT STREAMING</p><h1>Vertical previews</h1>'
               '<p>Pick a collection to see its phone-first layouts, with fictional YouTube and Twitch examples. '
               'This showcase does not include vertical OBS downloads.</p></header>'
               '<section aria-label="Portrait collections" class="collection-grid">' + "".join(cards) + '</section>')
    text(output / "index.html", page("Vertical previews", landing, '<a href="../index.html">OBS Scene Gallery</a>',
                                   versioned(gallery_css, "../gallery.css"), versioned(portrait_css, "vertical.css")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / "docs")
    cli.add_argument("--previews", type=Path, help="Local portrait build to import; omit to rebuild from published assets.")
    args = cli.parse_args()
    build(args.out, args.previews)
