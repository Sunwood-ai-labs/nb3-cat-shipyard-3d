#!/usr/bin/env python3
"""Create the repository's README banner from its original color illustration."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "assets" / "source" / "color.jpg"
DEFAULT_OUTPUT = ROOT / "assets" / "readme" / "header.png"
SIZE = (1400, 460)
IMAGE_WIDTH = 820


def font(paths: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in paths:
        if Path(path).is_file():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def make_header(source: Path, output: Path) -> None:
    with Image.open(source) as opened:
        photo = opened.convert("RGB")

    target_h = SIZE[1]
    scale = max(IMAGE_WIDTH / photo.width, target_h / photo.height)
    resized = photo.resize((round(photo.width * scale), round(photo.height * scale)), Image.Resampling.LANCZOS)
    left = (resized.width - IMAGE_WIDTH) // 2
    top = (resized.height - target_h) // 2
    photo_crop = resized.crop((left, top, left + IMAGE_WIDTH, top + target_h))

    canvas = Image.new("RGB", SIZE, "#211a15")
    canvas.paste(photo_crop, (0, 0))
    draw = ImageDraw.Draw(canvas)

    panel_x = IMAGE_WIDTH
    draw.rectangle((panel_x, 0, SIZE[0], SIZE[1]), fill="#211a15")
    draw.rectangle((panel_x, 0, panel_x + 8, SIZE[1]), fill="#ba6c48")
    draw.line((panel_x + 54, 61, SIZE[0] - 52, 61), fill="#80604a", width=2)
    draw.line((panel_x + 54, SIZE[1] - 54, SIZE[0] - 52, SIZE[1] - 54), fill="#80604a", width=2)

    sans = ["C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    serif_bold = ["C:/Windows/Fonts/georgiab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"]
    small = font(sans, 18)
    title = font(serif_bold, 47)
    detail = font(sans, 20)
    text_x = panel_x + 57

    draw.text((text_x, 91), "NANO BANANA 3  /  THREE.JS", font=small, fill="#dbab78", spacing=3)
    draw.text((text_x, 149), "CAT SHIPYARD", font=title, fill="#f2e5d1", stroke_width=0)
    draw.text((text_x, 224), "A tiny workshop, rebuilt in 3D", font=detail, fill="#d6c7b2")
    draw.text((text_x, 264), "and a boat sent out to sea.", font=detail, fill="#d6c7b2")

    draw.rounded_rectangle((text_x, 341, text_x + 222, 381), radius=16, fill="#543a2e", outline="#ba6c48", width=1)
    draw.text((text_x + 19, 351), "15 SECOND LAUNCH", font=small, fill="#f2e5d1")

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, format="PNG", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    make_header(args.source, args.output)
    print(f"Wrote {args.output} ({SIZE[0]}×{SIZE[1]})")


if __name__ == "__main__":
    main()
