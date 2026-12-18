#!/usr/bin/env python3
"""Cut a spoken recording down to the kept lines, with the overlap edit, and verify it.

    python3 cut_voice.py <edit.json> [--no-check]

edit.json (paths may be absolute, start with ~, or be relative to the edit.json's folder):
{
  "recording": "voice_note.m4a",
  "words": "words.json",                         # from transcribe.py
  "out": "vo.wav",
  "segments": [                                  # in PLAY order, not recording order
    {"label": "hook", "ranges": [[148, 166]]},
    {"label": "point1", "ranges": [[168, 169], [171, 178], [180, 186], [189, 199]]}
  ]
}
Ranges are inclusive word indices from transcribe.py — and ONLY valid for that exact
words.json. Scribe is not deterministic; transcribing the same file again can merge or split
a word and shift every index after it. Never re-transcribe after writing the spec. Add
"starts": "first few words" to a segment and the script refuses to cut if they don't match.
Several ranges in one segment are
spliced together: that is how false starts, repeated words and ums are removed without
ever creating a word the speaker did not say.

Inside every range, pauses longer than "gap" (default 0.45s) are split and the pieces
crossfaded (default 0.12s). That is the overlap edit: lines run into each other slightly,
there is no dead air, and the ums sitting in pauses disappear too.

After cutting, the result is re-transcribed. Read that output: a clipped splice shows up
as a half word or a garbled word, and any "audio events" (laughs, breaths, music) are
listed. Claude can't listen, so this re-read is the check. It is a second ElevenLabs
transcription (paid, same rate as transcribe.py); --no-check skips it.
Optional spec keys: gap 0.45, xfade 0.12, pre 0.05, post 0.09, lufs -14.
"""
import argparse, json, os, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

CLEAN = ("highpass=f=80,afftdn=nr=10:nf=-42,"
         "equalizer=f=200:t=q:w=1:g=-1.5,equalizer=f=3800:t=h:w=2200:g=2.5,"
         "acompressor=threshold=-22dB:ratio=2.8:attack=6:release=140:makeup=2")


def run(a, check=True):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode:
        sys.exit(r.stderr[-500:])
    return r


def dur(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)


def api_key():
    """ELEVENLABS_API_KEY from the environment, else from ~/.claude/video-kit/.env. Never printed."""
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    env = Path.home() / ".claude/video-kit/.env"
    if not k and env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith("ELEVENLABS_API_KEY="):
                k = line.split("=", 1)[1].strip().strip('"').strip("'")
    return k or sys.exit("No ElevenLabs key: add ELEVENLABS_API_KEY to ~/.claude/video-kit/.env (run video-kit-setup)")


def scribe(path):
    key = api_key()
    with tempfile.TemporaryDirectory() as td:
        mp3 = Path(td) / "c.mp3"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-b:a", "96k", str(mp3)])
        r = run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text",
                 "-H", f"xi-api-key: {key}", "-F", f"file=@{mp3}", "-F", "model_id=scribe_v1",
                 "-F", "timestamps_granularity=word", "-F", "tag_audio_events=true"])
    return json.loads(r.stdout)


def resolve(base, p):
    p = Path(p).expanduser()
    return p if p.is_absolute() else base / p


def main(spec_path, check=True):
    spec_path = Path(spec_path).expanduser().resolve()
    spec, base = json.loads(spec_path.read_text(encoding="utf-8-sig")), spec_path.parent
    src, out = resolve(base, spec["recording"]), resolve(base, spec["out"])
    words = [w for w in json.loads(resolve(base, spec["words"]).read_text(encoding="utf-8-sig"))["words"] if w["type"] == "word"]
    gap, xfade = spec.get("gap", 0.45), spec.get("xfade", 0.12)
    pre, post = spec.get("pre", 0.05), spec.get("post", 0.09)
    lufs = spec.get("lufs", -14)
    work = out.parent / "_cut"; work.mkdir(parents=True, exist_ok=True)

    # 1. clean the whole recording once
    clean = work / "clean.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", CLEAN, "-ar", "48000", "-ac", "1",
         "-c:a", "pcm_s24le", str(clean)])

    # 2. word ranges -> runs, split at pauses
    pieces, kept = [], []
    for seg in spec["segments"]:
        for a, b in seg["ranges"]:
            if not (0 <= a <= b < len(words)):
                sys.exit(f"segment {seg.get('label')}: range {a}-{b} is outside 0-{len(words)-1}")
            start = a
            for i in range(a, b + 1):
                if i == b or words[i + 1]["start"] - words[i]["end"] > gap:
                    pieces.append((max(0, words[start]["start"] - pre), words[i]["end"] + post))
                    start = i + 1
            kept.append(" ".join(w["text"] for w in words[a:b + 1]))
        seg_text = " ".join(kept[-len(seg["ranges"]):])
        # Scribe isn't deterministic: a re-transcription can merge or split words and shift
        # every index after it. "starts" guards against cutting with a stale words.json.
        if seg.get("starts") and not seg_text.lower().startswith(seg["starts"].lower()):
            sys.exit(f"segment {seg.get('label')}: expected it to start {seg['starts']!r}, "
                     f"got {seg_text[:60]!r} - words.json doesn't match this edit spec")
        print(f"  {seg.get('label', '?'):14s} {seg_text}")

    paths = []
    for k, (s, e) in enumerate(pieces):
        p = work / f"p{k:03d}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", str(clean), "-ss", f"{s:.3f}", "-to", f"{e:.3f}",
             "-c:a", "pcm_s24le", str(p)])
        paths.append(p)

    joined = work / "joined.wav"
    if len(paths) == 1:
        joined = paths[0]
    else:
        inputs, filt, prev = [], [], "[0:a]"
        for p in paths:
            inputs += ["-i", str(p)]
        for i in range(1, len(paths)):
            filt.append(f"{prev}[{i}:a]acrossfade=d={xfade}:c1=tri:c2=tri[a{i}]")
            prev = f"[a{i}]"
        run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt),
             "-map", prev, "-c:a", "pcm_s24le", str(joined)])

    # 3. two-pass LINEAR loudnorm (single pass pumps), force 48k after (loudnorm upsamples),
    #    then dual mono. Measured on mono, so the stereo file reads ~3 LU hotter — approved as is.
    e = run(["ffmpeg", "-i", str(joined), "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=9:print_format=json",
             "-f", "null", "-"], check=False).stderr
    j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
    ln = (f"loudnorm=I={lufs}:TP=-1.5:LRA=9:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
          f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:"
          f"linear=true,aresample=48000,pan=stereo|c0=c0|c1=c0")
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-af", ln, "-ar", "48000", "-c:a", "pcm_s16le", str(out)])
    for p in work.iterdir():
        p.unlink()
    work.rmdir()

    if not check:
        print(f"{len(pieces)} pieces -> {out}  {dur(out):.2f}s  (not re-transcribed: --no-check)")
        return

    # 4. verify by re-reading it
    d = scribe(out)
    (out.parent / "vo_words.json").write_text(json.dumps(d), encoding="utf-8")
    ws = [w for w in d["words"] if w["type"] == "word"]
    events = [(w["text"], round(w["start"], 1)) for w in d["words"] if w["type"] == "audio_event"]
    gaps = [(round(a["end"], 2), round(b["start"] - a["end"], 2)) for a, b in zip(ws, ws[1:]) if b["start"] - a["end"] > 0.4]
    print(f"{len(pieces)} pieces -> {out}  {dur(out):.2f}s\n")
    print("=== RE-TRANSCRIBED (check for half words / garbles) ===")
    print(d["text"].strip(), "\n")
    print("audio events:", events or "none")
    print("pauses > 0.4s left:", gaps or "none")
    print("\n=== WORD TIMINGS IN THE NEW VO (shot list uses these) ===")
    line = ""
    for w in ws:
        line += f"{w['text']}@{w['start']:.1f} "
        if len(line) > 140:
            print(line); line = ""
    print(line)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Cut a recording to the kept word ranges with the overlap edit, "
                                 "then re-transcribe the result to check the splices.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("edit", help="edit.json (format below)")
    ap.add_argument("--no-check", action="store_true", help="skip the paid re-transcription check")
    a = ap.parse_args()
    main(a.edit, check=not a.no_check)
