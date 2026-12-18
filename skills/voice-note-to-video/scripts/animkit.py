"""Animation kit: word-by-word captions + motion graphics drawn on the word, in your brand's style.

Import it from a per-video spec script (see anim_example.py):

    import sys; from pathlib import Path
    sys.path.insert(0, str(Path.home() / ".claude/skills/voice-note-to-video/scripts"))
    from animkit import *
    caps = Captions("vo_words.json")
    def draw(c, t):
        title(c, t, [("MY TRAINING", 0.12), ("WEEK", 1.54, ACCENT)], until=2.7)
        pill(c, t, "less than you'd think", 3.76, 4.9)
        ...
    render("base_9x16.mp4", "anim_9x16.mp4", draw, caps, no_caps=[(10.5, 13.4)])

Every element takes its start/end times from the word timings, pops in with a small
overshoot and fades out over ~0.15 s. Graphics live in the top third (y 220-640) so the face
and the captions (y 1500) stay clear. Never draw a number that isn't from the creator's
footage, words or screens: unknowns are ??? or a stamp.

STYLE. Colours, font and caption look come from style.json, written by the brand-template
skill next to the brand template. Lookup order:
  1. the VIDEO_KIT_STYLE environment variable (a path to a style.json)
  2. style.json beside the "Brand template:" path in ~/.claude/video-kit/settings.md
  3. ~/.claude/video-kit/style.json
  4. built-in defaults (white text, a neutral blue accent, the system font: San Francisco on a
     Mac, Segoe UI Black on Windows, DejaVu Sans Bold on Linux)
Missing keys fall back to the defaults, so a half-filled style.json still works.
Run `python3 animkit.py --show-style` to print what was loaded and from where, and
`python3 animkit.py --swatch out.png` to render a preview card of the look.

style.json:
{
  "font": "~/Library/Fonts/YourFont-Black.ttf",   # .ttf/.otf/.ttc; variable fonts get their weight set
  "font_bold": "",                                # optional second file for lighter text (card titles)
  "colours": {
    "accent":      "#2F6FED",   # active caption word box, title payoff box, pills, stamps
    "accent_dark": "#14213D",   # card and board backgrounds
    "highlight":   "#7FB2FF",   # ticks, bar fills, chart labels
    "light":       "#F5F1E8",   # text on accent boxes, light pills
    "text":        "#FFFFFF",   # caption and title text
    "outline":     "#111111"    # text outline, darkening
  },
  "captions": {
    "style": "box",             # "box" = active word on an accent box, "colour" = active word in accent colour
    "y": 1500, "size": 76, "max_words": 3, "uppercase": false
  },
  "spellings": {"nrthwnd": "Northwind", "kliq": "KLIQ"}   # caption fixes, 1-3 words, lowercase keys
}
"""
import json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H, FPS = 1080, 1920, 30

# ------------------------------------------------------------------ style
def _win_font_dirs():
    """Windows font folders: the system one and the per-user one (fonts installed 'for me only')."""
    win = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
    dirs = [Path(win) / "Fonts"]
    if os.environ.get("LOCALAPPDATA"):
        dirs.append(Path(os.environ["LOCALAPPDATA"]) / "Microsoft" / "Windows" / "Fonts")
    return dirs


def _first_font(mac, windows, linux):
    """First font file that exists: the Mac list, then Windows (file names in the font folders), then Linux."""
    for p in mac:
        if Path(p).exists():
            return p
    for name in windows:
        for d in _win_font_dirs():
            if (d / name).exists():
                return str(d / name)
    for p in linux:
        if Path(p).exists():
            return p
    return None


_DEJAVU = "/usr/share/fonts/truetype/dejavu/"
# Heavy sans for titles and captions. None = no font file found: Pillow's built-in font is used.
SYSTEM_FONT = _first_font(["/System/Library/Fonts/SFNS.ttf"],
                          ["seguibl.ttf", "segoeuib.ttf", "ariblk.ttf", "arialbd.ttf"],
                          [_DEJAVU + "DejaVuSans-Bold.ttf"])
# Font with ✓ ✗ → glyphs for brand fonts that lack them
SYMBOL_FONT = _first_font(["/System/Library/Fonts/SFNS.ttf"],
                          ["seguisym.ttf", "segoeuib.ttf", "arialbd.ttf"],
                          [_DEJAVU + "DejaVuSans-Bold.ttf"]) or SYSTEM_FONT
DEFAULT_STYLE = {
    "font": SYSTEM_FONT, "font_bold": "",
    "colours": {"accent": "#2F6FED", "accent_dark": "#14213D", "highlight": "#7FB2FF",
                "light": "#F5F1E8", "text": "#FFFFFF", "outline": "#111111"},
    "captions": {"style": "box", "y": 1500, "size": 76, "max_words": 3, "uppercase": False},
    "spellings": {},
}


def _style_path():
    if os.environ.get("VIDEO_KIT_STYLE"):
        return Path(os.environ["VIDEO_KIT_STYLE"]).expanduser()
    kit = Path.home() / ".claude" / "video-kit"
    settings = kit / "settings.md"
    if settings.exists():
        m = re.search(r"(?im)^\s*-?\s*Brand template:\s*(\S.*?)\s*$", settings.read_text(encoding="utf-8-sig"))
        if m:
            p = Path(m.group(1)).expanduser().parent / "style.json"
            if p.exists():
                return p
    return kit / "style.json"


def load_style():
    st = json.loads(json.dumps(DEFAULT_STYLE))
    p = _style_path()
    src = "built-in defaults"
    if p.exists():
        try:
            user = json.loads(p.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            sys.exit(f"{p} is not valid JSON: {e}")
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(st.get(k), dict):
                st[k].update({kk: vv for kk, vv in v.items() if vv not in ("", None)})
            elif v not in ("", None):
                st[k] = v
        src = str(p)
    st["_source"] = src
    return st


def _rgb(h):
    if isinstance(h, (list, tuple)):
        return tuple(int(x) for x in h[:3])
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


STYLE = load_style()
_C = STYLE["colours"]
ACCENT, ACCENT_DARK, HIGHLIGHT = _rgb(_C["accent"]), _rgb(_C["accent_dark"]), _rgb(_C["highlight"])
LIGHT, WHITE, INK = _rgb(_C["light"]), _rgb(_C["text"]), _rgb(_C["outline"])
GREY = (150, 150, 160)
BRAND_FONT = Path(STYLE["font"]).expanduser() if STYLE.get("font") else None
if BRAND_FONT is None or not BRAND_FONT.exists():
    if STYLE.get("font") and STYLE["font"] != DEFAULT_STYLE["font"]:
        print(f"animkit: font {BRAND_FONT} not found, using the system font", file=sys.stderr)
    BRAND_FONT = Path(SYSTEM_FONT) if SYSTEM_FONT else None
    if BRAND_FONT is None:
        print("animkit: no system font found, using Pillow's plain built-in font. "
              "Set \"font\" in style.json to a .ttf/.otf file.", file=sys.stderr)
BRAND_FONT_BOLD = Path(STYLE["font_bold"]).expanduser() if STYLE.get("font_bold") else None
_WEIGHTS = {"Black": 900, "Heavy": 800, "Bold": 700, "Semibold": 600, "Medium": 500}
TOP = 420          # default centre line for top-third graphics


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# ------------------------------------------------------------------ basics
def _default_font(size):
    try:
        return ImageFont.load_default(size)
    except TypeError:  # Pillow older than 10.1
        return ImageFont.load_default()


_f = {}
def font(size, weight="Heavy"):
    """The brand font at a size. Variable fonts get the weight set; static fonts ignore it."""
    if (size, weight) not in _f:
        path = BRAND_FONT_BOLD if (BRAND_FONT_BOLD and BRAND_FONT_BOLD.exists() and weight in ("Medium", "Semibold", "Bold")) else BRAND_FONT
        if path is None:
            _f[(size, weight)] = _default_font(size)
            return _f[(size, weight)]
        f = ImageFont.truetype(str(path), size)
        try:     # variable font: set only the weight axis, leave width, optical size etc. at default
            axes = f.get_variation_axes()
            vals = [a["default"] for a in axes]
            for i, a in enumerate(axes):
                if a["name"] in (b"Weight", "Weight", b"wght", "wght"):
                    vals[i] = max(a["minimum"], min(a["maximum"], _WEIGHTS.get(weight, 800)))
            f.set_variation_by_axes(vals)
        except Exception:
            pass    # static font: one weight only
        _f[(size, weight)] = f
    return _f[(size, weight)]
def mono(size): return font(size, "Heavy")      # flip-board tiles centre each glyph, so the brand font works

# Many brand fonts have no ✓ ✗ → glyphs: draw those from the system font at the same size.
_FALLBACK = "✓✗→←↑↓•"
_fbc = {}
def _fb(f):
    if f.size not in _fbc:
        if SYMBOL_FONT is None:
            _fbc[f.size] = _default_font(int(f.size))
            return _fbc[f.size]
        g = ImageFont.truetype(SYMBOL_FONT, int(f.size))
        try: g.set_variation_by_name("Heavy")
        except Exception: pass
        _fbc[f.size] = g
    return _fbc[f.size]
def _runs(txt):
    out, cur, fb = [], "", None
    for ch in txt:
        is_fb = ch in _FALLBACK
        if fb is None or is_fb == fb: cur += ch
        else: out.append((cur, fb)); cur = ch
        fb = is_fb
    if cur: out.append((cur, fb))
    return out
def mbbox(txt, f, stroke=0):
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); x = 0; top, bot = 10 ** 6, -10 ** 6; left = None
    for run, fb in _runs(txt):
        ff = _fb(f) if fb else f
        b = d0.textbbox((x, 0), run, font=ff, stroke_width=stroke)
        left = b[0] if left is None else left; top = min(top, b[1]); bot = max(bot, b[3]); x += d0.textlength(run, font=ff)
    return (left or 0, top, x + stroke, bot)
def mtext(d, xy, txt, f, **kw):
    x, y = xy
    for run, fb in _runs(txt):
        ff = _fb(f) if fb else f
        d.text((x, y), run, font=ff, **kw); x += d.textlength(run, font=ff)

def boxed(txt, f, fg=None, bg=None, pad=(26, 14), radius=20):
    """Accent text: light text on an accent rounded box (coloured text alone often doesn't read on footage)."""
    fg = LIGHT if fg is None else fg; bg = ACCENT if bg is None else bg
    b = mbbox(txt, f)
    w, h = int(b[2] - b[0] + pad[0] * 2), int(b[3] - b[1] + pad[1] * 2)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=bg); mtext(d, (pad[0] - b[0], pad[1] - b[1]), txt, f, fill=fg)
    return shadowed(im, 24, 8, 110)
def _load_emoji():
    # Apple Color Emoji only has bitmaps at fixed sizes (160 works); Segoe UI Emoji (Windows) is
    # vector, any size; Noto Color Emoji (Linux) only renders at 109.
    for path, size in (("/System/Library/Fonts/Apple Color Emoji.ttc", 160),
                       *((str(d / "seguiemj.ttf"), 136) for d in _win_font_dirs()),
                       ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return None       # no colour emoji font: emoji() and pill icons draw nothing
_EMOJI = _load_emoji()

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def env(t, t0, t1, fin=0.10, fout=0.15): return clamp((t - t0) / fin) * clamp((t1 - t) / fout)
def popscale(t, t0, lo=0.65): return lo + (1 - lo) * back((t - t0) / 0.25)

def paste(c, img, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.01 or scale <= 0.01: return
    if abs(scale - 1) > 0.005:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if rot: img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    c.alpha_composite(img, (int(cx - img.width / 2), int(cy - img.height / 2)))

def shadowed(img, r=36, off=12, a=120):
    pad = r * 2
    sh = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    blk = Image.new("RGBA", img.size, (0, 0, 0, 255)); blk.putalpha(img.getchannel("A").point(lambda v: int(v * a / 255)))
    sh.alpha_composite(blk, (pad, pad + off)); sh = sh.filter(ImageFilter.GaussianBlur(r / 2))
    sh.alpha_composite(img, (pad, pad)); return sh

def text_img(txt, f, fill, stroke=10):
    b = mbbox(txt, f, stroke)
    im = Image.new("RGBA", (int(b[2] - b[0] + 20 + stroke), int(b[3] - b[1] + 20)), (0, 0, 0, 0))
    mtext(ImageDraw.Draw(im), (10 - b[0], 10 - b[1]), txt, f, fill=fill, stroke_width=stroke, stroke_fill=INK)
    return im

def fit(img, maxw=W - 80):
    return img if img.width <= maxw else img.resize((maxw, int(img.height * maxw / img.width)), Image.LANCZOS)

_cache = {}
def cached(key, fn):
    if key not in _cache: _cache[key] = fn()
    return _cache[key]

# ------------------------------------------------------------------ captions
def _norm(t): return re.sub(r"[^\w']", "", t).lower()


def load_words(path):
    """Words from a Scribe words.json ({"words": [...]}) or a plain list (cut_talking_head's out_words.json)."""
    d = json.load(open(Path(path).expanduser(), encoding="utf-8-sig"))
    ws = d["words"] if isinstance(d, dict) else d
    return [dict(w) for w in ws if w.get("type", "word") == "word"]


class Captions:
    """Word-by-word captions from a words.json, in the style.json caption look.

    fixes: {"nrthwnd": "Northwind"} merges 1-3 transcribed words into the right spelling
    (style.json "spellings" are always applied too). Brand names the transcriber gets wrong go here.
    """
    def __init__(self, words_json, y=None, size=None, accent=None, fixes=None, style=None, max_words=None, uppercase=None):
        cs = STYLE["captions"]
        ws = load_words(words_json)
        spell = {k.lower(): v for k, v in {**STYLE.get("spellings", {}), **(fixes or {})}.items()}
        fixed, i = [], 0
        while i < len(ws):
            for n in (3, 2, 1):
                key = " ".join(_norm(w["text"]) for w in ws[i:i + n])
                if len(ws[i:i + n]) == n and key in spell:
                    tail = re.sub(r"^.*?([^\w']*)$", r"\1", ws[i + n - 1]["text"])
                    fixed.append(dict(ws[i], text=spell[key] + tail, end=ws[i + n - 1]["end"])); i += n; break
            else:
                fixed.append(ws[i]); i += 1
        if uppercase if uppercase is not None else cs.get("uppercase"):
            fixed = [dict(w, text=w["text"].upper()) for w in fixed]
        mw = max_words or int(cs.get("max_words", 3))
        groups, cur = [], []
        for i, w in enumerate(fixed):
            cur.append(w); nxt = fixed[i + 1] if i + 1 < len(fixed) else None
            if nxt is None or len(cur) >= mw or re.search(r"[.,?!]$", w["text"]) or nxt["start"] - w["end"] > 0.35:
                groups.append(cur); cur = []
        self.groups = [{"w": g, "t0": g[0]["start"], "t1": (groups[i + 1][0]["start"] if i + 1 < len(groups) else g[-1]["end"] + 0.5)}
                       for i, g in enumerate(groups)]
        self.y = y or int(cs.get("y", 1500)); self.size = size or int(cs.get("size", 76))
        self.accent = accent or ACCENT; self.mode = style or cs.get("style", "box"); self._c = {}
        self.words = fixed

    def _img(self, gi, act):
        if (gi, act) in self._c: return self._c[(gi, act)]
        f = font(self.size, "Heavy"); toks = [w["text"] for w in self.groups[gi]["w"]]
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1))); sp = d0.textlength(" ", font=f)
        ws = [d0.textlength(t, font=f) for t in toks]; tot = sum(ws) + sp * (len(toks) - 1)
        im = Image.new("RGBA", (int(tot) + 48, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 24
        for j, (tk, tw) in enumerate(zip(toks, ws)):
            if j == act and self.mode == "box":
                bb = d.textbbox((x, 20), tk, font=f)
                d.rounded_rectangle([bb[0] - 14, bb[1] - 10, bb[2] + 14, bb[3] + 12], 16, fill=self.accent)
                d.text((x, 20), tk, font=f, fill=LIGHT if luminance(self.accent) < 150 else INK)
            elif j == act:
                d.text((x, 20), tk, font=f, fill=self.accent, stroke_width=8, stroke_fill=INK)
            else:
                d.text((x, 20), tk, font=f, fill=WHITE, stroke_width=8, stroke_fill=INK)
            x += tw + sp
        im = fit(im, W - 60); self._c[(gi, act)] = im; return im

    def draw(self, c, t):
        for gi, g in enumerate(self.groups):
            if g["t0"] <= t < g["t1"]:
                act = max([j for j, w in enumerate(g["w"]) if w["start"] <= t] or [0])
                paste(c, self._img(gi, act), W / 2, self.y, 0.86 + 0.14 * back((t - g["t0"]) / 0.12)); return

    def at(self, word, n=1):
        """start time of the n-th occurrence of a word (case/punctuation-insensitive)"""
        k = 0
        for w in self.words:
            if re.sub(r"\W", "", w["text"]).lower() == re.sub(r"\W", "", word).lower():
                k += 1
                if k == n: return w["start"]
        raise KeyError(word)

# ------------------------------------------------------------------ elements
def title(c, t, lines, until, y0=260, gap=150, size=118):
    """Kinetic hook title. lines = [(text, t_in) or (text, t_in, colour)].
    A line coloured ACCENT goes on an accent box and slams in (use it for the payoff word)."""
    if t >= until: return
    out = clamp((until - t) / 0.15)
    for k, ln in enumerate(lines):
        txt, t0 = ln[0], ln[1]; col = ln[2] if len(ln) > 2 else WHITE
        if t < t0: continue
        im = cached(("title", txt, col, size), lambda: fit(boxed(txt, font(size, "Black")) if col == ACCENT
                                                          else text_img(txt, font(size, "Black"), col, 12)))
        sc = 1.0 + 0.35 * (1 - back((t - t0) / 0.22)) if col == ACCENT else 0.75 + 0.25 * back((t - t0) / 0.2)
        paste(c, im, W / 2, y0 + k * gap, sc, clamp((t - t0) / 0.06) * out)

def _pill_img(text, bg, fg, size, icon):
    f = font(size, "Black"); b = mbbox(text, f)
    iw = 0
    if icon and _EMOJI is None: icon = None
    if icon:
        ib = _emoji_img(icon); ib = ib.resize((int(size * 1.15), int(size * 1.15)), Image.LANCZOS); iw = ib.width + 16
    w, h = int(b[2] - b[0] + 64 + iw), int(max(b[3] - b[1], int(size * 0.9)) + 44)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 2, fill=bg)
    if icon: im.alpha_composite(ib, (30, (h - ib.height) // 2))
    mtext(d, (32 + iw - b[0], (h - (b[3] - b[1])) / 2 - b[1]), text, f, fill=fg)
    return shadowed(fit(im))

def pill(c, t, text, t0, t1, y=TOP, bg=None, fg=None, size=56, icon=None, x=W / 2):
    """Rounded label. bg defaults to ACCENT; bg=WHITE or LIGHT gives a light pill with accent text."""
    bg = ACCENT if bg is None else bg
    if bg in (WHITE, LIGHT): bg, fg = LIGHT, (fg or (ACCENT if luminance(ACCENT) < 150 else INK))
    elif fg is None: fg = LIGHT if luminance(bg) < 150 else INK
    if not (t0 <= t < t1): return
    im = cached(("pill", text, bg, fg, size, icon), lambda: _pill_img(text, bg, fg, size, icon))
    paste(c, im, x, y, popscale(t, t0), env(t, t0, t1))

def _emoji_img(ch):
    if _EMOJI is None: return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    def mk():
        im = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); ImageDraw.Draw(im).text((20, 20), ch, font=_EMOJI, embedded_color=True)
        return im.crop(im.getbbox()) if im.getbbox() else im
    return cached(("emoji", ch), mk)

def emoji(c, t, ch, t0, t1, x=860, y=560, size=170):
    if not (t0 <= t < t1): return
    im = _emoji_img(ch); im = im.resize((size, int(size * im.height / im.width)), Image.LANCZOS)
    paste(c, im, x, y, 0.5 + 0.5 * back((t - t0) / 0.25), clamp((t1 - t) / 0.12), rot=6 * math.sin((t - t0) * 18))

FLAP_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789?"
def flap(c, t, rows, t0, t1, y=TOP, cell=(64, 92), label=None):
    """Split-flap board. rows = [(text, t_land)] — each row flutters, then lands left-to-right from t_land."""
    if not (t0 <= t < t1): return
    cw, ch = cell; n = max(len(r[0]) for r in rows); gap = 8
    bw, bh = n * (cw + gap) + 52, len(rows) * (ch + 16) + 52
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, bw - 1, bh - 1], 28, fill=ACCENT_DARK + (240,)); fm = mono(int(ch * 0.78))
    for r, (row, tl) in enumerate(rows):
        if t < tl - 0.6: continue           # row not started yet
        for k in range(len(row)):           # only this row's own tiles flip; padding stays blank
            cf = row[k]
            x, yy = 26 + k * (cw + gap), 26 + r * (ch + 16)
            land = tl + 0.5 * k / max(len(row), 1)
            if cf == " ": continue
            d.rounded_rectangle([x, yy, x + cw, yy + ch], 9, fill=(44, 44, 52))
            if t < land:
                cc = FLAP_CHARS[(int((t - t0) * 30) * 7 + k * 13 + r * 5) % len(FLAP_CHARS)]; col = (200, 200, 205)
            else:
                cc = cf; col = HIGHLIGHT if cf in "?✓" else WHITE
            if cc != " ":
                b = d.textbbox((0, 0), cc, font=fm)
                d.text((x + (cw - (b[2] - b[0])) / 2 - b[0], yy + (ch - (b[3] - b[1])) / 2 - b[1]), cc, font=fm, fill=col)
            d.line([x + 4, yy + ch / 2, x + cw - 4, yy + ch / 2], fill=(20, 20, 24), width=3)
    a = env(t, t0, t1)
    paste(c, shadowed(fit(im)), W / 2, y, popscale(t, t0, 0.8), a)
    if label: paste(c, cached(("lbl", label), lambda: boxed(label, font(40, "Black"), pad=(20, 10), radius=14)), W / 2, y - bh / 2 - 44, 1, a)

def checklist(c, t, title_txt, items, t0, t1, y=TOP + 40, w=900):
    """Card whose items tick in at their times. items = [(text, t_tick)]"""
    if not (t0 <= t < t1): return
    rh = 92; h = 120 + rh * len(items) + 30
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 38, fill=ACCENT_DARK + (236,))
    d.text((44, 38), title_txt, font=font(42, "Heavy"), fill=GREY)
    for i, (txt, tt) in enumerate(items):
        yy = 120 + i * rh; on = t >= tt
        if t < tt - 0.25: continue
        a = int(255 * clamp((t - tt + 0.25) / 0.2))
        bx = (44, yy + 10, 104, yy + 70)
        d.rounded_rectangle(bx, 14, outline=(HIGHLIGHT if on else GREY) + (a,), width=6, fill=(HIGHLIGHT + (a,)) if on else None)
        if on:
            k = eout((t - tt) / 0.2)
            pts = [(58, yy + 40), (70, yy + 54), (92, yy + 26)]
            seg = pts[:2] if k < 0.5 else pts
            d.line(seg, fill=WHITE, width=9, joint="curve")
        d.text((128, yy + 14), txt, font=font(50, "Heavy"), fill=(255, 255, 255, a))
    paste(c, shadowed(im), W / 2, y, popscale(t, t0, 0.8), env(t, t0, t1))

def bars(c, t, title_txt, rows, t0, t1, y=TOP + 20, w=900):
    """Card of labelled bars. rows = [(label, frac, colour, t_grow)]; colour None = HIGHLIGHT.
    Fractions only from real numbers; with no numbers, use bars without figures in the labels."""
    if not (t0 <= t < t1): return
    h = 120 + 140 * len(rows)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 38, fill=ACCENT_DARK + (236,))
    d.text((44, 38), title_txt, font=font(42, "Heavy"), fill=HIGHLIGHT)
    for i, (lab, frac, col, tg) in enumerate(rows):
        yy = 110 + i * 140
        d.text((44, yy), lab, font=font(48, "Heavy"), fill=WHITE)
        d.rounded_rectangle([44, yy + 66, w - 44, yy + 108], 21, fill=(48, 48, 56))
        k = eout((t - tg) / 0.8)
        if k > 0.02: d.rounded_rectangle([44, yy + 66, 44 + (w - 88) * frac * k, yy + 108], 21, fill=col or HIGHLIGHT)
    paste(c, shadowed(im), W / 2, y, popscale(t, t0, 0.8), env(t, t0, t1))

def stamp(c, t, text, t0, t1, y=TOP + 60, col=None, rot=-8, size=88):
    col = ACCENT if col is None else col
    if not (t0 <= t < t1): return
    def mk():
        f = font(size, "Black"); b = mbbox(text, f)
        w, h = int(b[2] - b[0] + 70), int(b[3] - b[1] + 50)
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([5, 5, w - 6, h - 6], 18, fill=(255, 255, 255, 230), outline=col, width=10)
        mtext(d, (35 - b[0], 25 - b[1]), text, f, fill=col); return fit(im)
    k = back((t - t0) / 0.18)
    paste(c, cached(("stamp", text, col), mk), W / 2, y, 1.6 - 0.6 * k, clamp((t - t0) / 0.05) * clamp((t1 - t) / 0.15), rot=rot)

def counter(c, t, t0, t1, n_to, label, t_count=None, dur=1.0, y=TOP, col=None, n_from=0):
    """Big number counting up from n_from to n_to (from t_count), label underneath. col = box colour."""
    if not (t0 <= t < t1): return
    tc = t0 if t_count is None else t_count
    v = int(round(n_from + (n_to - n_from) * eout((t - tc) / dur)))
    big = boxed(f"{v:,}", font(210, "Black"), bg=col, pad=(40, 18), radius=30)
    lab = cached(("clab", label), lambda: text_img(label, font(64, "Black"), WHITE, 9))
    a = env(t, t0, t1)
    paste(c, big, W / 2, y, popscale(t, t0), a); paste(c, lab, W / 2, y + big.height / 2 + 40, 1, a)

def line_chart(c, t, title_txt, pts, t0, t1, labels=(), y=TOP + 30, w=860, h=430, draw_dur=1.4, col=None):
    """Card with a line drawn in. pts in 0..1 (x right, y up). labels = [(text, x, y, t_show, colour)]"""
    if not (t0 <= t < t1): return
    col = LIGHT if col is None else col
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 38, fill=ACCENT_DARK + (236,))
    d.text((40, 32), title_txt, font=font(42, "Heavy"), fill=GREY)
    P = [(60 + x * (w - 120), h - 50 - yv * (h - 160)) for x, yv in pts]
    k = eout((t - t0 - 0.15) / draw_dur) * (len(P) - 1); n = int(k)
    seg = P[:n + 1]
    if n < len(P) - 1:
        a, b = P[n], P[n + 1]; u = k - n; seg = seg + [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)]
    if len(seg) > 1:
        d.line(seg, fill=col, width=12, joint="curve"); x, yy = seg[-1]; d.ellipse([x - 13, yy - 13, x + 13, yy + 13], fill=col)
    for txt, lx, ly, ts, lc in labels:
        if t >= ts: d.text((60 + lx * (w - 120), h - 50 - ly * (h - 160)), txt, font=font(40, "Black"), fill=lc or HIGHLIGHT)
    paste(c, shadowed(im), W / 2, y, popscale(t, t0, 0.8), env(t, t0, t1))

# ------------------------------------------------------------------ picture in picture
class Pip:
    """A clip in a rounded, shadowed box, top right (clear of the app's right-hand buttons), popping in
    on its word. crop = an ffmpeg crop "w:h:x:y" applied to the source first (e.g. the top of a screen recording)."""
    BW, BH, R = 440, 560, 34
    def __init__(self, src, tin, t0, t1, cx=W - 50 - 220, cy=200 + 280, crop=None, label=None):
        self.t0, self.t1, self.cx, self.cy, self.label = t0, t1, cx, cy, label
        n = int((t1 - t0) * FPS) + 4; pre = f"crop={crop}," if crop else ""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(tin), "-i", str(Path(src).expanduser()), "-frames:v", str(n), "-vf",
                              f"{pre}scale={self.BW}:{self.BH}:force_original_aspect_ratio=increase,crop={self.BW}:{self.BH},fps={FPS}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        self.frames = np.frombuffer(raw, np.uint8).reshape(-1, self.BH, self.BW, 3)
        self.mask = Image.new("L", (self.BW, self.BH), 0)
        ImageDraw.Draw(self.mask).rounded_rectangle([0, 0, self.BW - 1, self.BH - 1], self.R, fill=255)
        self.border = Image.new("RGBA", (self.BW, self.BH), (0, 0, 0, 0))
        ImageDraw.Draw(self.border).rounded_rectangle([0, 0, self.BW - 1, self.BH - 1], self.R, outline=WHITE, width=7)
    def draw(self, c, t):
        if not (self.t0 <= t < self.t1): return
        k = min(int((t - self.t0) * FPS), len(self.frames) - 1)
        fr = Image.fromarray(self.frames[k]).convert("RGBA"); fr.putalpha(self.mask); fr.alpha_composite(self.border)
        if self.label:
            lb = cached(("piplbl", self.label), lambda: _pill_img(self.label, ACCENT_DARK + (235,), LIGHT, 34, None))
            fr2 = Image.new("RGBA", (fr.width, fr.height + 60), (0, 0, 0, 0)); fr2.alpha_composite(fr, (0, 0))
            fr2.alpha_composite(lb, ((fr.width - lb.width) // 2, fr.height - lb.height // 2)); fr = fr2
        paste(c, shadowed(fr, 30, 14, 130), self.cx, self.cy, (0.55 + 0.45 * back((t - self.t0) / 0.3)), env(t, self.t0, self.t1, 0.12, 0.2))

# ------------------------------------------------------------------ full-screen cutaway
class Cutaway:
    """Full-screen b-roll over the base video from t0 to t1, with a slow push-in (zoom 1 -> z).

    Use it to cover a talking-head moment you want to keep the words of (a look away, a hand over
    the mouth). cy=0 anchors the crop at the top so heads aren't cut off. inset="w:h:x:y" shows a
    landscape clip in a framed box over a blurred, darkened copy of itself instead of cropping it.
    Draw cutaways first in draw(), before other graphics.
    """
    IN_W, IN_H, IN_R = 1000, 563, 30
    def __init__(self, src, tin, t0, t1, z=1.08, cy=0.5, inset=None):
        self.t0, self.t1, self.z, self.cy = t0, t1, z, cy
        if inset:
            fg = _load_frames(src, tin, t1 - t0, self.IN_W, self.IN_H, inset)
            bg = _load_frames(src, tin, t1 - t0, W // 4, H // 4, inset)
            mask = Image.new("L", (self.IN_W, self.IN_H), 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, self.IN_W - 1, self.IN_H - 1], self.IN_R, fill=255)
            frames = []
            for f, b in zip(fg, bg):
                cv = Image.fromarray(b).resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(18))
                cv = Image.blend(cv, Image.new("RGB", (W, H), (0, 0, 0)), 0.35).convert("RGBA")
                im = Image.fromarray(f).convert("RGBA"); im.putalpha(mask)
                ImageDraw.Draw(im).rounded_rectangle([0, 0, self.IN_W - 1, self.IN_H - 1], self.IN_R, outline=WHITE, width=6)
                sh = shadowed(im, 30, 14, 130)
                cv.alpha_composite(sh, (int(W / 2 - sh.width / 2), int(820 - sh.height / 2)))
                frames.append(np.asarray(cv.convert("RGB")))
            self.frames = np.stack(frames); self.z = 1.0
        else:
            self.frames = _load_frames(src, tin, t1 - t0, W, H)
    def draw(self, c, t):
        if not (self.t0 <= t < self.t1) or not len(self.frames): return False
        k = min(int((t - self.t0) * FPS), len(self.frames) - 1)
        fr = Image.fromarray(self.frames[k])
        z = 1 + (self.z - 1) * (t - self.t0) / (self.t1 - self.t0)
        cw, ch = W / z, H / z; y0 = (H - ch) * self.cy
        fr = fr.crop((int((W - cw) / 2), int(y0), int((W + cw) / 2), int(y0 + ch))).resize((W, H), Image.BILINEAR).convert("RGBA")
        a = clamp((t - self.t0) / 0.1) * clamp((self.t1 - t) / 0.1)
        if a >= 0.999: c.paste(fr)
        else: c.alpha_composite(Image.blend(c, fr, a))
        return True

def _load_frames(src, tin, dur, w, h, crop=None):
    """Decode a clip window to an (n, h, w, 3) array, filled to w x h (optional pre-crop w:h:x:y)."""
    n = int(dur * FPS) + 4; pre = f"crop={crop}," if crop else ""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(tin), "-i", str(Path(src).expanduser()), "-frames:v", str(n), "-vf",
                          f"{pre}scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},fps={FPS}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)

# ------------------------------------------------------------------ full-screen card
def fullscreen(c, t, t0, t1, alpha=0.93):
    """Darken the whole frame (for a graphic-only moment). Returns the envelope 0..1."""
    if not (t0 <= t < t1): return 0.0
    a = env(t, t0, t1, 0.08, 0.12)
    c.alpha_composite(Image.new("RGBA", (W, H), INK + (int(255 * alpha * a),))); return a

# ------------------------------------------------------------------ render
def render(src, out, draw, caps=None, no_caps=()):
    """Draw draw(canvas, t) and the captions on every frame of src; sound is copied.
    no_caps = [(t0, t1), ...] windows with no captions (full-screen cards). caps=None for a clean,
    no-captions version (brands often caption their own)."""
    src, out = str(src), str(out)
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                           "-color_trc", "bt709", "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n, fs = 0, W * H * 3
    while True:
        buf = rd.stdout.read(fs)
        if len(buf) < fs: break
        t = n / FPS
        fr = Image.frombuffer("RGB", (W, H), buf, "raw", "RGB", 0, 1).convert("RGBA")
        draw(fr, t)
        if caps and not any(a <= t < b for a, b in no_caps): caps.draw(fr, t)
        wr.stdin.write(fr.convert("RGB").tobytes()); n += 1
    wr.stdin.close(); wr.wait(); rd.wait()
    print(Path(out).name, n, "frames")

def qc_sheet(video, times, out, cols=8):
    cw, ch = 180, 320; rows = (len(times) + cols - 1) // cols
    s = Image.new("RGB", (cw * cols, ch * rows)); d = ImageDraw.Draw(s)
    for i, t in enumerate(times):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1", "-vf", f"scale={cw}:{ch}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(raw) < cw * ch * 3: continue      # past the last frame
        s.paste(Image.frombuffer("RGB", (cw, ch), raw, "raw", "RGB", 0, 1), ((i % cols) * cw, (i // cols) * ch))
        d.text(((i % cols) * cw + 3, (i // cols) * ch + 3), f"{t}", fill=(255, 0, 255))
    s.save(out)


# ------------------------------------------------------------------ command line
def swatch(out):
    """A preview card of the loaded style: title, pill, captions, board, card."""
    c = Image.new("RGBA", (W, H), (70, 74, 80, 255))
    g = Image.linear_gradient("L").resize((W, H)); c = Image.composite(c, Image.new("RGBA", (W, H), (25, 27, 30, 255)), g)
    title(c, 0.5, [("YOUR HOOK", 0.0), ("GOES HERE", 0.0, ACCENT)], until=9)
    pill(c, 0.5, "a pill label", 0.0, 9, y=640)
    flap(c, 2.0, [("SCORE 12", 0.0)], 0.0, 9, y=860)
    checklist(c, 1.0, "CARD TITLE", [("ticked item", 0.2), ("next item", 5)], 0.0, 9, y=1180)
    words = [{"text": t, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, t in enumerate(["captions", "look", "like", "this"])]
    tmp = Path(out).with_suffix(".words.json"); tmp.write_text(json.dumps({"words": words}), encoding="utf-8")
    try: Captions(tmp).draw(c, 0.35)
    finally: tmp.unlink()
    c.convert("RGB").save(out); print(out)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Animation kit for 9:16 videos. Import it from a spec script "
                                 "(see anim_example.py); run it directly to check the loaded style.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--show-style", action="store_true", help="print the style in use and where it came from")
    ap.add_argument("--swatch", metavar="PNG", help="render a preview card of the style")
    a = ap.parse_args()
    if a.show_style or not a.swatch:
        print(f"style: {STYLE['_source']}\nfont: {BRAND_FONT}")
        print(json.dumps({k: v for k, v in STYLE.items() if k != "_source"}, indent=1))
    if a.swatch:
        swatch(a.swatch)
