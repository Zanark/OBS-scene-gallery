"""Normalize explicitly selected local art; never read the OBS profile or raw scene credentials."""

import argparse
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("observatory", "workshop", "portrait", "poses", "avatar"):
        parser.add_argument(f"--{label}", type=Path, required=True)
    args = parser.parse_args()
    out = ROOT / "art"
    out.mkdir(exist_ok=True)
    for label in ("observatory", "workshop", "portrait", "poses", "avatar"):
        with Image.open(getattr(args, label)) as image:
            if label == "avatar":
                image = image.convert("RGBA")
                image.crop(image.getbbox()).save(out / "avatar.png", optimize=True)
            else:
                image = image.convert("RGB")
                if label in ("observatory", "workshop"):
                    image = ImageOps.fit(image, (1920, 1080), Image.Resampling.LANCZOS)
                else:
                    image.thumbnail((1600, 1300), Image.Resampling.LANCZOS)
                image.save(out / f"{label}.jpg", quality=91, optimize=True)


if __name__ == "__main__":
    main()
