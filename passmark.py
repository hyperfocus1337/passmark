#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10.1", "pillow-heif>=0.16"]
# ///
"""
passmark: stamp ID/passport scans with "who it's for, where, and when".
Without --to it only resizes.

Usage:
  passmark.py passport.jpg --to "Kasikorn Bank KYC"
  passmark.py passport.jpg --to "airbnb.com" --place "Bangkok" --date 2026-11-22
  passmark.py *.jpg --to "Acme BV" --color "0,60,200" --opacity 0.3
  passmark.py passport.jpg --to "Acme BV" --max-size 1600 --quality 70
  passmark.py passport.jpg --max-size 1600 --quality 70

Output is written next to the input as <name>_<recipient>_<date>.jpg, or as
<name>_resized.jpg without --to (or use --out). The watermark is burned into
the pixels and all metadata (EXIF, GPS, camera info) is dropped.
"""

from __future__ import annotations

import argparse
import datetime as dt
import math
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

try:  # iPhone photos are often HEIC
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass


def slug(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()[:40] or "copy"


def parse_color(s: str) -> tuple[int, int, int]:
    parts = [int(p) for p in s.split(",")]
    if len(parts) != 3 or not all(0 <= p <= 255 for p in parts):
        raise argparse.ArgumentTypeError("color must be R,G,B (0-255)")
    return tuple(parts)  # type: ignore[return-value]


def load_font(
    size: int, font_path: str | None
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        return ImageFont.truetype(font_path, size)
    # Try common bold system fonts, then fall back to Pillow's built-in font.
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",  # macOS
        "/System/Library/Fonts/Helvetica.ttc",  # macOS
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
        "C:/Windows/Fonts/arialbd.ttf",  # Windows
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default(size=size)


def prepare(img: Image.Image, max_size: int | None) -> Image.Image:
    base = ImageOps.exif_transpose(img).convert("RGBA")
    if max_size:  # never enlarges
        base.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        assert max(base.size) <= max_size
    return base


def watermark(
    base: Image.Image,
    lines: list[str],
    color: tuple[int, int, int],
    opacity: float,
    angle: float,
    font_path: str | None,
) -> Image.Image:
    w, h = base.size
    alpha = int(255 * opacity)

    # Font scales with the image so it looks the same on any resolution.
    font = load_font(max(14, int(min(w, h) / 22)), font_path)
    text = "\n".join(lines)

    # Measure one text block.
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, t, r, b = probe.multiline_textbbox((0, 0), text, font=font, align="center")
    tw, th = r - l, b - t
    step_x, step_y = int(tw * 1.35), int(th * 2.4)

    # Draw a staggered grid on a canvas big enough to survive rotation.
    diag = int(math.hypot(w, h)) + max(step_x, step_y) * 2
    layer = Image.new("RGBA", (diag, diag), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for row, y in enumerate(range(0, diag, step_y)):
        offset = (step_x // 2) if row % 2 else 0
        for x in range(-step_x + offset, diag, step_x):
            d.multiline_text(
                (x, y), text, font=font, fill=(*color, alpha), align="center"
            )

    layer = layer.rotate(angle, resample=Image.Resampling.BICUBIC)
    left, top = (diag - w) // 2, (diag - h) // 2
    layer = layer.crop((left, top, left + w, top + h))

    return Image.alpha_composite(base, layer)


def main() -> int:
    p = argparse.ArgumentParser(description="Watermark and resize ID scans.")
    p.add_argument(
        "files", nargs="+", type=Path, help="image files (jpg/png/heic/webp)"
    )
    p.add_argument(
        "--to",
        help='who/where it is uploaded, e.g. "Kasikorn Bank KYC"; without it, only resize',
    )
    p.add_argument("--place", help='optional location line, e.g. "Bangkok, TH"')
    p.add_argument(
        "--date",
        default=dt.date.today().isoformat(),
        help="default: today (YYYY-MM-DD)",
    )
    p.add_argument(
        "--color", type=parse_color, default=(200, 0, 0), help="R,G,B (default 200,0,0)"
    )
    p.add_argument("--opacity", type=float, default=0.35, help="0-1 (default 0.35)")
    p.add_argument("--angle", type=float, default=30, help="degrees (default 30)")
    p.add_argument("--font", help="path to a .ttf/.otf font")
    p.add_argument(
        "--max-size",
        type=int,
        help="shrink so the longest side is at most this many pixels",
    )
    p.add_argument(
        "--quality", type=int, default=90, help="JPEG quality 1-95 (default 90)"
    )
    p.add_argument("--out", type=Path, help="output file (only with a single input)")
    args = p.parse_args()

    if args.out and len(args.files) > 1:
        p.error("--out only works with a single input file")
    if not args.to and args.max_size is None:
        p.error("give --to, --max-size, or both")
    if args.max_size is not None and args.max_size < 1:
        p.error("--max-size must be 1 or more")
    if not 1 <= args.quality <= 95:
        p.error("--quality must be from 1 to 95")

    lines = None  # no recipient: resize only
    if args.to:
        lines = [f"ONLY FOR {args.to.upper()}"]
        lines.append(" · ".join(x for x in (args.place, args.date) if x))

    for src in args.files:
        try:
            with Image.open(src) as img:
                # Shrink before drawing so the text stays sharp.
                result = prepare(img, args.max_size)
                if lines:
                    result = watermark(
                        result, lines, args.color, args.opacity, args.angle, args.font
                    )
        except (
            OSError,
            ValueError,
            Image.DecompressionBombError,
        ) as e:  # keep going on batch runs
            print(f"✗ {src}: {e}", file=sys.stderr)
            continue

        tag = f"{slug(args.to)}_{args.date}" if args.to else "resized"
        out = args.out or src.with_name(f"{src.stem}_{tag}.jpg")
        rgb = result.convert("RGB")  # flatten; saving a new image drops all metadata
        if out.suffix.lower() == ".png":
            rgb.save(out)
        else:
            rgb.save(out, "JPEG", quality=args.quality, optimize=True)
        print(f"✓ {out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
