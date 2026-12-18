#!/usr/bin/env python3
"""Helpers for the brand-template skill: find font files, and check a style.json.

    python3 style_tool.py fonts "Inter"                 # list installed font files matching a name
    python3 style_tool.py check ~/.claude/video-kit/style.json

`fonts` searches the font folders (with subfolders) and prints each match with its family,
style and whether it's a variable font (one file, every weight). Use the full path it prints as "font" in style.json.
Font folders: macOS ~/Library/Fonts, /Library/Fonts, /System/Library/Fonts; Windows
C:\\Windows\\Fonts and %LOCALAPPDATA%\\Microsoft\\Windows\\Fonts (fonts installed for one user);
Linux ~/.local/share/fonts, ~/.fonts, /usr/local/share/fonts, /usr/share/fonts.

`check` validates a style.json: the font file exists and opens, every colour is a hex value,
caption settings are sane, and the text colours are readable on the colours they sit on
(contrast ratio, WCAG style; 3:1 is the minimum for big bold text, 4.5:1 is comfortable).
It changes nothing; it prints problems and exits 1 if any are serious.
"""
import argparse, json, os, re, sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def _font_dirs():
    dirs = [Path.home() / "Library/Fonts", Path("/Library/Fonts"), Path("/System/Library/Fonts")]  # macOS
    if os.name == "nt":
        dirs.append(Path(os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows") / "Fonts")
        if os.environ.get("LOCALAPPDATA"):
            dirs.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts")
    else:
        dirs += [Path.home() / ".local/share/fonts", Path.home() / ".fonts",
                 Path("/usr/local/share/fonts"), Path("/usr/share/fonts")]
    return dirs


FONT_DIRS = _font_dirs()  # searched with subfolders
EXT = {".ttf", ".otf", ".ttc"}
COLOURS = ["accent", "accent_dark", "highlight", "light", "text", "outline"]


def fonts(name):
    from PIL import ImageFont
    q = name.lower().replace(" ", "")
    hits = 0
    for d in FONT_DIRS:
        if not d.exists():
            continue
        for p in sorted(d.rglob("*")):
            if p.suffix.lower() not in EXT:
                continue
            try:
                f = ImageFont.truetype(str(p), 20)
                fam, sty = f.getname()
            except Exception:
                continue
            if q in (fam or "").lower().replace(" ", "") or q in p.stem.lower().replace(" ", ""):
                try:
                    var = "variable" if f.get_variation_axes() else ""
                except Exception:
                    var = ""
                print(f"{p}  |  {fam} {sty}  {var}")
                hits += 1
    if not hits:
        print(f"No installed font matches {name!r}. Install it first (double-click the .ttf/.otf and "
              f"press Install, or download it free from fonts.google.com), then run this again.")


def rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def check(path):
    p = Path(path).expanduser()
    bad, warn = [], []
    try:
        st = json.loads(p.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        sys.exit(f"{p} does not exist")
    except json.JSONDecodeError as e:
        sys.exit(f"{p} is not valid JSON: {e}")
    font = st.get("font", "")
    if not font:
        warn.append("no font set: the system font will be used")
    else:
        fp = Path(font).expanduser()
        if not fp.exists():
            bad.append(f"font file not found: {fp}")
        else:
            try:
                from PIL import ImageFont
                ImageFont.truetype(str(fp), 40)
            except Exception as e:
                bad.append(f"font file won't open: {fp} ({e})")
    cols = st.get("colours", {})
    for k in COLOURS:
        v = cols.get(k)
        if not v:
            warn.append(f"colour {k} not set: the default will be used")
        elif not re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", str(v)):
            bad.append(f"colour {k} = {v!r} is not a hex colour like #2F6FED")
    ok = lambda k: cols.get(k) and re.fullmatch(r"#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})", str(cols[k]))
    pairs = [("light", "accent", "light text on accent boxes"), ("light", "accent_dark", "light text on dark cards"),
             ("text", "outline", "caption text against its outline"), ("highlight", "accent_dark", "highlight on dark cards")]
    for fg, bg, what in pairs:
        if ok(fg) and ok(bg):
            r = contrast(rgb(cols[fg]), rgb(cols[bg]))
            if r < 3:
                warn.append(f"{what}: contrast {r:.1f}:1 is hard to read (want 3:1 or more, 4.5:1 is comfortable)")
    caps = st.get("captions", {})
    if caps.get("style", "box") not in ("box", "colour"):
        bad.append('captions.style must be "box" or "colour"')
    if not 1350 <= int(caps.get("y", 1500)) <= 1560:
        warn.append("captions.y outside 1350-1560: check it's clear of faces and the app's bottom bar")
    if not 50 <= int(caps.get("size", 76)) <= 110:
        warn.append("captions.size outside 50-110 looks too small or runs off the edge")
    for k in st.get("spellings", {}):
        if k != k.lower():
            warn.append(f"spellings key {k!r} should be lower case")
    for m in bad:
        print("PROBLEM:", m)
    for m in warn:
        print("note:", m)
    if not bad and not warn:
        print(f"{p}: looks good")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Find font files and check a style.json for the video kit.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fonts", help="list installed font files matching a name")
    f.add_argument("name")
    c = sub.add_parser("check", help="validate a style.json")
    c.add_argument("path", nargs="?", default=str(Path.home() / ".claude/video-kit/style.json"))
    a = ap.parse_args()
    fonts(a.name) if a.cmd == "fonts" else check(a.path)
