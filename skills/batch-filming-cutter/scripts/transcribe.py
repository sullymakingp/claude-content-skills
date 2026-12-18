#!/usr/bin/env python3
"""Transcribe long takes with word timings (ElevenLabs Scribe) so the spoken labels can be found.

    transcribe.py TAKE [TAKE ...] --out PROJECT_DIR [--yes]

Writes PROJECT_DIR/transcripts/<take name>.words.json for each take.

This spends ElevenLabs speech-to-text credits. Without --yes it only prints how many
minutes of audio it would send and stops, so you can ask first. Takes that already
have a words.json are skipped (no credits), unless you pass --force.

The API key is read from ELEVENLABS_API_KEY in the environment or in
~/.claude/video-kit/.env. It is never printed.
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

KIT = Path.home() / ".claude" / "video-kit"


def api_key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k and (KIT / ".env").exists():
        for line in (KIT / ".env").read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line.startswith("ELEVENLABS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set. Add it to ~/.claude/video-kit/.env (run the video-kit-setup skill).")
    return k


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"Could not read {p}. Is it a video or audio file?")


def scribe(src, key, language=None):
    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / "stt.mp3"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
                        "-b:a", "64k", str(mp3)], check=True)
        cfg = Path(td) / "curl.cfg"  # keeps the key out of the process list
        cfg.write_text(f'header = "xi-api-key: {key}"\n', encoding="utf-8")
        args = ["curl", "-s", "-K", str(cfg), "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text",
                "-F", f"file=@{mp3}", "-F", "model_id=scribe_v1", "-F", "timestamps_granularity=word",
                "-F", "diarize=false", "-F", "tag_audio_events=false"]
        if language:
            args += ["-F", f"language_code={language}"]
        r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit(f"ElevenLabs returned something unexpected: {r.stdout[:300]}")
    if "words" not in d:
        sys.exit(f"Transcription failed: {json.dumps(d)[:300]}")
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("takes", nargs="+", help="the long takes (video or audio)")
    ap.add_argument("--out", required=True, help="the job folder; transcripts go in <out>/transcripts/")
    ap.add_argument("--yes", action="store_true", help="the user has agreed to spend the credits")
    ap.add_argument("--force", action="store_true", help="transcribe again even if a words.json exists")
    ap.add_argument("--language", help="language code, e.g. en (default: auto-detect)")
    a = ap.parse_args()

    for t in ("ffmpeg", "ffprobe", "curl"):
        if not shutil.which(t):
            sys.exit(f"{t} not found. Install ffmpeg with: " + ("winget install Gyan.FFmpeg" if sys.platform == "win32" else "brew install ffmpeg"))
    out = Path(a.out).expanduser() / "transcripts"
    todo, total = [], 0.0
    for t in a.takes:
        p = Path(t).expanduser()
        if not p.exists():
            sys.exit(f"Not found: {p}")
        dest = out / f"{p.stem}.words.json"
        if dest.exists() and not a.force:
            print(f"skip (already transcribed): {p.name} -> {dest}")
            continue
        d = duration(p)
        total += d
        todo.append((p, dest, d))
    if not todo:
        print("Nothing to transcribe.")
        return
    mins = total / 60
    print(f"Would transcribe {len(todo)} take(s), {mins:.1f} minutes of audio in total:")
    for p, _, d in todo:
        print(f"  {p.name}: {d / 60:.1f} min")
    print("ElevenLabs bills speech-to-text by audio length. Check the rate on your plan "
          "(elevenlabs.io > Subscription); this job uses about that many minutes of your allowance.")
    if not a.yes:
        print("\nNot sent. Ask the user, then run again with --yes.")
        sys.exit(3)
    key = api_key()
    out.mkdir(parents=True, exist_ok=True)
    for p, dest, d in todo:
        print(f"transcribing {p.name} ...", flush=True)
        res = scribe(p, key, a.language)
        dest.write_text(json.dumps(res), encoding="utf-8")
        n = sum(1 for w in res["words"] if w.get("type", "word") == "word")
        print(f"  {n} words -> {dest}")


if __name__ == "__main__":
    main()
