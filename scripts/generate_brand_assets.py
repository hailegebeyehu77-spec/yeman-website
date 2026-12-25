"""Generate the favicon set, web-app icons and the social preview image.

Development-only script; the generated files are committed. Run from the
project root with Pillow installed:

    .venv/bin/python scripts/generate_brand_assets.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "static" / "images"
FAVICONS = IMAGES / "favicons"
OG = IMAGES / "og"

NAVY = (7, 16, 45, 255)
BLUE = (29, 95, 217, 255)
WHITE = (255, 255, 255, 255)
PALE = (191, 211, 255, 255)

FONT_CANDIDATES = {
    "bold": [
        ("/System/Library/Fonts/SFNS.ttf", "Bold"),
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None),
    ],
    "regular": [
        ("/System/Library/Fonts/SFNS.ttf", "Regular"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", None),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None),
    ],
}


def font(kind, size):
    for path, variation in FONT_CANDIDATES[kind]:
        if not Path(path).exists():
            continue
        loaded = ImageFont.truetype(path, size)
        if variation:
            try:
                loaded.set_variation_by_name(variation)
            except OSError:
                continue
        return loaded
    return ImageFont.load_default(size)


def symbol():
    return Image.open(IMAGES / "yeman-symbol.png").convert("RGBA")


def icon(size, *, rounded=True, padding=0.17, radius=0.22):
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    if rounded:
        draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * radius), fill=NAVY)
    else:
        draw.rectangle((0, 0, size, size), fill=NAVY)
    mark = symbol()
    inner = max(1, int(size * (1 - 2 * padding)))
    mark.thumbnail((inner, inner), Image.LANCZOS)
    canvas.alpha_composite(mark, ((size - mark.width) // 2, (size - mark.height) // 2))
    return canvas


def build_icons():
    FAVICONS.mkdir(parents=True, exist_ok=True)
    icon(16, radius=0.2).save(FAVICONS / "favicon-16.png", optimize=True)
    icon(32).save(FAVICONS / "favicon-32.png", optimize=True)
    icon(192).save(FAVICONS / "icon-192.png", optimize=True)
    icon(512).save(FAVICONS / "icon-512.png", optimize=True)
    icon(512, rounded=False, padding=0.26).save(FAVICONS / "icon-512-maskable.png", optimize=True)
    # iOS applies its own mask, so the touch icon is a plain opaque square.
    icon(180, rounded=False, padding=0.18).convert("RGB").save(FAVICONS / "apple-touch-icon.png", optimize=True)
    icon(64).save(FAVICONS / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])


def wrap(draw, text, fnt, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=fnt) <= max_width or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def build_social_card():
    OG.mkdir(parents=True, exist_ok=True)
    width, height = 1200, 630
    card = Image.new("RGBA", (width, height), NAVY)

    # Soft blue glow in the top-right corner.
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((700, -260, 1500, 420), fill=(29, 95, 217, 150))
    glow = glow.filter(ImageFilter.GaussianBlur(140))
    card.alpha_composite(glow)

    # Thin accent line at the bottom.
    ImageDraw.Draw(card).rectangle((0, height - 10, width, height), fill=BLUE)

    # Logo (symbol + wordmark) on the left.
    logo = Image.open(IMAGES / "yeman-logo-english-white.png").convert("RGBA")
    logo.thumbnail((420, 320), Image.LANCZOS)
    card.alpha_composite(logo, (76, (height - logo.height) // 2 - 10))

    draw = ImageDraw.Draw(card)
    x, y = 540, 150
    headline = font("bold", 58)
    for line in wrap(draw, "Software that works around your business.", headline, 600):
        draw.text((x, y), line, font=headline, fill=WHITE)
        y += 70
    y += 18
    sub = font("regular", 27)
    for line in wrap(draw, "Business websites, custom web applications and management systems.", sub, 600):
        draw.text((x, y), line, font=sub, fill=PALE)
        y += 38
    draw.text((x, height - 92), "yemantechnology.com", font=font("regular", 26), fill=(159, 184, 255, 255))

    card.convert("RGB").save(OG / "yeman-social-card.png", optimize=True)


if __name__ == "__main__":
    build_icons()
    build_social_card()
    print("Generated icons in", FAVICONS.relative_to(ROOT), "and the social card in", OG.relative_to(ROOT))
