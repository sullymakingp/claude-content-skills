#!/usr/bin/env python3
"""Safe-zone text overlays for 9:16 (1080x1920) videos.

Renders captions, hook titles, logo chips, footnotes and end cards as transparent
PNGs with headless Chrome (works even when your ffmpeg has no drawtext), checks
that nothing lands under TikTok's buttons or caption, and burns them onto a video
with ffmpeg at the times you choose.

Commands
  card     one transparent overlay: caption lines, hook title, logo chip, footnote
  endcard  one full-screen, solid end card (logo, title, button, small print)
  burn     put overlay PNGs on a video, each between a start and end time
  check    draw the unsafe zones over a frame (image or video) so you can see them

Examples
  overlays.py card --out hook.png --big "STOP EDITING" --big "AT MIDNIGHT" --small "film once a week" --pos low
  overlays.py card --out before.png --style hook --label BEFORE --big "8 HOURS A DAY" --small "filming and editing" --pos top
  overlays.py card --out note.png --footnote "*Results vary"
  overlays.py endcard --out end.png --title "Film once." --title "Post all week." --button "Link in bio"
  overlays.py burn --video in.mp4 --out out.mp4 --overlay hook.png@0-3.2 --overlay note.png@3.2-end
  overlays.py check --input out.mp4 --at 1.5 --out check.png

Style comes from --style-file, else style.json next to your brand template
(path in ~/.claude/video-kit/settings.md), else ~/.claude/video-kit/style.json,
else built-in neutral defaults. See references/STYLE.md.
"""
import argparse, html, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H = 1080, 1920
# Known-good placements (pixels from the top of a 1080x1920 frame).
POS = {"logo": 330, "top": 470, "low": 1000, "footnote": 1370}
# Unsafe zones on TikTok (and close enough for Reels and Shorts).
UNSAFE_TOP, UNSAFE_BOTTOM, UNSAFE_RIGHT_X, LOWER_HALF_Y = 280, 1440, 950, 960
KIT = Path.home() / ".claude" / "video-kit"

DEFAULT_STYLE = {
    "font_family": "-apple-system, 'Helvetica Neue', 'Segoe UI', Arial, sans-serif",
    "font_file": "",
    "uppercase": False,
    "caption_bg": "#FFFFFF", "caption_text": "#111111",
    "sub_bg": "rgba(17,17,17,.82)", "sub_text": "#FFFFFF",
    "accent": "#2F6FEB", "accent_text": "#FFFFFF",
    "hook_text": "#FFFFFF",
    "footnote_bg": "rgba(17,17,17,.78)", "footnote_text": "#FFFFFF",
    "logo": "", "logo_chip_bg": "#111111",
    "end_bg": "#111111", "end_text": "#FFFFFF", "end_sub": "#C9CED6",
    "radius": 20,
}


# ---------------------------------------------------------------- settings / style
def read_settings():
    p = KIT / "settings.md"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"\s*-\s*([^:]+):\s*(.*)$", line)
            if m:
                out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def rgba(hex_colour, alpha):
    h = str(hex_colour).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return hex_colour
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def is_light(hex_colour):
    h = str(hex_colour).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return False
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (0.299 * r + 0.587 * g + 0.114 * b) > 160


def from_kit_style(user):
    """Translate the kit's style.json (written by the brand-template skill) into overlay colours.
    Flat overlay keys (caption_bg, accent, ...) at the top level are also accepted."""
    out = {k: v for k, v in user.items() if k in DEFAULT_STYLE and v not in (None, "")}
    col = user.get("colours") or {}
    cap = user.get("captions") or {}
    if user.get("font"):
        out["font_file"] = user["font"]
    if col:
        accent = col.get("accent", "#2F6FED")
        dark = col.get("accent_dark", "#14213D")
        light = col.get("light", "#F5F1E8")
        out.update({
            "accent": accent, "accent_text": dark if is_light(accent) else light,
            "caption_bg": light, "caption_text": dark,
            "sub_bg": rgba(dark, .85), "sub_text": light,
            "hook_text": col.get("text", "#FFFFFF"),
            "footnote_bg": rgba(dark, .8), "footnote_text": light,
            "logo_chip_bg": dark, "end_bg": dark, "end_text": light,
            "end_sub": col.get("highlight", light),
        })
    if "uppercase" in cap:
        out["uppercase"] = bool(cap["uppercase"])
    return out


def load_style(path=None):
    cands = []
    if path:
        cands.append(Path(path).expanduser())
    else:
        bt = read_settings().get("brand template")
        if bt:
            cands.append(Path(bt).expanduser().parent / "style.json")
        cands.append(KIT / "style.json")
    style = dict(DEFAULT_STYLE)
    for c in cands:
        if c.exists():
            try:
                user = json.loads(c.read_text(encoding="utf-8-sig"))
            except json.JSONDecodeError as e:
                sys.exit(f"{c} is not valid JSON: {e}")
            style.update(from_kit_style(user))
            style.update(user.get("overlays") or {})
            style["_source"] = str(c)
            # Relative logo and font paths are read from the style file's folder.
            for key in ("logo", "font_file"):
                if style.get(key) and not Path(style[key]).expanduser().is_absolute():
                    style[key] = str((c.parent / style[key]).resolve())
            break
    else:
        if path:
            sys.exit(f"Style file not found: {path}")
        style["_source"] = "built-in defaults"
    if style.get("logo"):
        style["logo"] = str(Path(style["logo"]).expanduser())
    return style


# ---------------------------------------------------------------- chrome
def find_chrome():
    env = os.environ.get("CHROME_PATH")
    cands = [env] if env else []
    cands += [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        str(Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    ]
    if os.name == "nt":  # Windows: Chrome (machine-wide or per-user install), then Edge, which every PC has
        pf = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        pf = [Path(x) for x in pf if x] + [Path(r"C:\Program Files"), Path(r"C:\Program Files (x86)")]
        cands += [str(d / "Google" / "Chrome" / "Application" / "chrome.exe") for d in pf]
        cands += [str(d / "Microsoft" / "Edge" / "Application" / "msedge.exe") for d in pf]
    for n in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge"):
        w = shutil.which(n)
        if w:
            cands.append(w)
    for c in cands:
        if c and Path(c).exists():
            return c
    sys.exit("No Chrome found. Install Google Chrome (free) or set CHROME_PATH to a Chromium-based browser "
             "(on Windows, Microsoft Edge is found automatically).")


def chrome_render(html_text, out_png, transparent=True):
    """Screenshot the page to out_png and return the layout report the page writes."""
    chrome = find_chrome()
    out_png = Path(out_png).expanduser().resolve()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "page.html"
        page.write_text(html_text, encoding="utf-8")
        base = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                "--no-default-browser-check", "--allow-file-access-from-files",
                f"--user-data-dir={Path(td) / 'profile'}", "--force-device-scale-factor=1",
                f"--window-size={W},{H}", "--virtual-time-budget=3000"]
        if transparent:
            base.append("--default-background-color=00000000")
        r = subprocess.run(base + [f"--screenshot={out_png}", page.as_uri()],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or not out_png.exists():
            sys.exit(f"Chrome could not render the overlay:\n{r.stderr[-800:]}")
        dom = subprocess.run(base + ["--dump-dom", page.as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    m = re.search(r'<script type="application/json" id="report">(.*?)</script>', dom, re.S)
    try:
        return json.loads(html.unescape(m.group(1))) if m else []
    except json.JSONDecodeError:
        return []


# ---------------------------------------------------------------- html building
def esc(t, style):
    t = html.escape(t)
    return t.upper() if style.get("uppercase") else t


def page(body, style, bg="transparent"):
    font_face = ""
    ff = style["font_family"]
    if style.get("font_file"):
        fp = Path(style["font_file"]).expanduser()
        if fp.exists():
            font_face = f"@font-face{{font-family:'KitBrand';src:url('{fp.as_uri()}');font-weight:100 900;}}"
            ff = f"'KitBrand', {ff}"
        else:
            print(f"warning: font_file not found, using {ff}: {fp}", file=sys.stderr)
    # The script shrinks any line that is too wide, then reports where everything landed.
    script = f"""
<script>
(function(){{
  const LH={LOWER_HALF_Y}, RX={UNSAFE_RIGHT_X}, CX={W // 2};
  document.querySelectorAll('.fit').forEach(el=>{{
    for(let i=0;i<80;i++){{
      const r=el.getBoundingClientRect();
      const maxW = (r.bottom>LH) ? 2*(RX-CX)-10 : {W}-80;
      if(r.width<=maxW) break;
      const fs=parseFloat(getComputedStyle(el).fontSize);
      if(fs<=26) break;
      el.style.fontSize=(fs-2)+'px';
    }}
  }});
  const rep=[];
  document.querySelectorAll('.zc').forEach(el=>{{
    const r=el.getBoundingClientRect();
    rep.push({{name:el.dataset.name||el.className, top:Math.round(r.top), bottom:Math.round(r.bottom),
              left:Math.round(r.left), right:Math.round(r.right)}});
  }});
  document.getElementById('report').textContent=JSON.stringify(rep);
}})();
</script>"""
    return (f"<!doctype html><html><head><meta charset='utf-8'><style>{font_face}"
            f"html,body{{margin:0;padding:0}}body{{width:{W}px;height:{H}px;background:{bg};overflow:hidden;"
            f"position:relative;font-family:{ff};-webkit-font-smoothing:antialiased}}</style></head>"
            f"<body>{body}<script type='application/json' id='report'>[]</script>{script}</body></html>"
            ).replace("<script type='application/json' id='report'>", '<script type="application/json" id="report">')


def pos_y(p):
    if p is None:
        return None
    if str(p).isdigit():
        return int(p)
    if p not in POS:
        sys.exit(f"--pos must be top, low or a pixel number, not {p!r}")
    return POS[p]


def card_html(a, style):
    r = int(style["radius"])
    parts = []
    y = pos_y(a.pos)
    if a.big or a.small or a.label:
        lines = []
        if a.label:
            lines.append(f'<span class="zc fit" data-name="label" style="background:{style["accent"]};color:{style["accent_text"]};'
                         f'font-size:44px;font-weight:800;letter-spacing:3px;padding:14px 34px;border-radius:{r - 2}px;white-space:nowrap">{esc(a.label, style)}</span>')
        for b in a.big or []:
            if a.style == "hook":
                lines.append(f'<span class="zc fit" data-name="headline" style="color:{style["hook_text"]};font-size:{a.size or 110}px;font-weight:900;line-height:1;'
                             f'white-space:nowrap;text-shadow:0 6px 24px rgba(0,0,0,.65),0 2px 6px rgba(0,0,0,.5)">{esc(b, style)}</span>')
            else:
                lines.append(f'<span class="zc fit" data-name="caption" style="background:{style["caption_bg"]};color:{style["caption_text"]};font-size:{a.size or 74}px;'
                             f'font-weight:900;line-height:1;padding:18px 30px;border-radius:{r}px;white-space:nowrap">{esc(b, style)}</span>')
        if a.small:
            if a.style == "hook":
                lines.append(f'<span class="zc fit" data-name="subline" style="color:{style["hook_text"]};font-size:46px;font-weight:700;white-space:nowrap;'
                             f'text-shadow:0 4px 16px rgba(0,0,0,.7)">{html.escape(a.small)}</span>')
            else:
                lines.append(f'<span class="zc fit" data-name="subline" style="background:{style["sub_bg"]};color:{style["sub_text"]};font-size:44px;font-weight:700;'
                             f'padding:14px 26px;border-radius:{r - 4}px;white-space:nowrap">{html.escape(a.small)}</span>')
        y = POS["low"] if y is None else y
        parts.append(f'<div style="position:absolute;top:{y}px;left:0;width:{W}px;display:flex;flex-direction:column;'
                     f'align-items:center;gap:{18 if a.style == "hook" else 14}px">{"".join(lines)}</div>')
    logo = a.logo or (style.get("logo") if a.with_logo else "")
    if logo:
        lp = Path(logo).expanduser()
        if not lp.exists():
            sys.exit(f"Logo not found: {lp}")
        parts.append(f'<div style="position:absolute;left:0;top:{POS["logo"]}px;width:{W}px;display:flex;justify-content:center">'
                     f'<span class="zc" data-name="logo" style="background:{style["logo_chip_bg"]};border-radius:{r}px;padding:16px 26px;display:inline-block">'
                     f'<img src="{lp.resolve().as_uri()}" style="width:{a.logo_width}px;max-height:110px;object-fit:contain;display:block"></span></div>')
    if a.footnote:
        parts.append(f'<div class="zc" data-name="footnote" style="position:absolute;left:44px;top:{POS["footnote"]}px;max-width:860px;'
                     f'background:{style["footnote_bg"]};color:{style["footnote_text"]};font-size:32px;font-weight:600;padding:12px 20px;'
                     f'border-radius:{r - 6}px">{html.escape(a.footnote)}</div>')
    if not parts:
        sys.exit("Nothing to draw: give --big, --small, --label, --logo/--with-logo or --footnote.")
    return page("".join(parts), style)


def endcard_html(a, style):
    r = int(style["radius"])
    items = []
    logo = a.logo or style.get("logo")
    if logo and not a.no_logo:
        lp = Path(logo).expanduser()
        if lp.exists():
            items.append(f'<img class="zc" data-name="logo" src="{lp.resolve().as_uri()}" style="width:{a.logo_width}px;max-height:300px;object-fit:contain">')
        else:
            print(f"warning: logo not found, leaving it off: {lp}", file=sys.stderr)
    if a.title:
        t = "<br>".join(esc(x, style) for x in a.title)
        items.append(f'<div class="zc fit" data-name="title" style="color:{style["end_text"]};font-size:{a.size or 90}px;font-weight:900;text-align:center;line-height:1.12">{t}</div>')
    if a.sub:
        s = "<br>".join(html.escape(x) for x in a.sub)
        items.append(f'<div class="zc fit" data-name="sub" style="color:{style["end_sub"]};font-size:48px;text-align:center;line-height:1.35">{s}</div>')
    if a.button:
        items.append(f'<div class="zc fit" data-name="button" style="background:{style["accent"]};color:{style["accent_text"]};font-size:58px;font-weight:800;'
                     f'padding:30px 62px;border-radius:{r + 8}px;white-space:nowrap">{html.escape(a.button)}</div>')
    if a.small:
        items.append(f'<div class="zc fit" data-name="small" style="color:{style["end_sub"]};font-size:42px;text-align:center">{html.escape(a.small)}</div>')
    if not items:
        sys.exit("Nothing to draw: give at least --title.")
    # Content is centred slightly above the middle so it stays clear of the bottom caption area.
    body = (f'<div style="position:absolute;left:0;top:{UNSAFE_TOP + 20}px;width:{W}px;height:{UNSAFE_BOTTOM - UNSAFE_TOP - 40}px;display:flex;'
            f'flex-direction:column;align-items:center;justify-content:center;gap:64px">{"".join(items)}</div>')
    return page(body, style, bg=style["end_bg"])


def report_problems(rep):
    bad = []
    for e in rep:
        why = []
        if e["top"] < UNSAFE_TOP:
            why.append(f"top edge at {e['top']}px is inside the top {UNSAFE_TOP}px")
        if e["bottom"] > UNSAFE_BOTTOM:
            why.append(f"bottom edge at {e['bottom']}px is below {UNSAFE_BOTTOM}px")
        if e["bottom"] > LOWER_HALF_Y and e["right"] > UNSAFE_RIGHT_X:
            why.append(f"right edge at {e['right']}px runs under the side buttons (x>{UNSAFE_RIGHT_X})")
        if e["left"] < 0 or e["right"] > W:
            why.append("runs off the edge of the frame")
        if why:
            bad.append(f"  {e['name']}: " + "; ".join(why))
    return bad


def finish(out, rep, strict):
    bad = report_problems(rep)
    print(f"wrote {out}")
    if bad:
        print("SAFE-ZONE WARNING:\n" + "\n".join(bad) + "\n  Shorten the text, use --pos top/low, or lower --size.")
        if strict:
            sys.exit(2)
    elif rep:
        print("safe zones: OK")


# ---------------------------------------------------------------- ffmpeg helpers
def need(tool):
    if not shutil.which(tool):
        sys.exit(f"{tool} not found. Install it with: "
                 + ("winget install Gyan.FFmpeg" if os.name == "nt" else "brew install ffmpeg"))


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"Could not read the length of {p}")


def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return bool(r.stdout.strip())


FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"


def parse_timed(spec, total):
    m = re.match(r"^(.*)@([\d.]+)-([\d.]+|end)$", spec)
    if not m:
        sys.exit(f"--overlay must look like file.png@START-END (seconds, END may be 'end'), not {spec!r}")
    path, a, b = m.group(1), float(m.group(2)), m.group(3)
    b = total if b == "end" else float(b)
    if not Path(path).expanduser().exists():
        sys.exit(f"Overlay not found: {path}")
    return str(Path(path).expanduser()), a, b


def burn(video, overlays, out, crf=19):
    need("ffmpeg")
    total = duration(video)
    items = [parse_timed(o, total) for o in overlays]
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video)]
    for p, _, _ in items:
        cmd += ["-i", p]
    fc = f"[0:v]{FIT},format=yuv420p[b0];"
    last = "b0"
    for i, (_, a, b) in enumerate(items, 1):
        fc += f"[{last}][{i}:v]overlay=0:0:enable='between(t,{a:.3f},{b:.3f})'[b{i}];"
        last = f"b{i}"
    fc = fc.rstrip(";")
    cmd += ["-filter_complex", fc, "-map", f"[{last}]"]
    if has_audio(video):
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "160k"]
    Path(out).expanduser().parent.mkdir(parents=True, exist_ok=True)
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", str(crf), "-movflags", "+faststart", str(Path(out).expanduser())]
    subprocess.run(cmd, check=True)
    print(f"wrote {out} ({duration(out):.1f}s, {len(items)} overlay(s))")


def zones_html():
    lab = "position:absolute;font:700 30px -apple-system,Arial,sans-serif;color:#fff;text-shadow:0 2px 6px #000"
    red = "position:absolute;background:rgba(230,30,40,.42);border:3px dashed rgba(255,80,80,.95);box-sizing:border-box"
    guide = "position:absolute;left:0;width:1080px;border-top:3px solid rgba(60,220,120,.9)"
    body = (
        f'<div style="{red};left:0;top:0;width:{W}px;height:{UNSAFE_TOP}px"></div>'
        f'<div style="{lab};left:24px;top:{UNSAFE_TOP - 50}px">UNSAFE: top bar (0-{UNSAFE_TOP})</div>'
        f'<div style="{red};left:0;top:{UNSAFE_BOTTOM}px;width:{W}px;height:{H - UNSAFE_BOTTOM}px"></div>'
        f'<div style="{lab};left:24px;top:{UNSAFE_BOTTOM + 14}px">UNSAFE: caption and username (below {UNSAFE_BOTTOM})</div>'
        f'<div style="{red};left:{UNSAFE_RIGHT_X}px;top:{LOWER_HALF_Y}px;width:{W - UNSAFE_RIGHT_X}px;height:{UNSAFE_BOTTOM - LOWER_HALF_Y}px"></div>'
        f'<div style="{lab};left:{UNSAFE_RIGHT_X - 250}px;top:{LOWER_HALF_Y + 10}px">buttons &rarr;</div>'
    )
    for name, y in (("logo chip 330", POS["logo"]), ("top caption 470", POS["top"]),
                    ("low caption 1000", POS["low"]), ("footnote 1370", POS["footnote"])):
        body += f'<div style="{guide};top:{y}px"></div><div style="{lab};left:24px;top:{y + 6}px;font-size:24px;color:#bfffd6">{name}</div>'
    return page(body, DEFAULT_STYLE)


def check(inp, at, overlays, out):
    need("ffmpeg")
    inp = Path(inp).expanduser()
    if not inp.exists():
        sys.exit(f"Not found: {inp}")
    with tempfile.TemporaryDirectory() as td:
        zones = Path(td) / "zones.png"
        chrome_render(zones_html(), zones)
        is_img = inp.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
        cmd = ["ffmpeg", "-y", "-v", "error"]
        cmd += ["-i", str(inp)] if is_img else ["-ss", str(at), "-i", str(inp)]
        for o in overlays:
            cmd += ["-i", str(Path(o).expanduser())]
        cmd += ["-i", str(zones)]
        fc = f"[0:v]{FIT}[b0];"
        last = "b0"
        for i in range(1, len(overlays) + 1):
            fc += f"[{last}][{i}:v]overlay=0:0[b{i}];"
            last = f"b{i}"
        fc += f"[{last}][{len(overlays) + 1}:v]overlay=0:0"
        Path(out).expanduser().parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd + ["-filter_complex", fc, "-frames:v", "1", str(Path(out).expanduser())], check=True)
    print(f"wrote {out}  (red = unsafe, green lines = known-good positions)")


# ---------------------------------------------------------------- cli
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("card", help="render one transparent overlay PNG")
    c.add_argument("--out", required=True, help="PNG to write")
    c.add_argument("--big", action="append", help="a main line (repeat for more lines)")
    c.add_argument("--small", help="a smaller line under the main lines")
    c.add_argument("--label", help="a small pill above the lines, e.g. BEFORE / AFTER / STEP 1")
    c.add_argument("--style", choices=["caption", "hook"], default="caption",
                   help="caption = text on solid pills (default); hook = huge shadowed headline, no pill")
    c.add_argument("--pos", default=None, help="top (470px), low (1000px, default) or a pixel number")
    c.add_argument("--size", type=int, help="font size of the main lines (auto-shrinks if too wide)")
    c.add_argument("--logo", help="logo image for a chip at 330px")
    c.add_argument("--with-logo", action="store_true", help="add the logo chip using the style's logo")
    c.add_argument("--logo-width", type=int, default=400)
    c.add_argument("--footnote", help="small print at bottom-left (1370px)")
    c.add_argument("--style-file", help="style.json to use")
    c.add_argument("--strict", action="store_true", help="exit with an error if anything lands in an unsafe zone")

    e = sub.add_parser("endcard", help="render a full-screen solid end card PNG")
    e.add_argument("--out", required=True)
    e.add_argument("--title", action="append", help="a title line (repeat for more lines)")
    e.add_argument("--sub", action="append", help="a smaller line under the title (repeatable)")
    e.add_argument("--button", help="text for a button, e.g. 'Link in bio'")
    e.add_argument("--small", help="small line at the bottom, e.g. a web address")
    e.add_argument("--size", type=int, help="title font size (default 90)")
    e.add_argument("--logo", help="logo image (default: the style's logo)")
    e.add_argument("--no-logo", action="store_true")
    e.add_argument("--logo-width", type=int, default=760)
    e.add_argument("--style-file")
    e.add_argument("--strict", action="store_true")

    b = sub.add_parser("burn", help="overlay PNGs onto a video at set times")
    b.add_argument("--video", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--overlay", action="append", required=True, help="file.png@START-END in seconds; END may be 'end'")
    b.add_argument("--crf", type=int, default=19)

    k = sub.add_parser("check", help="draw the unsafe zones over a frame")
    k.add_argument("--input", required=True, help="an image or a video")
    k.add_argument("--at", type=float, default=1.0, help="seconds into the video to grab (default 1.0)")
    k.add_argument("--overlay", action="append", default=[], help="overlay PNG(s) to test on top of the frame")
    k.add_argument("--out", required=True, help="PNG to write")

    s = sub.add_parser("style", help="print the style that will be used and where it came from")
    s.add_argument("--style-file")

    a = ap.parse_args()
    if a.cmd == "card":
        st = load_style(a.style_file)
        finish(a.out, chrome_render(card_html(a, st), a.out, True), a.strict)
    elif a.cmd == "endcard":
        st = load_style(a.style_file)
        finish(a.out, chrome_render(endcard_html(a, st), a.out, False), a.strict)
    elif a.cmd == "burn":
        burn(a.video, a.overlay, a.out, a.crf)
    elif a.cmd == "check":
        check(a.input, a.at, a.overlay, a.out)
    elif a.cmd == "style":
        print(json.dumps(load_style(a.style_file), indent=2))


if __name__ == "__main__":
    main()
