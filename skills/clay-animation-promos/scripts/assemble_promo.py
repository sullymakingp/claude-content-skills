#!/usr/bin/env python3
"""Assemble a clay promo: animated scenes timed to the voiceover, safe-zone text, end card.

    assemble_promo.py JOB/promo.json            build the video
    assemble_promo.py JOB/promo.json --plan     show the timings only

Each scene lasts as long as its voiceover lines plus short pauses. Clips are slowed
(never sped up) to fill the scene and trimmed to fit. Text is rendered by the
safe-zone-overlays skill, so keep that skill installed next to this one.

promo.json (paths are relative to the file's folder):
{
  "out": "finals/promo_9x16.mp4",
  "post_caption": "Before: every evening at the hob. After: dinner sorted. #mealprep",
  "voice_gain_db": 0,
  "music": "", "music_db": -20,
  "scenes": [
    {"clips": ["clips/before.mp4"], "vo": ["vo/line1.mp3"],
     "text": {"style": "hook", "label": "BEFORE", "big": ["EVERY EVENING"], "small": "gone on cooking", "pos": "top"},
     "shift": 0},
    {"clips": ["clips/after.mp4", "clips/after_2.mp4"], "vo": ["vo/line2.mp3"], "tempo": 1.1,
     "text": {"style": "hook", "label": "AFTER", "big": ["DINNER, SORTED"], "pos": "top", "footnote": "*Results vary"}},
    {"end_card": {"title": ["Northwind Kitchen"], "sub": ["Order your first box"], "button": "Link in bio"},
     "vo": ["vo/line3.mp3", "vo/line4.mp3"]}
  ]
}

Scene keys: clips, vo (list), text (card options), image (your own overlay PNG),
end_card (endcard options) or end_image (your own end card PNG), tempo (speed up the
voice, e.g. 1.1), shift (push the picture down N px for headroom), lead, gap, tail
(seconds; defaults 0.2, 0.45, 0.4, and 1.1 tail on an end card).
"""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H, FPS = 1080, 1920, 30
HERE = Path(__file__).resolve().parent
OVERLAYS = HERE.parent.parent / "safe-zone-overlays" / "scripts" / "overlays.py"
FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"Could not read {p}")


def overlay_png(kind, opts, out, style_file):
    if not OVERLAYS.exists():
        sys.exit(f"The safe-zone-overlays skill is needed for text. Install it next to this skill ({OVERLAYS}).")
    cmd = [sys.executable, str(OVERLAYS), kind, "--out", str(out)]
    for k, v in opts.items():
        flag = "--" + k.replace("_", "-")
        if isinstance(v, list):
            for x in v:
                cmd += [flag, str(x)]
        elif isinstance(v, bool):
            if v:
                cmd.append(flag)
        elif v not in (None, ""):
            cmd += [flag, str(v)]
    if style_file:
        cmd += ["--style-file", style_file]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit(f"Overlay failed:\n{r.stdout}{r.stderr}")
    if "WARNING" in r.stdout:
        print(r.stdout.strip())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", help="promo.json")
    ap.add_argument("--plan", action="store_true", help="print the timings and stop")
    ap.add_argument("--style-file", help="style.json for text (default: from the brand template)")
    ap.add_argument("--crf", type=int, default=19)
    a = ap.parse_args()
    for t in ("ffmpeg", "ffprobe"):
        if not shutil.which(t):
            sys.exit(f"{t} not found. Install it with: " + ("winget install Gyan.FFmpeg" if sys.platform == "win32" else "brew install ffmpeg"))

    spec_path = Path(a.spec).expanduser().resolve()
    base = spec_path.parent
    sp = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    rel = lambda p: (base / Path(p).expanduser()) if not Path(p).expanduser().is_absolute() else Path(p).expanduser()
    scenes = sp.get("scenes") or sys.exit("promo.json needs 'scenes'.")

    # ---- timings
    plan, t = [], 0.0
    for n, s in enumerate(scenes):
        is_end = bool(s.get("end_card") or s.get("end_image"))
        tempo = float(s.get("tempo", 1.0))
        vo = [rel(v) for v in s.get("vo", [])]
        for v in vo:
            if not v.exists():
                sys.exit(f"Missing voiceover {v}")
        vd = [duration(v) / tempo for v in vo]
        lead, gap = float(s.get("lead", 0.2)), float(s.get("gap", 0.45))
        tail = float(s.get("tail", 1.1 if is_end else 0.4))
        length = float(s["length"]) if s.get("length") else lead + sum(vd) + gap * max(0, len(vd) - 1) + tail
        starts, x = [], t + lead
        for d in vd:
            starts.append(x); x += d + gap
        clips = [rel(c) for c in s.get("clips", [])]
        for c in clips:
            if not c.exists():
                sys.exit(f"Missing clip {c}")
        if not is_end and not clips:
            sys.exit(f"Scene {n + 1} has no clips and no end card.")
        avail = sum(duration(c) for c in clips) - 0.1 * len(clips) if clips else 0
        slow = max(1.0, length / avail) if clips else 1.0
        plan.append(dict(s=s, end=is_end, tempo=tempo, vo=vo, starts=starts, start=t, length=length, clips=clips, slow=slow))
        t += length
    total = t
    for n, p in enumerate(plan, 1):
        what = "end card" if p["end"] else f"{len(p['clips'])} clip(s), slowed x{p['slow']:.2f}"
        warn = "  <- more than 1.6x slower looks wrong: add an extend clip or shorten the line" if p["slow"] > 1.6 else ""
        print(f"scene {n}: {p['start']:5.2f}s to {p['start'] + p['length']:5.2f}s ({p['length']:.2f}s), {what}, "
              f"{len(p['vo'])} voice line(s){warn}")
    print(f"total {total:.2f}s")
    if a.plan:
        return

    out = rel(sp.get("out", "finals/promo_9x16.mp4"))
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        cmd, fc, idx = ["ffmpeg", "-y", "-v", "error"], "", 0
        vlabels, alabels = [], []

        def add_input(args):
            nonlocal idx
            cmd.extend(args)
            idx += 1
            return idx - 1

        for n, p in enumerate(plan):
            s = p["s"]
            if p["end"]:
                img = rel(s["end_image"]) if s.get("end_image") else td / f"end{n}.png"
                if not s.get("end_image"):
                    overlay_png("endcard", s["end_card"], img, a.style_file)
                i = add_input(["-loop", "1", "-framerate", str(FPS), "-t", f"{p['length']:.3f}", "-i", str(img)])
                fc += f"[{i}:v]{FIT},fps={FPS},format=yuv420p,trim=duration={p['length']:.3f},setpts=PTS-STARTPTS[sv{n}];"
            else:
                ids = [add_input(["-i", str(c)]) for c in p["clips"]]
                shift = int(s.get("shift", 0))
                sh = (f",split[m{n}][e{n}];[e{n}]crop={W}:8:0:0,scale={W}:{shift},gblur=sigma=8[t{n}];"
                      f"[m{n}]crop={W}:{H - shift}:0:0[b{n}];[t{n}][b{n}]vstack,setsar=1") if shift else ""
                parts = ""
                for k, i in enumerate(ids):
                    fc += f"[{i}:v]{FIT},fps={FPS},format=yuv420p,setpts=PTS-STARTPTS[c{n}_{k}];"
                    parts += f"[c{n}_{k}]"
                joined = f"{parts}concat=n={len(ids)}:v=1:a=0" if len(ids) > 1 else f"{parts}null"
                fc += (f"{joined}{sh},setpts={p['slow']:.4f}*PTS,fps={FPS},trim=duration={p['length']:.3f},"
                       f"setpts=PTS-STARTPTS[raw{n}];")
                ov = None
                if s.get("image"):
                    ov = rel(s["image"])
                elif s.get("text"):
                    ov = td / f"text{n}.png"
                    overlay_png("card", s["text"], ov, a.style_file)
                if ov:
                    i = add_input(["-i", str(ov)])
                    fc += f"[raw{n}][{i}:v]overlay=0:0,format=yuv420p[sv{n}];"
                else:
                    fc += f"[raw{n}]null[sv{n}];"
            vlabels.append(f"[sv{n}]")
            for k, (v, st) in enumerate(zip(p["vo"], p["starts"])):
                i = add_input(["-i", str(v)])
                tempo = f"atempo={p['tempo']}," if p["tempo"] != 1.0 else ""
                fc += f"[{i}:a]{tempo}aresample=48000,adelay={int(st * 1000)}:all=1[vo{n}_{k}];"
                alabels.append(f"[vo{n}_{k}]")
        fc += f"{''.join(vlabels)}concat=n={len(vlabels)}:v=1:a=0[v];"
        gain = float(sp.get("voice_gain_db", 0))
        if not alabels:
            i = add_input(["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=48000:cl=stereo"])
            alabels.append(f"[{i}:a]")
        fc += f"{''.join(alabels)}amix=inputs={len(alabels)}:normalize=0,volume={gain}dB,aresample=48000,apad=whole_dur={total:.3f}[voice];"
        if sp.get("music"):
            m = rel(sp["music"])
            if not m.exists():
                sys.exit(f"Missing music {m}")
            i = add_input(["-stream_loop", "-1", "-i", str(m)])
            fc += (f"[{i}:a]aresample=48000,volume={float(sp.get('music_db', -20))}dB,atrim=duration={total:.3f},"
                   f"afade=t=out:st={max(0, total - 1.5):.3f}:d=1.5[mus];[voice][mus]amix=inputs=2:normalize=0[a]")
        else:
            fc += "[voice]anull[a]"
        subprocess.run(cmd + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                              "-preset", "medium", "-crf", str(a.crf), "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                              "-t", f"{total:.3f}", str(out)], check=True)

    # Contact sheet: one frame from each scene, for a quick look.
    frames = [int((p["start"] + p["length"] * 0.6) * FPS) for p in plan]
    sheet = out.with_name(out.stem + "_check.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-vf",
                    "select='" + "+".join(f"eq(n,{f})" for f in frames) + f"',scale=270:480,tile={len(frames)}x1",
                    "-fps_mode", "vfr", "-frames:v", "1", str(sheet)], check=True)
    if sp.get("post_caption"):
        out.with_suffix(".txt").write_text(sp["post_caption"].strip() + "\n", encoding="utf-8")
    else:
        print("note: no post_caption in promo.json; write the .txt caption beside the video.")
    print(f"made {out} ({duration(out):.1f}s)\ncheck sheet: {sheet}")


if __name__ == "__main__":
    main()
