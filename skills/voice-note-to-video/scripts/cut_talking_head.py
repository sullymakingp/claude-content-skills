#!/usr/bin/env python3
"""Cut a talking-to-camera recording (a selfie brain dump) down to the talking-head base edit.

    python3 cut_talking_head.py <edit.json> [--face-cy 880]

edit.json (paths relative to its own folder, or absolute / ~):
{
  "source": "selfie_sdr.mov",          # 9:16, 30 fps, already tone-mapped to SDR (see the skill)
  "words": "words.json",               # transcribe.py output for that same file
  "face_cy": 880,                      # optional: face centre (y) in the 1080x1920 frame
  "beats": [                           # in PLAY order
    {"name": "hook",  "ranges": [[412, 431, "if", "credit"]]},
    {"name": "point1", "ranges": [[12, 40, "So", "jobs"], [44, 58, "and", "anyway"]]}
  ]
}
Each range is [first word index, last word index, first word, last word]. The words are
checked against words.json so a stale transcript can't cut the wrong lines.

Splits every range again at any pause over GAP so dead air goes, and cuts picture and sound
together. Jump cuts are hidden by alternating between a wide and a 1.16x punched-in crop at
every cut. Picture is cut by frame number and every piece's frame count is checked. Sound is
one continuous track: 25 ms handles crossfaded at each join (never fades to silence, which
makes room tone cut in and out), a light clean chain, two-pass linear loudnorm at 48 kHz, and
the denoiser's 25 ms delay trimmed back so lips stay in sync.

Writes base_9x16.mp4, out_words.json (each kept word with its time in the edit, for
captions: animkit's Captions reads it) and pieces.json, next to edit.json.
"""
import sys
import argparse, json, subprocess
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H, FPS = 1080, 1920, 30
GAP = 0.40           # pauses longer than this inside a range are cut out
PAD_IN, PAD_OUT = 0.06, 0.10
ZOOMS = [1.0, 1.16]  # alternate per cut
DENOISE_LAG = 0.025  # afftdn delays the sound by 25 ms (measured by cross-correlating with the source)
FACE_CY = 880        # default face centre in the 1080x1920 source, for the punched-in crop
CLEAN = ("highpass=f=80,afftdn=nr=5:nf=-50,"   # light: nr=10 makes the voice watery
         "equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3800:t=h:w=2200:g=2.5,"
         "acompressor=threshold=-22dB:ratio=2.8:attack=6:release=140:makeup=2")


def run(a):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(r.stderr[-600:])
    return r


def main(spec_path, face_cy=None):
    spec_path = Path(spec_path).expanduser().resolve()
    ROOT = spec_path.parent
    res = lambda p: (lambda q: q if q.is_absolute() else ROOT / q)(Path(p).expanduser())
    spec = json.load(open(spec_path, encoding="utf-8-sig"))
    allw = [w for w in json.load(open(res(spec["words"]), encoding="utf-8-sig"))["words"] if w["type"] == "word"]
    src = res(spec["source"])
    FACE_CY_ = face_cy or spec.get("face_cy", FACE_CY)
    fr = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate,width,height",
              "-of", "json", str(src)]).stdout
    st = json.loads(fr)["streams"][0]
    num, den = (int(x) for x in st["r_frame_rate"].split("/"))
    if abs(num / den - FPS) > 0.05:
        raise SystemExit(f"{src.name} is {num / den:.2f} fps; convert it to 30 fps first "
                         f"(ffmpeg -i in.mov -vf fps=30 -c:a copy out.mov)")

    # 1. pieces: (beat, first word idx, last word idx) with no long pause inside
    pieces = []
    for beat in spec["beats"]:
        for a, b, first, last in beat["ranges"]:
            if allw[a]["text"] != first or allw[b]["text"] != last:
                raise SystemExit(f"{beat['name']} [{a},{b}] expected {first!r}..{last!r}, "
                                 f"got {allw[a]['text']!r}..{allw[b]['text']!r}")
            s = a
            for i in range(a, b):
                if allw[i + 1]["start"] - allw[i]["end"] > GAP:
                    pieces.append((beat["name"], s, i)); s = i + 1
            pieces.append((beat["name"], s, b))

    # 2. source in/out per piece, padded but never into a neighbouring word, snapped to the
    #    source frame grid so every piece is a whole number of frames
    seg_dir = ROOT / "_seg"; seg_dir.mkdir(exist_ok=True)
    out_words, t_out, info, jobs = [], 0.0, [], []
    for k, (beat, a, b) in enumerate(pieces):
        tin = allw[a]["start"] - PAD_IN
        if a > 0:
            tin = max(tin, allw[a - 1]["end"] + 0.02)
        tin = max(tin, 0.0)                      # a first word at 0 s would otherwise seek before the start
        tout = allw[b]["end"] + PAD_OUT
        if b + 1 < len(allw):
            tout = min(tout, allw[b + 1]["start"] - 0.02)
        f0 = round(tin * FPS)
        nfr = max(1, round((tout - tin) * FPS))
        tin = f0 / FPS
        d = nfr / FPS
        z = ZOOMS[k % 2]
        jobs.append((k, f0, nfr, z))
        for i in range(a, b + 1):
            w = allw[i]
            out_words.append({"text": w["text"], "start": round(t_out + w["start"] - tin, 3),
                              "end": round(t_out + w["end"] - tin, 3), "src": i, "beat": beat})
        info.append({"k": k, "beat": beat, "words": [a, b], "f0": f0, "nfr": nfr, "src_in": round(tin, 4),
                     "src_out": round(tin + d, 4), "t": round(t_out, 4), "zoom": z,
                     "text": " ".join(allw[i]["text"] for i in range(a, b + 1))})
        t_out += d
    total_fr = sum(j[2] for j in jobs)

    # 3. picture: each piece cut by frame number (seek to 1s before, then trim exactly 30 frames in)
    def cut_video(job):
        k, f0, nfr, z = job
        pre = min(f0, FPS)                       # frames between the seek point and the piece
        zw, zh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
        y = min(max(FACE_CY_ * z - H / 2, 0), zh - H)
        vf = (f"trim=start_frame={pre}:end_frame={pre + nfr},setpts=PTS-STARTPTS,"
              f"scale={zw}:{zh}:flags=lanczos,crop={W}:{H}:{(zw - W) // 2}:{int(y)},format=yuv420p,setsar=1")
        out = seg_dir / f"v{k:03d}.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{(f0 - pre) / FPS - 0.005:.6f}", "-i", str(src), "-an", "-vf", vf,
             "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-bf", "0", "-r", str(FPS), str(out)])
        got = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                       "stream=nb_read_frames", "-of", "csv=p=0", str(out)]).stdout.strip().strip(","))
        if got != nfr:
            raise SystemExit(f"piece {k}: {got} frames, wanted {nfr}")
        return out
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as ex:
        vparts = list(ex.map(cut_video, jobs))
    lst = seg_dir / "list.txt"
    lst.write_text("".join(f"file '{Path(p).as_posix()}'\n" for p in vparts), encoding="utf-8")
    video = seg_dir / "video.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)])

    # 4. sound: one continuous track. Each piece gets HANDLE seconds of extra source either side,
    #    neighbours crossfade over 2*HANDLE, then HANDLE is trimmed off the very start. Total length
    #    = picture length exactly, and the room tone never drops to silence at a join.
    HANDLE = 0.025
    n = len(jobs)
    chains = [f"[0:a]pan=mono|c0=0.5*c0+0.5*c1,aresample=48000,asplit={n}" + "".join(f"[s{k}]" for k in range(n))]
    for k, f0, nfr, z in jobs:
        a0 = f0 / FPS - HANDLE
        chains.append(f"[s{k}]atrim=start={max(a0, 0):.5f}:end={f0 / FPS + nfr / FPS + HANDLE:.5f},asetpts=PTS-STARTPTS"
                      + (f",adelay={int(round(-a0 * 48000))}S" if a0 < 0 else "") + f"[t{k}]")
    prev = "[t0]"
    for k in range(1, n):
        chains.append(f"{prev}[t{k}]acrossfade=d={2 * HANDLE}:c1=tri:c2=tri[x{k}]"); prev = f"[x{k}]"
    chains.append(f"{prev}atrim=start={HANDLE}:duration={total_fr / FPS:.5f},asetpts=PTS-STARTPTS[aout]")
    raw = seg_dir / "audio_raw.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-filter_complex", ";".join(chains), "-map", "[aout]",
         "-c:a", "pcm_s16le", str(raw)])
    e = subprocess.run(["ffmpeg", "-i", str(raw), "-af", f"{CLEAN},loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(raw), "-map", "0:v", "-map", "1:a",
         "-af", f"{CLEAN},{ln},atrim=start={DENOISE_LAG},asetpts=PTS-STARTPTS,apad=whole_dur={total_fr / FPS:.5f},"
               "aresample=48000,pan=stereo|c0=c0|c1=c0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
         str(ROOT / "base_9x16.mp4")])
    vfr = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                   "stream=nb_read_frames", "-of", "csv=p=0", str(ROOT / "base_9x16.mp4")]).stdout.strip().strip(","))
    if vfr != total_fr:
        raise SystemExit(f"base has {vfr} frames, wanted {total_fr}")
    (ROOT / "out_words.json").write_text(json.dumps(out_words, indent=0), encoding="utf-8")
    (ROOT / "pieces.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(f"{len(pieces)} pieces, {t_out:.1f}s")
    for b in spec["beats"]:
        ps = [x for x in info if x["beat"] == b["name"]]
        print(f"  {b['name']:<11} {ps[0]['t']:6.2f}s  ({len(ps)} pieces)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Cut a selfie talking-head recording from word ranges, picture and sound locked.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("edit", help="edit.json (format below)")
    ap.add_argument("--face-cy", type=int, help="face centre y in the 1080x1920 frame (default 880 or edit.json face_cy)")
    a = ap.parse_args()
    main(a.edit, a.face_cy)
