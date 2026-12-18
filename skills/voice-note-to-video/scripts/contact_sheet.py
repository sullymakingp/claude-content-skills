#!/usr/bin/env python3
"""Look at footage before choosing it: filenames lie, and in-points matter.

    python3 contact_sheet.py --out sheet.png [--cols 6] name=/path/clip.mov name2=/path/other.mp4 ...
    python3 contact_sheet.py --out sheet.png --dir "<footage folder>/gym" [--cols 6]

One row per clip, `cols` frames spread evenly across it, each labelled with its timestamp.
Frames are letterboxed to 9:16 so landscape clips show how much would survive a centre crop.
Read the PNG with the Read tool.

With --dir, every video file in that folder (not subfolders) becomes a row, labelled with its
filename. More than --rows clips are split over several sheets (sheet_1.png, sheet_2.png ...),
because a sheet with more than about 12 rows is too small to read.
For a dense scan of one clip (to find set-up moments and lens-looks) use --cols 12 or more.
"""
import sys
import argparse, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

VIDEO = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts"}


def sheet(items, cols, out):
    cw, ch, lw = 118, 210, 110
    img = Image.new("RGB", (cw * cols + lw, ch * len(items)), (18, 18, 20))
    d = ImageDraw.Draw(img)
    with tempfile.TemporaryDirectory() as td:
        for r, (name, path) in enumerate(items):
            try:
                du = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                           "csv=p=0", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)
            except ValueError:
                d.text((2, r * ch + 4), f"{name[:16]}\nUNREADABLE", fill=(255, 90, 90)); continue
            d.text((2, r * ch + 4), f"{name[:16]}\n{name[16:32]}\n{du:.1f}s", fill=(240, 240, 240))
            for c in range(cols):
                t = du * (c + 0.5) / cols
                f = Path(td) / f"{r}_{c}.jpg"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-vf",
                                f"scale={cw}:{ch-14}:force_original_aspect_ratio=decrease,pad={cw}:{ch-14}:(ow-iw)/2:(oh-ih)/2",
                                str(f)])
                if f.exists():
                    img.paste(Image.open(f), (lw + c * cw, r * ch + 14))
                d.text((lw + c * cw + 2, r * ch + 1), f"{t:.1f}s", fill=(255, 210, 120))
    img.save(out)
    print(out)


def main():
    ap = argparse.ArgumentParser(description="Make a contact sheet: one row per clip, frames spread across it.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--out", required=True, help="PNG to write")
    ap.add_argument("--cols", type=int, default=6, help="frames per clip (default 6)")
    ap.add_argument("--dir", help="add every video file in this folder")
    ap.add_argument("--rows", type=int, default=12, help="clips per sheet before splitting (default 12)")
    ap.add_argument("clips", nargs="*", help="name=/path/to/clip pairs")
    a = ap.parse_args()
    items = []
    for item in a.clips:
        name, path = item.split("=", 1) if "=" in item else (Path(item).stem, item)
        items.append((name, Path(path).expanduser()))
    if a.dir:
        for p in sorted(Path(a.dir).expanduser().iterdir()):
            if p.suffix.lower() in VIDEO and not p.name.startswith("."):
                items.append((p.name, p))
    if not items:
        ap.error("give clips as name=path, or --dir <folder>")
    out = Path(a.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    if len(items) <= a.rows:
        sheet(items, a.cols, out)
    else:
        for k in range(0, len(items), a.rows):
            sheet(items[k:k + a.rows], a.cols, out.with_name(f"{out.stem}_{k // a.rows + 1}{out.suffix}"))


if __name__ == "__main__":
    main()
