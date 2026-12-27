#!/usr/bin/env python3
"""Cut the small interface tiles from the 4K gallery stills.

The service cards on the homepage and the "highlights" grid on each case
study show tightly cropped pieces of the systems: a row of figures, a few
Kanban columns, a chart. They are cut from the full-page stills in
static/images/portfolio-src/ (4800 x 2760 px, see scripts/tours/README.md)
and written to static/images/portfolio/tiles/<name>-<width>.webp.

    .venv/bin/python scripts/crop_tiles.py            # from portfolio-src
    .venv/bin/python scripts/crop_tiles.py <folder>   # from another folder

Boxes are (left, top, right, bottom) in source pixels. Each tile is listed
with the widths it is written at; the templates reference these names.
"""

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "static" / "images" / "portfolio-src"
OUT = ROOT / "static" / "images" / "portfolio" / "tiles"

# Main content of a Steam ERP page without the sidebar and the top bar.
ERP_PAGE = (880, 360, 4720, 2760)
# Main content of a Steam Management System page.
SMS_PAGE = (870, 0, 4720, 2406)

# Stills from an older, smaller capture are refused rather than upscaled.
MIN_SOURCE_WIDTH = 4800

SERVICE_WIDTHS = (720, 1440)
HIGHLIGHT_WIDTHS = (640, 1280)

TILES = {
    # Homepage service cards: close crops, roughly 16:10, read at native size.
    "tile-dashboard": ("erp-dashboard", (1840, 560, 3880, 1835), SERVICE_WIDTHS),
    "tile-board": ("erp-board", (880, 740, 2920, 2015), SERVICE_WIDTHS),
    "tile-overview": ("erp-overview", (880, 640, 2920, 1915), SERVICE_WIDTHS),
    "tile-site": ("site-home", (480, 0, 4320, 2400), SERVICE_WIDTHS),
    # Steam ERP highlights.
    "hl-erp-dashboard": ("erp-dashboard", ERP_PAGE, HIGHLIGHT_WIDTHS),
    "hl-erp-board": ("erp-board", ERP_PAGE, HIGHLIGHT_WIDTHS),
    "hl-erp-approvals": ("erp-approvals", ERP_PAGE, HIGHLIGHT_WIDTHS),
    "hl-erp-inventory": ("erp-inventory", ERP_PAGE, HIGHLIGHT_WIDTHS),
    "hl-erp-pnl": ("erp-pnl", ERP_PAGE, HIGHLIGHT_WIDTHS),
    "hl-erp-payroll": ("erp-payroll", ERP_PAGE, HIGHLIGHT_WIDTHS),
    # Steam Management System highlights.
    "hl-sms-dashboard": ("steam-dashboard", SMS_PAGE, HIGHLIGHT_WIDTHS),
    "hl-sms-customers": ("steam-customers", SMS_PAGE, HIGHLIGHT_WIDTHS),
    "hl-sms-projects": ("steam-interface-1", SMS_PAGE, HIGHLIGHT_WIDTHS),
    "hl-sms-project": ("steam-interface-2", SMS_PAGE, HIGHLIGHT_WIDTHS),
    "hl-sms-payments": ("steam-interface-3", SMS_PAGE, HIGHLIGHT_WIDTHS),
    "hl-sms-approvals": ("steam-interface-4", SMS_PAGE, HIGHLIGHT_WIDTHS),
}


def cut(name, source, box, widths, folder):
    path = folder / f"{source}.png"
    if not path.exists():
        print(f"skip {name}: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path} is missing")
        return
    with Image.open(path) as image:
        if image.width < MIN_SOURCE_WIDTH:
            print(f"skip {name}: {path.name} is {image.width}px wide, expected a {MIN_SOURCE_WIDTH}px still")
            return
        image = image.convert("RGB")
        left, top, right, bottom = box
        right = min(right, image.width)
        bottom = min(bottom, image.height)
        tile = image.crop((left, top, right, bottom))
        for width in widths:
            height = round(tile.height * width / tile.width)
            resized = tile.resize((width, height), Image.LANCZOS) if width < tile.width else tile
            target = OUT / f"{name}-{width}.webp"
            resized.save(target, "WEBP", quality=82, method=6)
            print(f"{target.relative_to(ROOT)}  {width}x{height}  {target.stat().st_size // 1024} KB")


def main(argv):
    folder = Path(argv[1]).expanduser().resolve() if len(argv) > 1 else SOURCE
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, box, widths) in TILES.items():
        cut(name, source, box, widths, folder)


if __name__ == "__main__":
    main(sys.argv)
