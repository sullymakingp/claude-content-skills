#!/usr/bin/env python3
"""Mix sound effects from your sound library under a finished video.

    python3 add_sfx.py <video.mp4> <cues.json> [-o out.mp4] [--lib <folder>]

cues.json: [{"t": 7.00, "sfx": "whoosh_soft", "gain": -10, "why": "gym -> kitchen"}, ...]
  t     the moment the sound's loudest point should land (a cut, a pop-in), in seconds
  sfx   a name from the library's catalog.json
  gain  dB applied to the library file (peaked at -3 dBFS). The voice sits at about -14 LUFS,
        so -8 to -12 sits an effect just under it. -15 to -20 is inaudible on a phone.
        Defaults per sound are in DEFAULT_GAIN; anything else defaults to -10.

The library is a folder of .wav files plus catalog.json, made by build_sfx_library.py.
Default location: ~/.claude/video-kit/sfx/. The picture is copied untouched; the mix gets a
-1.5 dBTP limiter. Sounds marked "verified": false in the catalog are refused unless
--allow-unverified: set "verified": true once the user has listened to a sound and likes it.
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

DEFAULT_LIB = Path.home() / ".claude" / "video-kit" / "sfx"
DEFAULT_GAIN = {"whoosh_soft": -10, "pop": -8, "click": -10, "tick": -9, "camera": -9, "impact": -10, "typing": -14}


def main():
    ap = argparse.ArgumentParser(description="Mix sound effects under a video so each hit lands on its cue.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("video", help="finished video (its picture is copied untouched)")
    ap.add_argument("cues", help="cues.json (format below)")
    ap.add_argument("-o", help="output file (default <video>_sfx.mp4)")
    ap.add_argument("--lib", default=str(DEFAULT_LIB), help=f"sound library folder (default {DEFAULT_LIB})")
    ap.add_argument("--allow-unverified", action="store_true", help="allow sounds nobody has listened to yet")
    a = ap.parse_args()
    lib = Path(a.lib).expanduser()
    if not (lib / "catalog.json").exists():
        raise SystemExit(f"No sound library at {lib} (no catalog.json). Build one with build_sfx_library.py.")
    cat = json.load(open(lib / "catalog.json", encoding="utf-8-sig"))
    cues = json.load(open(Path(a.cues).expanduser(), encoding="utf-8-sig"))
    out = a.o or str(Path(a.video).with_name(Path(a.video).stem + "_sfx.mp4"))

    inputs, chains, labels = ["-i", a.video], [], []
    for k, c in enumerate(cues):
        if c["sfx"] not in cat:
            raise SystemExit(f"{c['sfx']} is not in {lib / 'catalog.json'} (have: {', '.join(sorted(cat))})")
        s = cat[c["sfx"]]
        if not s.get("verified") and not a.allow_unverified:
            raise SystemExit(f"{c['sfx']} is unverified (nobody has listened to it). Ask the user to play "
                             f"{lib / s['file']}, then set \"verified\": true in catalog.json")
        start = max(c["t"] - s["peak_at"], 0)
        gain = c.get("gain", DEFAULT_GAIN.get(c["sfx"], -10))
        inputs += ["-i", str(lib / s["file"])]
        chains.append(f"[{k + 1}:a]volume={gain}dB,adelay={int(start * 1000)}|{int(start * 1000)}[s{k}]")
        labels.append(f"[s{k}]")
    mix = (";".join(chains) + ";" + f"[0:a]{''.join(labels)}amix=inputs={len(cues) + 1}:duration=first:normalize=0,"
           "alimiter=limit=0.84:level=false,aresample=48000[a]")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", mix, "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(r.stderr[-500:])
    print(f"{out}: {len(cues)} effects")
    for c in cues:
        print(f"  {c['t']:6.2f}s  {c['sfx']:<12} {c.get('gain', DEFAULT_GAIN.get(c['sfx'], -10)):>4} dB  {c.get('why', '')}")


if __name__ == "__main__":
    main()
