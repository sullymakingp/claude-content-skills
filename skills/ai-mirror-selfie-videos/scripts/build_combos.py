#!/usr/bin/env python3
"""Render every ordering of a set of clips as separate 9:16 TikTok videos.

Give it labelled clips (A, B, C ...), an optional hook that always goes
first, and optional caption PNGs. It renders one MP4 per permutation,
normalised to 1080x1920 30fps H.264, with a silent AAC track (TikTok wants
an audio stream even when you add a trending sound at upload).

3 clips -> 6 orders (ABC ACB BAC BCA CAB CBA). 4 clips taken 3 at a time
-> 24 orders; 4 at a time -> another 24. Use --orders to pick just some.

Caption PNGs are overlaid with a 0.25s fade in/out. Each caption input is
bounded with -t, which avoids the ffmpeg infinite-loop bug (a looped PNG
without -t makes ffmpeg render forever).

Examples:
  # Hook + 3 body clips, one caption from the end of the hook to the end
  python3 build_combos.py --hook hook.mp4 --clip A=wide1.mp4 --clip B=close.mp4 \
      --clip C=wide2.mp4 --caption cap.png --prefix Northwind_LinenMidi --tag Hook \
      --out-dir ~/Movies/VideoKit/2026-01-10_linen-midi/finals --post-caption-file captions.txt

  # Treadmill: 3 clips of 4.5s each, four timed captions, no hook
  python3 build_combos.py --clip D=walk.mp4 --clip K=kiss.mp4 --clip H=heart.mp4 \
      --clip-dur 4.5 --trim-start 0.1 --caption b1.png:0:3.5 --caption b2.png:3.5:7.5 \
      --caption b3.png:7.5:11 --caption b4.png:11:end --tag TM --prefix Northwind_Dress --out-dir out

  # Just print the ffmpeg commands
  python3 build_combos.py --clip A=a.mp4 --clip B=b.mp4 --dry-run
"""
import argparse
import itertools
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H, FPS = 1080, 1920, 30
NORM = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS}"
GRADE = "eq=contrast=1.04:saturation=0.98:gamma=1.02"
FADE = 0.25


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode != 0:
        sys.exit(f"ffprobe could not read {path}: {out.stderr.strip()}")
    return float(json.loads(out.stdout)["format"]["duration"])


def parse_clip(value):
    if "=" not in value:
        raise argparse.ArgumentTypeError("use LABEL=path, e.g. A=wide1.mp4")
    label, path = value.split("=", 1)
    if not label or not label.isalnum():
        raise argparse.ArgumentTypeError(f"label must be letters/numbers, got '{label}'")
    return label, Path(path).expanduser()


def parse_caption(value):
    # Times are only taken from the end, so a Windows drive letter (C:\...) stays part of the path.
    m = re.match(r"^(.*?)(?::([\d.]*))?(?::([\d.]*|end))?$", value)
    path = Path(m.group(1)).expanduser()
    start = m.group(2) or None
    end = m.group(3) or None
    return path, start, end


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--clip", action="append", type=parse_clip, required=True,
                   help="LABEL=path; repeat for each body clip (A=..., B=..., C=...)")
    p.add_argument("--hook", type=Path, help="clip that always plays first in every combo")
    p.add_argument("--hook-dur", type=float, help="cut the hook to this many seconds")
    p.add_argument("--flash", type=float, default=0.0,
                   help="white flash (seconds) between hook and first body clip; 0 = hard cut")
    p.add_argument("--size", type=int, help="clips per combo (default: all clips)")
    p.add_argument("--orders", help="comma list of orders to render, e.g. ABC,BCA (default: every permutation)")
    p.add_argument("--singles", action="store_true", help="also render each clip on its own (with the hook if given)")
    p.add_argument("--clip-dur", type=float, help="cut every body clip to this many seconds")
    p.add_argument("--trim-start", type=float, default=0.0,
                   help="skip this many seconds at the start of each body clip (0.1 hides AI first-frame stutter)")
    p.add_argument("--caption", action="append", type=parse_caption, default=[],
                   help="PNG[:START[:END]] overlay. START default = end of hook (or 0); END default/'end' = video end")
    p.add_argument("--grade", action="store_true", help=f"apply a light natural grade ({GRADE})")
    p.add_argument("--no-audio", action="store_true", help="no audio stream at all (default adds silent AAC)")
    p.add_argument("--prefix", default="combo", help="filename prefix, e.g. Brand_ProductSlug")
    p.add_argument("--tag", default="", help="text before the order code, e.g. Hook -> prefix_HookABC.mp4")
    p.add_argument("--out-dir", type=Path, default=Path("."), help="where finished videos go")
    p.add_argument("--post-caption-file", type=Path,
                   help="text file, one post caption per line; rotated across the videos and written as a .txt beside each")
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--preset", default="fast", help="x264 preset (fast is plenty for TikTok)")
    p.add_argument("--dry-run", action="store_true", help="print the ffmpeg commands and stop")
    args = p.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg/ffprobe not found. Install with: " + ("winget install Gyan.FFmpeg" if sys.platform == "win32" else "brew install ffmpeg"))

    clips = dict()
    for label, path in args.clip:
        if label in clips:
            sys.exit(f"label {label} used twice")
        if not path.exists():
            sys.exit(f"clip not found: {path}")
        clips[label] = path
    if args.hook and not args.hook.expanduser().exists():
        sys.exit(f"hook not found: {args.hook}")
    for cap, _, _ in args.caption:
        if not cap.exists():
            sys.exit(f"caption PNG not found: {cap}")

    labels = list(clips)
    size = args.size or len(labels)
    if args.orders:
        orders = [list(o.strip()) if all(len(l) == 1 for l in labels) else o.strip().split("+")
                  for o in args.orders.split(",") if o.strip()]
        for o in orders:
            for l in o:
                if l not in clips:
                    sys.exit(f"order uses unknown label '{l}'")
    else:
        orders = [list(o) for o in itertools.permutations(labels, size)]
    if args.singles:
        orders = [[l] for l in labels] + orders

    body_dur = {}
    for l, path in clips.items():
        d = (probe_duration(path) if not args.dry_run else 5.0) - args.trim_start
        body_dur[l] = min(d, args.clip_dur) if args.clip_dur else d
    hook_dur = 0.0
    if args.hook:
        hd = probe_duration(args.hook.expanduser()) if not args.dry_run else 3.0
        hook_dur = min(hd, args.hook_dur) if args.hook_dur else hd

    captions_text = []
    if args.post_caption_file:
        captions_text = [l.strip() for l in args.post_caption_file.expanduser().read_text(encoding="utf-8-sig").splitlines() if l.strip()]

    out_dir = args.out_dir.expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    for n, order in enumerate(orders):
        code = "".join(order)
        name = f"{args.prefix}_{args.tag}{code}.mp4"
        out = out_dir / name
        total = hook_dur + sum(body_dur[l] for l in order)

        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
        filters, seg = [], []
        idx = 0
        grade = f",{GRADE}" if args.grade else ""
        if args.hook:
            cmd += ["-i", str(args.hook.expanduser())]
            f = f"[{idx}:v]{NORM}{grade},trim=duration={hook_dur:.3f},setpts=PTS-STARTPTS"
            if args.flash > 0:
                f += f",fade=t=out:st={max(hook_dur - args.flash, 0):.3f}:d={args.flash}:color=white"
            filters.append(f + f"[v{idx}]")
            seg.append(f"[v{idx}]")
            idx += 1
        for j, l in enumerate(order):
            cmd += ["-i", str(clips[l])]
            f = (f"[{idx}:v]{NORM}{grade},trim=start={args.trim_start}:duration={body_dur[l]:.3f},"
                 f"setpts=PTS-STARTPTS")
            if j == 0 and args.hook and args.flash > 0:
                f += f",fade=t=in:st=0:d={args.flash}:color=white"
            filters.append(f + f"[v{idx}]")
            seg.append(f"[v{idx}]")
            idx += 1
        filters.append(f"{''.join(seg)}concat=n={len(seg)}:v=1:a=0[base]")
        last = "[base]"
        for k, (cap, s, e) in enumerate(args.caption):
            start = float(s) if s not in (None, "body") else (hook_dur if args.hook else 0.0)
            end = total if e in (None, "end") else min(float(e), total)
            if end <= start:
                continue
            # Bounded loop: -t stops the PNG input, so ffmpeg can never run forever.
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(cap)]
            filters.append(
                f"[{idx}:v]format=rgba,fade=t=in:st={start:.3f}:d={FADE}:alpha=1,"
                f"fade=t=out:st={max(end - FADE, start):.3f}:d={FADE}:alpha=1[c{k}]")
            filters.append(f"{last}[c{k}]overlay=0:0:enable='between(t,{start:.3f},{end:.3f})'[o{k}]")
            last = f"[o{k}]"
            idx += 1
        maps = ["-map", last]
        if not args.no_audio:
            cmd += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
            maps += ["-map", f"{idx}:a", "-c:a", "aac", "-b:a", "128k"]
        else:
            maps += ["-an"]
        cmd += ["-filter_complex", ";".join(filters)] + maps + [
            "-t", f"{total:.3f}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", args.preset,
            "-crf", str(args.crf), "-movflags", "+faststart", str(out)]

        if args.dry_run:
            print(shlex.join(cmd) + "\n")
            continue
        print(f"[{n + 1}/{len(orders)}] {name}  ({total:.1f}s)")
        res = subprocess.run(cmd)
        if res.returncode != 0:
            sys.exit(f"ffmpeg failed on {name}")
        if captions_text:
            out.with_suffix(".txt").write_text(captions_text[n % len(captions_text)] + "\n", encoding="utf-8")

    if not args.dry_run:
        print(f"done: {len(orders)} video(s) in {out_dir}")


if __name__ == "__main__":
    main()
