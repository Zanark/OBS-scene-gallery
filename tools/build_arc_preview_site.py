"""Publish reviewed Arc screenshots as flattened landscape-only gallery examples."""
import argparse
from pathlib import Path
import sys

from PIL import Image, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_vertical_preview_site import ARC_TITLES, PLATFORMS, page, style, text, title, versioned
from tools.example_art import chat_example

SCENES = ("Starting", "Main", "Chat", "Boss", "Courtroom", "Side Quest", "Victory", "Game Over", "BRB", "Ending")


def build(docs, sources=None):
    cards = []
    for slug, collection_title in ARC_TITLES.items():
        output = docs / slug
        output.mkdir(parents=True, exist_ok=True)
        if sources:
            for index, name in enumerate(SCENES, 1):
                with Image.open(sources / slug / f"{index:02}.png", formats=["PNG"]) as image:
                    if image.size != (1920, 1080) or image.n_frames != 1:
                        raise ValueError(f"{slug} / {name}: expected one 1920 × 1080 Program frame")
                    canvas = Image.new("RGB", image.size)
                    canvas.paste(image.convert("RGB"))
                for platform in PLATFORMS:
                    if name != "Chat" and platform != "youtube":
                        continue
                    rendered = canvas
                    if name == "Chat":
                        mono = slug == "arc-workshop"
                        def face(size, emphasis=False):
                            return ImageFont.truetype(("consolab.ttf" if emphasis else "consola.ttf") if mono
                                                      else ("segoeuib.ttf" if emphasis else "segoeui.ttf"), size)
                        rendered = chat_example(canvas, (1102, 550, 715, 430), face, "#9EF7CC" if mono else "#36D9FF",
                                                "#153B31" if mono else "#172A46", platform)
                    rendered.resize((1280, 720), Image.Resampling.LANCZOS).save(
                        output / f"{index:02}-{platform}.webp", format="WEBP", quality=89)
        rows = []
        for index, name in enumerate(SCENES, 1):
            preview = f"{index:02}-youtube.webp"
            youtube = versioned(output / preview, preview)
            twitch_name = f"{index:02}-twitch.webp" if name == "Chat" else preview
            twitch = versioned(output / twitch_name, twitch_name)
            rows.append(f'<article id="scene-{index:02}"><a href="{youtube}">'
                        f'<img src="{youtube}" width="1280" height="720" loading="lazy" decoding="async" alt="{name} scene preview"></a>'
                        f'<div><h3>{name}</h3><p class="actions"><a href="{youtube}">YouTube example</a>'
                        f'<a href="{twitch}">Twitch example</a></p></div></article>')
        nav = ('<a href="../index.html#streaming">All collections</a>'
               f'<a href="../vertical/{slug}/index.html">Vertical previews</a>')
        body = (f'<header class="portrait-intro" style="{style(slug)}"><p class="eyebrow">STREAMING · 16:9 · 10 SCENES</p>'
                f'<h1>{collection_title}</h1><p>Preview of the horizontal coding show. Editor content and chat are samples. '
                'The OBS setup is private and is not included here.</p></header>'
                f'<h2>Scenes</h2><section class="grid">{"".join(rows)}</section>')
        dest = output / "index.html"
        text(dest, page(title(slug), body, nav, versioned(docs / "gallery.css", "../gallery.css"),
                        versioned(docs / "vertical" / "vertical.css", "../vertical/vertical.css")))
        cover = "02-youtube.webp"
        cards.append(f'<a class="collection-card" id="{slug}" href="{versioned(dest, f"{slug}/index.html")}" style="{style(slug)}">'
                     f'<img src="{versioned(output / cover, f"{slug}/{cover}")}" width="1280" height="720" alt="">'
                     f'<div><p class="eyebrow">1080P / 10 SCENES / PREVIEW ONLY</p><h3>{collection_title}</h3>'
                     '<span class="collection-cta">View scenes &rarr;</span></div></a>')
    return cards


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / "docs")
    cli.add_argument("--sources", required=True, type=Path, help="Reviewed PNGs, numbered 01–10 per Arc variant.")
    args = cli.parse_args()
    build(args.out, args.sources)
