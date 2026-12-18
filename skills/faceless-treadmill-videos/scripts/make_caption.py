#!/usr/bin/env python3
"""Render one burned-in caption as a transparent 1080x1920 PNG.

The text is auto-wrapped (2 lines for bold, 3 for script) and shrunk until it fits the
TikTok safe zone, so it never runs under the TikTok buttons or description.

Styles:
  bold    Avenir Next Heavy Italic, white, black stroke + soft shadow,
          optional yellow accent word. Default position: bottom.
  script  Bradley Hand Bold, hot pink, black stroke + soft shadow.
          Default position: top (keeps the outfit clear).

Fonts: the Mac fonts above are used when present. On Windows the bold style uses Segoe UI
Black Italic (or Arial Black, Segoe UI Bold, Impact) and the script style uses Segoe Print
Bold (or Ink Free, Comic Sans). Linux falls back to DejaVu Sans. --font overrides all of this.

Safe zone used (1080x1920):
  top     text block starts at y=300 (TikTok UI owns the top 280 px),
          centred, max width 920 px.
  bottom  text block ends at y=1400 (TikTok description starts ~1440),
          kept between x=80 and x=940 (buttons sit right of x=950).

Examples:
  python3 make_caption.py --text "the dress for this summer" --accent summer --out cap.png
  python3 make_caption.py --style script --text "still can't find a dress that fits?" --out beat1.png
"""
import argparse
import os
import sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H = 1080, 1920
STYLES = {
    "bold": {
        # (path or Windows font file name, face inside a .ttc); first one found wins
        "fonts": [("/System/Library/Fonts/Avenir Next.ttc", "Heavy Italic"),
                  ("seguibli.ttf", None), ("ariblk.ttf", None), ("seguibl.ttf", None),
                  ("segoeuib.ttf", None), ("impact.ttf", None),
                  ("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf", None),
                  ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None)],
        "fill": "#FFFFFF",
        "accent": "#FFE600",
        "stroke": "#000000",
        "stroke_width": 5,
        "position": "bottom",
        "upper": True,
        "max_lines": 2,
    },
    "script": {
        "fonts": [("/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf", None),
                  ("segoeprb.ttf", None), ("segoepr.ttf", None), ("Inkfree.ttf", None),
                  ("comicbd.ttf", None),
                  ("/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf", None),
                  ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", None)],
        "fill": "#FF1B7E",
        "accent": "#FF1B7E",
        "stroke": "#000000",
        "stroke_width": 5,
        "position": "top",
        "upper": False,
        "max_lines": 3,
    },
}


def hex_rgba(value, alpha=255):
    value = value.lstrip("#")
    if len(value) != 6:
        raise argparse.ArgumentTypeError(f"colour must be #RRGGBB, got {value}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def font_dirs():
    """Windows font folders: the system one and the per-user one (fonts installed 'for me only')."""
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
    dirs = [Path(win) / "Fonts"]
    if os.environ.get("LOCALAPPDATA"):
        dirs.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts")
    return dirs


def find_font(candidates):
    """First (path, face) that exists. Bare file names are looked up in the Windows font folders."""
    for name, face in candidates:
        p = Path(name)
        if p.is_absolute() or p.parent != Path("."):
            if p.exists():
                return str(p), face
            continue
        for d in font_dirs():
            if (d / name).exists():
                return str(d / name), face
    return None, None


def load_font(path, face, size):
    from PIL import ImageFont
    if path is None:  # no usable font file on this computer: Pillow's built-in font
        try:
            return ImageFont.load_default(size)
        except TypeError:  # Pillow older than 10.1
            return ImageFont.load_default()
    if face:
        for idx in range(32):
            try:
                f = ImageFont.truetype(path, size, index=idx)
            except OSError:
                break
            if f.getname()[1].lower() == face.lower():
                return f
        print(f"warning: face '{face}' not found in {path}; using the first face", file=sys.stderr)
    return ImageFont.truetype(path, size)


def wrap(draw, words, font, max_w, max_lines=2):
    """Greedy wrap. Returns list of lines or None if it needs more lines."""
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        return None
    if any(draw.textlength(" ".join(l), font=font) > max_w for l in lines):
        return None
    return lines


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--text", required=True, help="caption text (one breath, roughly 10 words max)")
    p.add_argument("--out", required=True, help="output PNG path")
    p.add_argument("--style", choices=STYLES, default="bold")
    p.add_argument("--position", choices=["top", "bottom"], help="override the style's position")
    p.add_argument("--accent", help="word to colour with the accent colour (bold style)")
    p.add_argument("--font", help="path to a .ttf/.ttc to use instead of the style font")
    p.add_argument("--face", help="face name inside a .ttc, e.g. 'Heavy Italic'")
    p.add_argument("--fill", help="text colour #RRGGBB")
    p.add_argument("--accent-color", help="accent colour #RRGGBB")
    p.add_argument("--stroke", help="stroke colour #RRGGBB")
    p.add_argument("--size", type=int, default=110, help="starting font size; shrinks to fit (default 110)")
    p.add_argument("--min-size", type=int, default=56, help="smallest size before giving up (default 56)")
    p.add_argument("--max-lines", type=int, help="most lines allowed (default 2 for bold, 3 for script)")
    p.add_argument("--no-upper", action="store_true", help="keep the text's own case")
    args = p.parse_args()

    try:
        from PIL import Image, ImageDraw, ImageFilter
    except ImportError:
        sys.exit("Pillow is missing. Install it with: "
                 + ("python -m pip install Pillow" if sys.platform == "win32" else "python3 -m pip install Pillow"))

    st = dict(STYLES[args.style])
    if args.font:
        font_path, face = str(Path(args.font).expanduser()), args.face
        if not Path(font_path).exists():
            sys.exit(f"font not found: {font_path} (pass --font with a font file on this computer)")
    else:
        font_path, face = find_font(st["fonts"])
        face = args.face or face
        if font_path is None:
            print("warning: none of this style's fonts are installed; using a plain built-in font. "
                  "Pass --font with a .ttf/.otf/.ttc file for a better look.", file=sys.stderr)
    position = args.position or st["position"]
    fill = hex_rgba(args.fill or st["fill"])
    accent = hex_rgba(args.accent_color or st["accent"])
    stroke = hex_rgba(args.stroke or st["stroke"])
    text = args.text.strip()
    if st["upper"] and not args.no_upper:
        text = text.upper()
    accent_word = (args.accent or "").strip().upper() if st["upper"] and not args.no_upper else (args.accent or "").strip()

    if position == "top":
        x_left, x_right, y_anchor = 80, 1000, 300
    else:
        x_left, x_right, y_anchor = 80, 940, 1400
    max_w = x_right - x_left
    centre_x = (x_left + x_right) / 2

    probe = ImageDraw.Draw(Image.new("RGBA", (W, H)))
    words = text.split()
    size = args.size
    lines = None
    while size >= args.min_size:
        font = load_font(font_path, face, size)
        st["stroke_width"] = max(3, round(size * 0.045))
        lines = wrap(probe, words, font, max_w - 2 * st["stroke_width"], args.max_lines or st["max_lines"])
        if lines:
            break
        size -= 4
    if not lines:
        sys.exit("caption is too long to fit the safe zone; shorten it")

    line_h = int(size * 1.18)
    block_h = line_h * len(lines)
    y0 = y_anchor if position == "top" else y_anchor - block_h

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(img), ImageDraw.Draw(shadow)
    space = d.textlength(" ", font=font)
    for i, line in enumerate(lines):
        y = y0 + i * line_h
        line_w = d.textlength(" ".join(line), font=font)
        x = centre_x - line_w / 2
        for w in line:
            colour = accent if accent_word and w.strip(".,!?'\"").upper() == accent_word.upper() else fill
            ds.text((x + 3, y + 5), w, font=font, fill=(0, 0, 0, 200),
                    stroke_width=st["stroke_width"], stroke_fill=(0, 0, 0, 200))
            d.text((x, y), w, font=font, fill=colour,
                   stroke_width=st["stroke_width"], stroke_fill=stroke)
            x += d.textlength(w, font=font) + space
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(shadow, img).save(out)
    print(f"wrote {out} (font size {size}, {len(lines)} line(s), {position})")


if __name__ == "__main__":
    main()
