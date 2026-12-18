#!/usr/bin/env python3
"""Lay word-aligned b-roll under the cut voiceover and render 9:16.

    python3 build_video.py <shots.json> [--only 3 15] [--small]

shots.json (paths may be absolute, start with ~, or be relative to the shots.json folder):
{
  "vo": "vo.wav",
  "out": "my-week_9x16.mp4",
  "shots": [
    {"t": 0.00, "clip": "~/Movies/VideoKit/footage/street/walk.MOV", "in": 6.5, "cx": 0.5, "note": "As long as the stall pays for itself"},
    {"t": 1.60, "clip": "~/Movies/VideoKit/footage/gym/plates.MOV",    "in": 66,  "cx": 0.1, "note": "that's all I care about"}
  ]
}
`t` is when the shot starts in the VO: put it on the word it illustrates (from vo_words.json).
A shot runs until the next one's `t`. `cx` slides the 9:16 crop across a landscape frame
(0 = left edge, 0.5 = centre, 1 = right edge). Optional `zoom` (e.g. 1.45) punches in from the
full-res source and `cy` places the window vertically (0.75 = keep the lower part): use it to
crop out a shelf, ceiling or anything distracting at the edges.

HDR and wide-colour sources (iPhone HLG, Display P3) are tone-mapped to SDR before cutting
(macOS: avconvert; Windows and Linux: ffmpeg zscale + tonemap; see hdr_to_sdr.py). Without
that they come out washed out beside SDR clips, which reads as a bad grade.
Converted windows are cached in <out dir>/_sdr/, so re-renders are quick.
`--only` re-renders just those shot indices.

Writes the master and a QC sheet (one frame from the middle of every shot, HDR-converted
shots marked with *). Read the QC sheet. `--small` also writes a `_small.mp4` under 50 MB,
handy for sending to a phone.
Never run two builds in the same folder at once: they share _seg/ and overwrite each other.
"""
import argparse, json, subprocess, sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hdr_to_sdr import to_sdr  # noqa: E402

W, H, FPS = 1080, 1920, 30
WIDE_COLOUR = {"arib-std-b67", "smpte2084", "bt2020", "smpte432", "smpte431"}


def run(a):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"{' '.join(map(str, a[:6]))}...\n{r.stderr[-600:]}{r.stdout[-300:]}")
    return r


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)


def needs_sdr(src):
    s = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=color_transfer,color_primaries", "-of", "json", str(src)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)["streams"][0]
    return bool({s.get("color_transfer"), s.get("color_primaries")} & WIDE_COLOUR)


def sdr_window(src, tin, length, cache):
    if not needs_sdr(src):
        return src, tin
    cache.mkdir(exist_ok=True)
    pre = min(0.5, tin)
    out = cache / f"{src.stem}_{tin:.2f}_{length:.2f}.mov"
    if not out.exists():
        to_sdr(src, out, start=tin - pre, duration=length + pre + 0.5)
    return out, pre


def vf(cx, cy=0.5, zoom=1.0):
    """Fill 9:16, optionally zoom in, then place the crop window.

    zoom > 1 punches in from the full-resolution source (not by blowing up the 1080 frame),
    cx / cy say where the window sits: 0 = left/top edge, 0.5 = centre, 1 = right/bottom.
    Use it to lose a shelf or ceiling: zoom 1.45, cy 0.75 keeps the lower part of the frame.
    """
    zw, zh = int(W * zoom) // 2 * 2, int(H * zoom) // 2 * 2
    return (f"scale={zw}:{zh}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*{cy},fps={FPS},format=yuv420p,setsar=1")


def main():
    ap = argparse.ArgumentParser(description="Lay word-aligned b-roll under a voiceover and render 9:16.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("shots", help="shots.json (format below)")
    ap.add_argument("--only", type=int, nargs="*", help="re-render only these shot indices")
    ap.add_argument("--small", action="store_true", help="also write a _small.mp4 under 50 MB")
    a = ap.parse_args()
    shots_path = Path(a.shots).expanduser().resolve()
    spec, base = json.loads(shots_path.read_text(encoding="utf-8-sig")), shots_path.parent
    res = lambda p: (lambda q: q if q.is_absolute() else base / q)(Path(p).expanduser())
    vo, out = res(spec["vo"]), res(spec["out"])
    shots = sorted(spec["shots"], key=lambda s: s["t"])
    total = dur(vo)
    work = out.parent / "_seg" / out.stem; work.mkdir(parents=True, exist_ok=True)   # one folder per video, so builds never mix shots
    cache = out.parent / "_sdr"

    parts, hdr = [], set()
    for i, s in enumerate(shots):
        t1 = shots[i + 1]["t"] if i + 1 < len(shots) else total
        length = t1 - s["t"]
        src = res(s["clip"])
        if not src.exists():
            sys.exit(f"shot {i}: missing {src}")
        tin = float(s.get("in", 0))
        if length <= 0:
            sys.exit(f"shot {i}: starts at {s['t']} but the next starts at {t1}")
        if length > dur(src) - tin + 0.01:
            sys.exit(f"shot {i} {src.name}: needs {length:.2f}s from {tin}s, clip is {dur(src):.2f}s")
        p = work / f"{i:02d}.mp4"
        if needs_sdr(src):
            hdr.add(i)
        if a.only is None or i in a.only or not p.exists():
            vsrc, vtin = sdr_window(src, tin, length, cache)
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{vtin}", "-i", str(vsrc), "-t", f"{length:.3f}", "-an",
                 "-vf", vf(s.get("cx", 0.5), s.get("cy", 0.5), s.get("zoom", 1.0)), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                 "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(p)])
        parts.append(p)

    lst = work / "list.txt"
    lst.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in parts), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(vo),
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(out)])
    small = out.with_name(out.stem + "_small.mp4")
    if a.small:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-c:v", "libx264", "-preset", "slow", "-crf", "27",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", str(small)])

    # QC sheet: one frame from the middle of every shot
    from PIL import Image, ImageDraw
    cw, ch, cols = 120, 228, 10
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (cw * cols, ch * rows), (18, 18, 20)); d = ImageDraw.Draw(sheet)
    for i, s in enumerate(shots):
        t1 = shots[i + 1]["t"] if i + 1 < len(shots) else total
        f = work / f"qc{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{(s['t'] + t1) / 2:.2f}", "-i", str(out),
                        "-frames:v", "1", "-vf", f"scale={cw}:-1", str(f)])
        x, y = (i % cols) * cw, (i // cols) * ch
        if f.exists():
            sheet.paste(Image.open(f), (x, y + 14))
        label = f"{i} {Path(s['clip']).stem[:12]}" + (" *" if i in hdr else "")
        d.text((x + 2, y + 1), label, fill=(120, 220, 140) if i in hdr else (255, 210, 120))
    qc = out.with_name(out.stem + "_qc.png"); sheet.save(qc)

    for p in work.iterdir():
        if p.suffix == ".jpg" or p.name == "list.txt":
            p.unlink()
    sr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
                         "-of", "csv=p=0", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
    mb = lambda p: p.stat().st_size / 1e6
    print(f"{out}  {dur(out):.2f}s  {len(shots)} shots  audio {sr} Hz  {mb(out):.0f} MB")
    if a.small:
        print(f"{small}  {mb(small):.0f} MB" + ("  ** over 49 MB: raise -crf to 28-29 **" if mb(small) > 49 else ""))
    print(f"QC sheet: {qc}   (HDR-converted shots: {sorted(hdr) or 'none'})")


if __name__ == "__main__":
    main()
