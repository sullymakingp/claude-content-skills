#!/usr/bin/env python3
"""Turn a folder of raw sound effects into the mix-ready library that add_sfx.py uses.

    python3 build_sfx_library.py <raw folder> [--lib ~/.claude/video-kit/sfx] [--tag]

Put one sound per file in the raw folder (.mp3, .wav, .m4a, .aiff, .ogg, .flac), named after
what it is: pop.mp3, whoosh_soft.wav, click.wav, tick.wav, camera.wav, typing.wav ...
The file name (without extension) becomes the sound's name in cues.json.

Each sound: leading silence trimmed (so its hit sits at the start), 40 ms tail fade,
48 kHz stereo, peaked at -3 dBFS. catalog.json records its length, where its loudest moment
sits (`peak_at`, so a cue lands the hit exactly on a cut) and "verified": false.
Re-running keeps "verified" and "use_for" for sounds already in the catalog.

--tag also sends each sound to ElevenLabs speech-to-text with sound tagging and stores what it
heard (a check for when nobody can listen). That spends ElevenLabs credits; leave it off unless
the user agreed. Either way, the user should listen to each sound once and then you set
"verified": true for the ones they like.

Where to get sounds: see the skill's references/sound-effects.md.
"""
import sys
import argparse, json, os, subprocess, tempfile
from pathlib import Path
import numpy as np

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

AUDIO = {".mp3", ".wav", ".m4a", ".aiff", ".aif", ".ogg", ".flac"}


def sh(a): return subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")


def api_key():
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env = Path.home() / ".claude/video-kit/.env"
    if not k and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k


def main():
    ap = argparse.ArgumentParser(description="Build the sound-effect library (wav files + catalog.json) for add_sfx.py.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("raw", help="folder of raw sound files")
    ap.add_argument("--lib", default=str(Path.home() / ".claude/video-kit/sfx"), help="library folder to write")
    ap.add_argument("--tag", action="store_true", help="ask ElevenLabs what each sound is (paid)")
    a = ap.parse_args()
    raw_dir, lib = Path(a.raw).expanduser(), Path(a.lib).expanduser()
    lib.mkdir(parents=True, exist_ok=True)
    old = json.loads((lib / "catalog.json").read_text(encoding="utf-8-sig")) if (lib / "catalog.json").exists() else {}
    key = api_key() if a.tag else ""
    if a.tag and not key:
        raise SystemExit("--tag needs ELEVENLABS_API_KEY in ~/.claude/video-kit/.env")
    cat = dict(old)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "sfx.wav"
        for raw in sorted(p for p in raw_dir.iterdir() if p.suffix.lower() in AUDIO):
            name, out = raw.stem, lib / f"{raw.stem}.wav"
            sh(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-af",
                "silenceremove=start_periods=1:start_threshold=-50dB,aresample=48000", "-ac", "2", str(tmp)])
            vd = sh(["ffmpeg", "-i", str(tmp), "-af", "volumedetect", "-f", "null", "-"]).stderr
            if "max_volume:" not in vd:
                print(f"{name}: silent after trimming, skipped"); continue
            pk = float(vd.split("max_volume:")[1].split("dB")[0])
            dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(tmp)]).stdout)
            sh(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-af",
                f"volume={-3 - pk}dB,afade=t=out:st={max(dur - 0.04, 0):.3f}:d=0.04", "-c:a", "pcm_s16le", str(out)])
            s = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-f", "s16le", "-"],
                                             capture_output=True).stdout, np.int16).astype(float)
            env = np.convolve(np.abs(s), np.ones(480) / 480, "same")
            heard = old.get(name, {}).get("heard_as", "")
            if key:
                r = sh(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", f"xi-api-key: {key}",
                        "-F", f"file=@{out}", "-F", "model_id=scribe_v1", "-F", "tag_audio_events=true"])
                try: heard = json.loads(r.stdout).get("text", "")
                except Exception: heard = "?"
            prev = old.get(name, {})
            cat[name] = {"file": out.name, "dur": round(dur, 3), "peak_at": round(float(np.argmax(env)) / 48000, 3),
                         "raw_peak_db": round(pk, 1), "heard_as": heard,
                         "verified": prev.get("verified", False), "use_for": prev.get("use_for", "")}
            print(f"{name:14s} {dur:5.2f}s  peak@{cat[name]['peak_at']:.2f}s  raw {pk:6.1f} dB"
                  + (f"  heard: {heard!r}" if heard else "") + ("" if cat[name]["verified"] else "  (unverified)"))
    (lib / "catalog.json").write_text(json.dumps(cat, indent=1), encoding="utf-8")
    print(f"\n{len(cat)} sounds in {lib / 'catalog.json'}")


if __name__ == "__main__":
    main()
