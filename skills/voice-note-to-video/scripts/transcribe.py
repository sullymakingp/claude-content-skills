#!/usr/bin/env python3
"""Transcribe a spoken recording with word timings, and print it two ways for editing.

    python3 transcribe.py <recording> --out <project_dir>

Writes <project_dir>/words.json (ElevenLabs Scribe, word granularity) and prints:
  1. phrases split on pauses, with timestamps: to read what was said
  2. every word with its index and time: to write the edit spec against

This spends ElevenLabs credits (speech to text is billed per minute of audio).
The key comes from ELEVENLABS_API_KEY in the environment or ~/.claude/video-kit/.env.
Anything ffmpeg reads is fine (.m4a, .mp3, .wav, .mov).
"""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def api_key():
    """ELEVENLABS_API_KEY from the environment, else from ~/.claude/video-kit/.env. Never printed."""
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env = Path.home() / ".claude/video-kit/.env"
    if not k and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k or sys.exit("No ElevenLabs key: add ELEVENLABS_API_KEY to ~/.claude/video-kit/.env (run video-kit-setup)")


def scribe(src):
    key = api_key()
    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / "stt.mp3"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1",
                        "-ar", "16000", "-b:a", "96k", str(mp3)], check=True)
        r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text",
                            "-H", f"xi-api-key: {key}", "-F", f"file=@{mp3}", "-F", "model_id=scribe_v1",
                            "-F", "timestamps_granularity=word", "-F", "diarize=false",
                            "-F", "tag_audio_events=true"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        sys.exit(f"scribe returned non-JSON: {r.stdout[:300]}")
    if "words" not in d:
        sys.exit(f"scribe failed: {r.stdout[:300]}")
    return d


def phrases(words, gap=0.45):
    out, cur = [], [words[0]]
    for a, b in zip(words, words[1:]):
        if b["start"] - a["end"] >= gap:
            out.append(cur); cur = [b]
        else:
            cur.append(b)
    out.append(cur)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Transcribe a recording with word timings (ElevenLabs Scribe, paid).",
                                 epilog="Example: python3 transcribe.py voice_note.m4a --out ~/Movies/VideoKit/2026-01-05_my-week")
    ap.add_argument("recording", help="audio or video file (.m4a, .mp3, .wav, .mov ...)")
    ap.add_argument("--out", required=True, help="project folder; words.json is written here")
    a = ap.parse_args()
    out = Path(a.out).expanduser(); out.mkdir(parents=True, exist_ok=True)
    d = scribe(Path(a.recording).expanduser())
    (out / "words.json").write_text(json.dumps(d), encoding="utf-8")
    ws = [w for w in d["words"] if w["type"] == "word"]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                "csv=p=0", str(Path(a.recording).expanduser())], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout)
    print(f"{Path(a.recording).name}: {dur:.1f}s, {len(ws)} words -> {out/'words.json'}\n")
    print("=== PHRASES ===")
    for g in phrases(ws):
        print(f"{g[0]['start']:7.2f}-{g[-1]['end']:7.2f} | " + " ".join(w["text"] for w in g))
    print("\n=== INDEXED WORDS (edit spec uses these numbers) ===")
    line = ""
    for i, w in enumerate(ws):
        line += f"[{i}]{w['text']}@{w['start']:.2f} "
        if len(line) > 140:
            print(line); line = ""
    print(line)
