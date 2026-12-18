#!/usr/bin/env python3
"""Join cut hooks, middles and calls to action into finished 9:16 videos.

    assemble.py --job JOB_DIR                      every hook x middle x CTA combination
    assemble.py --job JOB_DIR --count 6            6 combinations, spread so every clip gets used
    assemble.py --job JOB_DIR --pick 1,2,1 --pick 3,1,2   exact combinations (hook,middle,cta)
    assemble.py --job JOB_DIR --list               show how many combinations there are

Reads JOB_DIR/segments/segments.json (made by cut_takes.py). Joins are short
crossfades. Optional on-screen caption during the hook, placed in the safe zone by
the safe-zone-overlays skill:

    --caption "STOP EDITING|AT MIDNIGHT"          same caption on every video ("|" = new line)
    --hook-caption 2="3 THINGS|I WISH I KNEW"     caption for videos that use hook 2

Writes JOB_DIR/finals/<name>_H1_M2_C1_9x16.mp4 and a .txt post caption beside each.
No paid calls are made by this script.
"""
import argparse, itertools, json, shutil, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

HERE = Path(__file__).resolve().parent
OVERLAYS = HERE.parent.parent / "safe-zone-overlays" / "scripts" / "overlays.py"


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return float(r.stdout.strip())


def spread(hooks, mids, ctas, count):
    """Pick `count` combinations so each hook, middle and CTA is used as evenly as possible."""
    allc = list(itertools.product(hooks, mids, ctas))
    if count >= len(allc):
        return allc
    used = {("h", h): 0 for h in hooks} | {("m", m): 0 for m in mids} | {("c", c): 0 for c in ctas}
    out = []
    for _ in range(count):
        best = min((c for c in allc if c not in out),
                   key=lambda c: (used[("h", c[0])] + used[("m", c[1])] + used[("c", c[2])],
                                  used[("h", c[0])], c))
        out.append(best)
        used[("h", best[0])] += 1; used[("m", best[1])] += 1; used[("c", best[2])] += 1
    return out


def render_caption(text, pos, out_png, style_file):
    if not OVERLAYS.exists():
        sys.exit(f"The safe-zone-overlays skill is needed for captions. Install it next to this skill ({OVERLAYS}).")
    cmd = [sys.executable, str(OVERLAYS), "card", "--out", str(out_png), "--pos", pos]
    for line in text.split("|"):
        if line.strip():
            cmd += ["--big", line.strip()]
    if style_file:
        cmd += ["--style-file", style_file]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"Caption failed:\n{r.stdout}{r.stderr}")
    if "WARNING" in r.stdout:
        print(r.stdout.strip())


def build(files, out, fade, caption_png, loudnorm):
    durs = [duration(f) for f in files]
    for f, d in zip(files, durs):
        if d <= 2 * fade + 0.1:
            sys.exit(f"{Path(f).name} is only {d:.2f}s, too short for a {fade}s crossfade. Use a smaller --fade.")
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for f in files:
        cmd += ["-i", str(f)]
    if caption_png:
        cmd += ["-i", str(caption_png)]
    fc = ""
    for i in range(len(files)):
        fc += (f"[{i}:v]fps=30,format=yuv420p,settb=AVTB,setpts=PTS-STARTPTS[v{i}];"
               f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}];")
    vl, al, t = "v0", "a0", durs[0]
    for i in range(1, len(files)):
        if fade > 0:
            fc += f"[{vl}][v{i}]xfade=transition=fade:duration={fade}:offset={t - fade:.3f}[xv{i}];"
            fc += f"[{al}][a{i}]acrossfade=d={fade}:c1=tri:c2=tri[xa{i}];"
            t += durs[i] - fade
        else:
            fc += f"[{vl}][{al}][v{i}][a{i}]concat=n=2:v=1:a=1[xv{i}][xa{i}];"
            t += durs[i]
        vl, al = f"xv{i}", f"xa{i}"
    if caption_png:
        end = durs[0] - fade / 2
        fc += f"[{vl}][{len(files)}:v]overlay=0:0:enable='between(t,0,{end:.3f})'[vcap];"
        vl = "vcap"
    an = "loudnorm=I=-14:TP=-1.5:LRA=11," if loudnorm else ""
    fc += f"[{al}]{an}aresample=48000[aout]"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd + ["-filter_complex", fc, "-map", f"[{vl}]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                          str(out)], check=True)
    return t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", required=True, help="the job folder")
    ap.add_argument("--name", help="start of each file name (default: the job folder's name)")
    ap.add_argument("--count", type=int, help="how many videos to make (default: all combinations)")
    ap.add_argument("--pick", action="append", help="hook,middle,cta numbers, e.g. 1,2,1 (repeatable)")
    ap.add_argument("--list", action="store_true", help="only show the clips and number of combinations")
    ap.add_argument("--fade", type=float, default=0.2, help="crossfade length in seconds (0 = hard cut; default 0.2)")
    ap.add_argument("--caption", help="on-screen caption shown during the hook; '|' starts a new line")
    ap.add_argument("--hook-caption", action="append", default=[], help="N=TEXT caption for hook N (repeatable)")
    ap.add_argument("--caption-pos", default="top", help="top (470px), low (1000px) or a pixel number (default top)")
    ap.add_argument("--style-file", help="style.json for the caption (default: from the brand template)")
    ap.add_argument("--post-caption", help="post caption text for the .txt files (default: the spoken hook)")
    ap.add_argument("--no-loudnorm", action="store_true", help="leave the audio level as filmed")
    a = ap.parse_args()

    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit(f"{t} not found. Install it with: " + ("winget install Gyan.FFmpeg" if sys.platform == "win32" else "brew install ffmpeg"))
    job = Path(a.job).expanduser().resolve()
    man = job / "segments" / "segments.json"
    if not man.exists():
        sys.exit(f"{man} not found. Run cut_takes.py first.")
    segs = json.loads(man.read_text(encoding="utf-8-sig"))
    by = {(s["cat"], s["num"]): s for s in segs}
    hooks = sorted(n for c, n in by if c == "hook")
    mids = sorted(n for c, n in by if c == "middle")
    ctas = sorted(n for c, n in by if c == "cta")
    if not hooks or not mids or not ctas:
        sys.exit(f"Need at least one of each. Found hooks {hooks}, middles {mids}, CTAs {ctas}.")
    total = len(hooks) * len(mids) * len(ctas)
    print(f"hooks {hooks}, middles {mids}, CTAs {ctas}: {total} combination(s)")
    if a.list:
        for s in segs:
            print(f"  {s['name']:10} {s['length']:5.1f}s  {s['text'][:80]}")
        return

    if a.pick:
        combos = []
        for p in a.pick:
            try:
                h, m, c = (int(x) for x in p.split(","))
            except ValueError:
                sys.exit(f"--pick must look like 1,2,1, not {p!r}")
            for cat, n in (("hook", h), ("middle", m), ("cta", c)):
                if (cat, n) not in by:
                    sys.exit(f"There is no {cat} {n}.")
            combos.append((h, m, c))
    else:
        combos = spread(hooks, mids, ctas, a.count or total)

    caps = {}
    for hc in a.hook_caption:
        if "=" not in hc:
            sys.exit(f"--hook-caption must look like 2=TEXT, not {hc!r}")
        n, txt = hc.split("=", 1)
        caps[int(n)] = txt
    name = a.name or job.name
    finals = job / "finals"
    with tempfile.TemporaryDirectory() as td:
        rendered = {}
        for h, m, c in combos:
            text = caps.get(h, a.caption)
            png = None
            if text:
                if text not in rendered:
                    rendered[text] = Path(td) / f"cap{len(rendered)}.png"
                    render_caption(text, a.caption_pos, rendered[text], a.style_file)
                png = rendered[text]
            # Clips are looked up in the job's segments folder, so a moved job folder still works.
            files = [job / "segments" / f"{cat}_{n}.mp4" for cat, n in (("hook", h), ("middle", m), ("cta", c))]
            for f in files:
                if not f.exists():
                    sys.exit(f"Missing clip {f}. Run cut_takes.py again.")
            out = finals / f"{name}_H{h}_M{m}_C{c}_9x16.mp4"
            length = build(files, out, a.fade, png, not a.no_loudnorm)
            post = a.post_caption or by[("hook", h)]["text"]
            out.with_suffix(".txt").write_text(post.strip() + "\n", encoding="utf-8")
            print(f"made {out.name}  {length:.1f}s")
    print(f"\n{len(combos)} video(s) in {finals}")


if __name__ == "__main__":
    main()
