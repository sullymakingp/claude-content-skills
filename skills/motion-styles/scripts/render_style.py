#!/usr/bin/env python3
"""Render one motion-style insert clip (9:16, 1080x1920, 30 fps, silent) from a template.

    python3 render_style.py --list                              # every style, one line each
    python3 render_style.py --show headline                     # a style's variables and defaults
    python3 render_style.py headline -o ~/Movies/clip.mp4 \\
        --headline "Nobody reads the first line" --highlight "first line"
    python3 render_style.py stat-chart -o out.mp4 --vars my_values.json
    python3 render_style.py stat-chart -o out.mp4 --set value=48 --set suffix=%
    python3 render_style.py --batch jobs.json                   # several clips, one after another

Variables: any variable a style declares can be passed as --<id> "value" (underscores or
hyphens both work), as --set id=value, or in a JSON file with --vars. Later wins:
template defaults < brand style.json colours < --vars file < --set / --<id> flags.

Brand look: if a style.json exists (from the kit's brand-template skill) its colours and font are
applied. It is looked for at --style-json, then next to the "Brand template:" file named in
~/.claude/video-kit/settings.md, then at ~/.claude/video-kit/style.json. --no-brand skips it.

Output: the .mp4, plus <name>.cues.json beside it: suggested sound-effect cues
([{"t", "sfx", "gain", "why"}]) for the kit's add_sfx.py. The clip itself has no audio.

Batch file: a JSON list of jobs, each {"style": "...", "output": "...", "vars": {...}}.

Rendering is local (HyperFrames + Chrome + FFmpeg) and free. It needs Node.js 22+ and FFmpeg.
On an 8 GB machine keep --workers at 2 and render one clip at a time (this script does).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from html import unescape
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

# Locked to the version these templates were tested with, so every user gets the same result.
HYPERFRAMES = "hyperframes@0.9.19"

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parent / "templates"
KIT_DIR = Path.home() / ".claude" / "video-kit"
FONT_MARK = "<!-- KIT:BRAND-FONT -->"
COLOUR_KEYS = ["accent", "accent_dark", "highlight", "light", "text", "outline"]


def styles():
    return sorted(p.name for p in TEMPLATES.iterdir() if (p / "template.json").exists())


def load_style(name):
    d = TEMPLATES / name
    if not (d / "template.json").exists():
        sys.exit(f"No style called {name!r}. Styles: {', '.join(styles())}")
    meta = json.loads((d / "template.json").read_text(encoding="utf-8-sig"))
    html = (d / "index.html").read_text(encoding="utf-8-sig")
    m = re.search(r"data-composition-variables='([^']*)'", html)
    decl = json.loads(unescape(m.group(1))) if m else []
    return d, meta, decl


def find_style_json(explicit):
    if explicit:
        p = Path(explicit).expanduser()
        if not p.exists():
            sys.exit(f"--style-json {p} does not exist")
        return p
    settings = KIT_DIR / "settings.md"
    if settings.exists():
        m = re.search(r"^-\s*Brand template:\s*(\S.*)$", settings.read_text(encoding="utf-8-sig"), re.M)
        if m:
            p = Path(m.group(1).strip()).expanduser().parent / "style.json"
            if p.exists():
                return p
    p = KIT_DIR / "style.json"
    return p if p.exists() else None


def coerce(decl_by_id, key, value):
    d = decl_by_id[key]
    if d.get("type") == "number":
        try:
            return float(value) if "." in str(value) else int(value)
        except ValueError:
            sys.exit(f"{key} must be a number, got {value!r}")
    if d.get("type") == "color" and not re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", str(value)):
        sys.exit(f"{key} must be a hex colour like #2F6FED, got {value!r}")
    return str(value)


def resolve_vars(name, decl, meta, args, extra, brand):
    by_id = {d["id"]: d for d in decl}
    norm = {k.replace("-", "_").lower(): k for k in by_id}
    values, applied = {}, []
    if brand:  # brand colours
        st = json.loads(brand.read_text(encoding="utf-8-sig"))
        cols = st.get("colours", {})
        for var_id, key in meta.get("brand_colours", {}).items():
            if cols.get(key) and var_id in by_id:
                values[var_id] = cols[key]
                applied.append(f"{var_id}<-{key}")
    if args.vars:
        for k, v in json.loads(Path(args.vars).expanduser().read_text(encoding="utf-8-sig")).items():
            if k not in by_id:
                sys.exit(f"{args.vars}: {name} has no variable {k!r}. It has: {', '.join(by_id)}")
            values[k] = coerce(by_id, k, v)
    pairs = list(args.set or [])
    i = 0
    while i < len(extra):  # --<id> value  /  --<id>=value
        tok = extra[i]
        if not tok.startswith("--"):
            sys.exit(f"Unexpected argument {tok!r}. Variables go as --<id> \"value\"; see --show {name}")
        if "=" in tok:
            pairs.append(tok[2:])
            i += 1
        else:
            if i + 1 >= len(extra):
                sys.exit(f"{tok} needs a value")
            pairs.append(f"{tok[2:]}={extra[i + 1]}")
            i += 2
    for p in pairs:
        if "=" not in p:
            sys.exit(f"--set needs id=value, got {p!r}")
        k, v = p.split("=", 1)
        k = norm.get(k.replace("-", "_").lower())
        if not k:
            sys.exit(f"{name} has no variable {p.split('=')[0]!r}. It has: {', '.join(by_id)}")
        values[k] = coerce(by_id, k, v)
    for k, v in values.items():  # length limits are the layout's limits
        ml = by_id[k].get("maxLength")
        if ml and isinstance(v, str) and len(v) > ml:
            sys.exit(f"{k} is {len(v)} characters; {name} fits {ml} at most. Shorten it (cut words, "
                     f"don't squeeze): {v!r}")
    return values, applied


def apply_font(proj, meta, brand):
    """Copy the brand font into the project and point the style's font variable at it."""
    spec = meta.get("brand_font")
    if not (brand and spec):
        return None
    st = json.loads(brand.read_text(encoding="utf-8-sig"))
    font = st.get("font")
    if not font:
        return None
    src = Path(font).expanduser()
    if not src.exists():
        print(f"warning: brand font {src} not found; keeping the style's own font", file=sys.stderr)
        return None
    fonts = proj / "assets" / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)
    dst = fonts / ("brand" + src.suffix.lower())
    shutil.copyfile(src, dst)  # contents only: system fonts carry flags copy2 cannot set
    fmt = {".ttf": "truetype", ".otf": "opentype", ".ttc": "collection"}.get(dst.suffix, "truetype")
    css = (f'<style id="kit-brand-font">@font-face{{font-family:"KitBrand";'
           f'src:url("assets/fonts/{dst.name}") format("{fmt}");font-weight:100 1000;}}'
           f':root{{{spec["css_var"]}:"KitBrand",{spec.get("fallback", "sans-serif")};}}</style>')
    index = proj / "index.html"
    html = index.read_text(encoding="utf-8-sig")
    html = html.replace(FONT_MARK, css) if FONT_MARK in html else html.replace("</head>", css + "</head>")
    index.write_text(html, encoding="utf-8")
    return src.name


def render_one(name, out, values, meta, brand, args):
    tdir = TEMPLATES / name
    out = Path(out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"motion-{name}-"))
    proj = tmp / name
    try:
        shutil.copytree(tdir, proj, ignore=shutil.ignore_patterns("template.json", ".hyperframes", "*.mp4"))
        font = apply_font(proj, meta, brand)
        vf = tmp / "vars.json"
        vf.write_text(json.dumps(values, indent=1), encoding="utf-8")
        raw = tmp / "render.mp4"
        # Full path, so Windows can run npx.cmd (subprocess only finds .exe files by bare name).
        cmd = [shutil.which("npx") or "npx", "--yes", HYPERFRAMES, "render", "--output", str(raw), "--quality", args.quality,
               "--workers", str(args.workers), "--fps", "30", "--variables-file", str(vf)]
        print(f"Rendering {name} -> {out}" + (f"  (brand font {font})" if font else ""))
        t0 = time.time()
        r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True, encoding="utf-8", errors="replace")
        took = time.time() - t0
        if r.returncode or not raw.exists() or raw.stat().st_size == 0:
            tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-25:])
            sys.exit(f"Render of {name} failed after {took:.0f}s:\n{tail}\n"
                     f"Run `npx hyperframes doctor` to check Chrome and FFmpeg.")
        # A silent stereo track: no sound in the clip, but editors and add_sfx.py (which mixes into
        # the video's own audio) need an audio stream to be there. The picture is copied untouched.
        a = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-f", "lavfi", "-i",
                            "anullsrc=r=48000:cl=stereo", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                            "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if a.returncode:
            shutil.copyfile(raw, out)
            print("  warning: could not add the silent audio track; the clip has no audio stream",
                  file=sys.stderr)
        cues = out.with_name(out.stem + ".cues.json")
        cues.write_text(json.dumps(meta.get("cues", []), indent=1), encoding="utf-8")
        print(f"  done in {took:.1f}s  ({out.stat().st_size / 1e6:.1f} MB, {meta.get('duration')} s)")
        print(f"  sound cues: {cues}")
        return took
    finally:
        if args.keep:
            print(f"  kept the project at {proj} (open it with `npx hyperframes preview` there)")
        else:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="Render a motion-style insert clip from a template.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__,
                                 allow_abbrev=False)
    ap.add_argument("style", nargs="?", help="style name (see --list)")
    ap.add_argument("-o", "--output", help="output .mp4 path")
    ap.add_argument("--vars", help="JSON file of variable values, e.g. {\"headline\": \"...\"}")
    ap.add_argument("--set", action="append", metavar="ID=VALUE", help="set one variable (repeatable)")
    ap.add_argument("--list", action="store_true", help="list the styles")
    ap.add_argument("--show", metavar="STYLE", help="show a style's variables, limits and defaults")
    ap.add_argument("--batch", metavar="JOBS.json", help="render a list of jobs one after another")
    ap.add_argument("--style-json", help="brand style.json to use (default: the kit's, if any)")
    ap.add_argument("--no-brand", action="store_true", help="ignore style.json; use the style's own look")
    ap.add_argument("--quality", default="looks", choices=["draft", "looks", "delivery"],
                    help="draft for quick checks, looks (default), delivery for the final")
    ap.add_argument("--workers", type=int, default=2, help="Chrome workers (default 2; ~256 MB each)")
    ap.add_argument("--keep", action="store_true", help="keep the temporary project for editing")
    args, extra = ap.parse_known_args()

    if args.list:
        for s in styles():
            m = json.loads((TEMPLATES / s / "template.json").read_text(encoding="utf-8-sig"))
            print(f"{s:<14} {m.get('duration', '?'):>4} s  {m.get('summary', '')}")
        return
    if args.show:
        d, meta, decl = load_style(args.show)
        print(f"{args.show}: {meta.get('summary', '')}\nBest for: {meta.get('best_for', '')}\n")
        for v in decl:
            lim = f" (max {v['maxLength']} chars)" if v.get("maxLength") else ""
            print(f"  --{v['id'].replace('_', '-'):<16} {v.get('type', 'string'):<7} {v.get('label', '')}{lim}\n"
                  f"  {'':<16} default: {v.get('default')!r}")
        bc = meta.get("brand_colours", {})
        if bc:
            print("\nBrand colours used: " + ", ".join(f"{k} <- colours.{v}" for k, v in bc.items()))
        return

    if not shutil.which("npx"):
        sys.exit("npx not found. Install Node.js 22 or newer from nodejs.org, then try again.")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found. Install it (macOS: `brew install ffmpeg`, Windows: `winget install Gyan.FFmpeg`), then try again.")
    brand = None if args.no_brand else find_style_json(args.style_json)
    if brand:
        print(f"Brand look from {brand}")

    if args.batch:
        jobs = json.loads(Path(args.batch).expanduser().read_text(encoding="utf-8-sig"))
        total = 0.0
        for j, job in enumerate(jobs, 1):
            d, meta, decl = load_style(job["style"])
            ns = argparse.Namespace(**{**vars(args), "vars": None, "set": [f"{k}={v}" for k, v in
                                                                            job.get("vars", {}).items()]})
            values, _ = resolve_vars(job["style"], decl, meta, ns, [], brand)
            print(f"[{j}/{len(jobs)}]", end=" ")
            total += render_one(job["style"], job["output"], values, meta, brand, args)
        print(f"Batch done: {len(jobs)} clips in {total:.0f}s")
        return

    if not args.style:
        ap.error("give a style name (see --list), or --batch")
    if not args.output:
        ap.error("give an output path with -o")
    d, meta, decl = load_style(args.style)
    values, applied = resolve_vars(args.style, decl, meta, args, extra, brand)
    if applied:
        print("  brand colours: " + ", ".join(applied))
    render_one(args.style, args.output, values, meta, brand, args)


if __name__ == "__main__":
    main()
