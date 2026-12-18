#!/usr/bin/env python3
"""Make the voiceover lines for a promo with ElevenLabs text-to-speech.

    voiceover.py --lines JOB/vo_lines.txt --out JOB/vo [--yes]

vo_lines.txt has one spoken line per row (blank rows and rows starting with # are
skipped). Each becomes vo/line1.mp3, vo/line2.mp3, ... in order. Lines that already
have an mp3 are skipped (no credits) unless you pass --force.

Voice and model come from ~/.claude/video-kit/settings.md ("ElevenLabs voice ID" and
"Default voice settings"), or from --voice / --model. The API key is read from
ELEVENLABS_API_KEY in the environment or ~/.claude/video-kit/.env and never printed.

This spends ElevenLabs credits (charged per character). Without --yes it prints the
character count and stops, so you can ask first.
"""
import argparse, json, os, re, sys, subprocess, urllib.error, urllib.request
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

KIT = Path.home() / ".claude" / "video-kit"


def settings():
    p = KIT / "settings.md"
    out = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"\s*-\s*([^:]+):\s*(.*)$", line)
            if m:
                out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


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


def parse_voice_settings(s):
    """'eleven_multilingual_v2, stability 0.45, similarity 0.9, style 0.35' -> (model, dict)."""
    model, vs = "eleven_multilingual_v2", {"stability": 0.45, "similarity_boost": 0.9, "style": 0.35}
    if s:
        parts = [p.strip() for p in s.split(",")]
        if parts and parts[0].startswith("eleven_"):
            model = parts[0]
        for p in parts:
            m = re.match(r"(stability|similarity|style|speed)\s+([\d.]+)", p)
            if m:
                k = "similarity_boost" if m.group(1) == "similarity" else m.group(1)
                vs[k] = float(m.group(2))
    return model, vs


def tts(text, voice, model, vs, key, dest):
    body = {"text": text, "model_id": model, "voice_settings": dict(vs, use_speaker_boost=True)}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(), method="POST",
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            dest.write_bytes(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="ignore")[:300]
        sys.exit(f"ElevenLabs error {e.code} for {dest.name}: {msg}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lines", required=True, help="text file, one spoken line per row")
    ap.add_argument("--out", required=True, help="folder for line1.mp3, line2.mp3, ...")
    ap.add_argument("--voice", help="ElevenLabs voice ID (default: from settings)")
    ap.add_argument("--model", help="model ID (default: from settings, else eleven_multilingual_v2)")
    ap.add_argument("--yes", action="store_true", help="the user has agreed to spend the credits")
    ap.add_argument("--force", action="store_true", help="remake lines that already exist")
    a = ap.parse_args()

    st = settings()
    voice = a.voice or st.get("elevenlabs voice id")
    if not voice:
        sys.exit("No voice ID. Add 'ElevenLabs voice ID' to ~/.claude/video-kit/settings.md or pass --voice.")
    model, vs = parse_voice_settings(st.get("default voice settings", ""))
    model = a.model or model
    lines = [l.strip() for l in Path(a.lines).expanduser().read_text(encoding="utf-8-sig").splitlines()
             if l.strip() and not l.strip().startswith("#")]
    if not lines:
        sys.exit("No lines found.")
    out = Path(a.out).expanduser()
    todo = [(i, t) for i, t in enumerate(lines, 1) if a.force or not (out / f"line{i}.mp3").exists()]
    for i, t in enumerate(lines, 1):
        mark = "make" if (i, t) in todo else "skip (exists)"
        print(f"line{i}: {mark}: {t}")
    chars = sum(len(t) for _, t in todo)
    if not todo:
        print("Nothing to make.")
        return
    print(f"\n{len(todo)} line(s), {chars} characters, model {model}.")
    print("ElevenLabs charges per character (about 1 credit a character on multilingual models, "
          "about half on flash/turbo models; check your plan).")
    if not a.yes:
        print("\nNothing generated. Ask the user, then run again with --yes.")
        sys.exit(3)
    key = api_key()
    out.mkdir(parents=True, exist_ok=True)
    for i, t in todo:
        dest = out / f"line{i}.mp3"
        tts(t, voice, model, vs, key, dest)
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dest)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
        print(f"made {dest.name} ({d}s)")


if __name__ == "__main__":
    main()
