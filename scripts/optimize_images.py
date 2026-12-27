"""Convert the portfolio screenshots to responsive WebP files.

Development-only script; the generated files are committed. Run from the
project root with Pillow installed:

    .venv/bin/python scripts/optimize_images.py

Reads every steam-*.png and erp-*.png in static/images/portfolio-src/ (taken
by scripts/shoot_screens.js at three device pixels per CSS pixel) and writes
static/images/portfolio/<name>-<width>.webp for each width below; the 3200 px
file serves large, sharp screens.
"""

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "static" / "images" / "portfolio-src"
TARGET = ROOT / "static" / "images" / "portfolio"
WIDTHS = (960, 1600, 3200)
QUALITY = 80


def convert(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
        for width in WIDTHS:
            if image.width < width:
                continue
            height = round(image.height * width / image.width)
            resized = image.resize((width, height), Image.LANCZOS)
            out = TARGET / f"{path.stem}-{width}.webp"
            resized.save(out, "WEBP", quality=QUALITY, method=6)
            print(f"{out.relative_to(ROOT)}  {width}x{height}  {out.stat().st_size // 1024} KB")


if __name__ == "__main__":
    TARGET.mkdir(parents=True, exist_ok=True)
    for prefix in ("steam-", "erp-"):
        for source in sorted(SOURCE.glob(f"{prefix}*.png")):
            convert(source)
