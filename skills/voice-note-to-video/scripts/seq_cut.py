#!/usr/bin/env python3
"""Cut a 9:16 edit from many clips, with picture and sound locked: for stories told in the
creator's own recorded voice across several takes (selfie rants, a day out, chats in the car).

    python3 seq_cut.py edit.json

Clip paths may be absolute, start with ~, or be relative to the edit.json's folder; the output
lands in that folder too.

edit.json:
{
  "out": "base_x_9x16.mp4",
  "segments": [
    {"v": "clip.MOV", "vin": 12.3, "dur": 3.1,         # picture: source and in-point, length in seconds
     "a": "same" | null | "other.MOV", "ain": 12.3,     # sound: default = same clip, same in-point; null = silence
     "gain": 0,                                         # dB on this segment's sound
     "mode": "fill" | "inset",                          # inset = landscape clip in a frame over a blurred fill
     "cx": 0.5, "cy": 0.5,                              # crop window position (fill)
     "zoom": 1.0, "zoom_to": 1.0, "zx": 0.5, "zy": 0.5, # optional push-in during the segment, centred on zx, zy
     "speed": 1.0,                                      # <1 = slow motion (picture only)
     "note": "why this shot"}
  ]
}

Each segment is exactly round(dur*30) frames, checked after cutting. Sound is one continuous track:
each segment's audio gets 25 ms handles, neighbours crossfade, total length = picture length. HDR
sources are tone-mapped once (macOS avconvert, elsewhere ffmpeg; cached in _sdr/). Loudness: highpass, gentle
compression, two-pass linear loudnorm to -14 LUFS. No denoiser (it adds 25 ms of lag).
"""
import argparse, json, subprocess, sys, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hdr_to_sdr import to_sdr  # noqa: E402

W, H, FPS, HANDLE = 1080, 1920, 30, 0.025
CHAIN = "highpass=f=80,acompressor=threshold=-22dB:ratio=2.5:attack=6:release=140:makeup=2"


def run(a):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, a[:6]))}…\n{r.stderr[-800:]}")
    return r


def probe(src):
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer",
             "-of", "csv=p=0", str(src)]).stdout.strip()
    return r


def sdr(src, cache):
    """Tone-map an HDR clip once; return the path to use."""
    if not any(k in probe(src) for k in ("arib-std-b67", "smpte2084")):
        return Path(src)
    out = cache / (hashlib.md5(str(src).encode()).hexdigest()[:10] + ".mov")
    if not out.exists():
        to_sdr(src, out)
    return out


def vfilter(s):
    mode = s.get("mode", "fill")
    speed = s.get("speed", 1.0)
    pts = f"setpts=(PTS-STARTPTS)/{speed}," if speed != 1.0 else "setpts=PTS-STARTPTS,"
    if mode == "inset":
        return (f"{pts}fps={FPS},split[a][b];[a]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,"
                f"crop={W // 4}:{H // 4},boxblur=8:2,scale={W}:{H},eq=brightness=-0.08[bg];"
                f"[b]scale=1000:-2,pad=iw+12:ih+12:6:6:white[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2-80,format=yuv420p,setsar=1")
    z0, z1 = s.get("zoom", 1.0), s.get("zoom_to", s.get("zoom", 1.0))
    cx, cy = s.get("cx", 0.5), s.get("cy", 0.5)
    base = f"{pts}fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*{cy}"
    if z0 == 1.0 and z1 == 1.0:
        return base + ",format=yuv420p,setsar=1"
    n = max(1, round(s["dur"] * FPS))
    zx, zy = s.get("zx", 0.5), s.get("zy", 0.5)
    return (base + f",scale={W * 2}:{H * 2},zoompan=z='{z0}+({z1}-{z0})*on/{n}':x='(iw-iw/zoom)*{zx}':"
            f"y='(ih-ih/zoom)*{zy}':d=1:s={W}x{H}:fps={FPS},format=yuv420p,setsar=1")


def main(spec_path):
    spec_path = Path(spec_path).expanduser().resolve()
    spec = json.load(open(spec_path, encoding="utf-8-sig"))
    root = spec_path.parent
    res = lambda p: (lambda q: q if q.is_absolute() else root / q)(Path(p).expanduser())
    cache = root / "_sdr"; cache.mkdir(exist_ok=True)
    seg_dir = root / f"_seq_{spec_path.stem}"; seg_dir.mkdir(exist_ok=True)
    segs = spec["segments"]
    for s in segs:
        s["_v"] = sdr(res(s["v"]), cache)
        s["_n"] = max(1, round(s["dur"] * FPS))

    def cut(k):
        s = segs[k]; speed = s.get("speed", 1.0)
        src_len = s["_n"] / FPS * speed
        pre = min(1.0, s["vin"])
        out = seg_dir / f"v{k:03d}.mp4"
        vf = vfilter(s)
        trim = f"trim=start={pre:.4f}:duration={src_len + 0.2:.4f},"
        graph = f"[0:v]{trim}{vf},tpad=stop_mode=clone:stop_duration=1[o]"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{s['vin'] - pre:.4f}", "-i", str(s["_v"]), "-filter_complex", graph,
             "-map", "[o]", "-frames:v", str(s["_n"]), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-bf", "0",
             "-r", str(FPS), str(out)])
        got = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                       "stream=nb_read_frames", "-of", "csv=p=0", str(out)]).stdout.strip().strip(","))
        if got != s["_n"]:
            raise SystemExit(f"segment {k}: {got} frames, wanted {s['_n']}")
        return out

    with ThreadPoolExecutor(6) as ex:
        parts = list(ex.map(cut, range(len(segs))))
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in parts), encoding="utf-8")
    video = seg_dir / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)])

    # sound: per-segment windows with handles, crossfaded into one track
    wavs = []
    for k, s in enumerate(segs):
        d = s["_n"] / FPS
        w = seg_dir / f"a{k:03d}.wav"
        asrc = s.get("a", "same")
        if asrc is None:
            run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{d + 2 * HANDLE:.5f}",
                 "-c:a", "pcm_s16le", str(w)])
        else:
            src = res(s["v"]) if asrc == "same" else res(asrc)
            ain = s.get("ain", s["vin"])
            a0 = ain - HANDLE
            lead = max(0.0, -a0)
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(a0, 0):.5f}", "-i", str(src), "-t", f"{d + 2 * HANDLE - lead:.5f}",
                 "-af", f"pan=mono|c0=0.5*c0+0.5*c1,aresample=48000,volume={s.get('gain', 0)}dB"
                        + (f",adelay={int(lead * 1000)}" if lead else "") + f",apad=whole_dur={d + 2 * HANDLE:.5f}",
                 "-ac", "1", "-c:a", "pcm_s16le", str(w)])
        wavs.append(w)
    inputs = sum((["-i", str(w)] for w in wavs), [])
    chain, prev = [], "[0:a]"
    for k in range(1, len(wavs)):
        chain.append(f"{prev}[{k}:a]acrossfade=d={2 * HANDLE}:c1=tri:c2=tri[x{k}]"); prev = f"[x{k}]"
    total = sum(s["_n"] for s in segs) / FPS
    chain.append(f"{prev}atrim=start={HANDLE}:duration={total:.5f},asetpts=PTS-STARTPTS[a]")
    raw = seg_dir / "audio.wav"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(chain), "-map", "[a]", "-c:a", "pcm_s16le", str(raw)])
    e = subprocess.run(["ffmpeg", "-i", str(raw), "-af", f"{CHAIN},loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    out = root / spec["out"]
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(raw), "-map", "0:v", "-map", "1:a",
         "-af", f"{CHAIN},{ln},aresample=48000,pan=stereo|c0=c0|c1=c0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(out)])
    t = 0.0
    print(f"{out.name}: {len(segs)} segments, {total:.2f}s")
    for s in segs:
        print(f"  {t:6.2f}s  {Path(s['v']).name[:28]:<28} @{s['vin']:7.2f}  {s['_n'] / FPS:5.2f}s  {s.get('note', '')}")
        t += s["_n"] / FPS


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Cut a frame-exact 9:16 edit from many clips, picture and sound locked.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("edit", help="edit.json (format below)")
    main(ap.parse_args().edit)
