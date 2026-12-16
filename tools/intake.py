"""Normalize an explicitly supplied host portrait to a metadata-free square."""

import argparse
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avatar", type=Path, required=True)
    args = parser.parse_args()
    out = ROOT / "Streaming" / "art"
    out.mkdir(exist_ok=True)
    with Image.open(args.avatar) as image:
        image = ImageOps.exif_transpose(image)
        edge = min(image.size)
        square = Image.new("RGB", (edge, edge))
        square.paste(ImageOps.fit(image.convert("RGB"), square.size, Image.Resampling.LANCZOS))
        square.save(out / "avatar.png", optimize=True)


if __name__ == "__main__":
    main()
