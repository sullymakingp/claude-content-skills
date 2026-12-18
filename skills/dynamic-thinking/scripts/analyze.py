#!/usr/bin/env python3
"""Watch and listen to a video or voice note so Claude can think about how to edit it. Free and local.

    python3 analyze.py <video_or_audio> [--out <folder>] [--model small|turbo] [--no-transcribe]

Writes to <folder> (default: a folder named after the file, next to it):
  analysis.json   duration, words with timestamps, sentences, pauses, loudness per second,
                  scene cuts, and a short summary of each
  transcript.txt  the words, one sentence per line, with start times
  sheet.png       a contact sheet: one frame every few seconds with its time (video only)

Transcription runs on this computer with Whisper, so it costs nothing: mlx_whisper on Apple
Silicon Macs, faster-whisper everywhere else (Windows, Intel Macs, Linux; runs on the CPU).
If neither is installed, use --no-transcribe and give Claude a transcript from somewhere else
(for example the kit's ElevenLabs transcribe script).
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def duration(p):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)])
    return float(r.stdout.strip() or 0)


def has_stream(p, kind):
    r = run(["ffprobe", "-v", "error", "-select_streams", kind, "-show_entries", "stream=index", "-of", "csv=p=0", str(p)])
    return bool(r.stdout.strip())


def transcribe(wav, model, tmp):
    """Return a list of {text, start, end} words."""
    if shutil.which("mlx_whisper"):
        name = {"small": "mlx-community/whisper-small-mlx", "turbo": "mlx-community/whisper-large-v3-turbo"}[model]
        r = run(["mlx_whisper", str(wav), "--model", name, "--word-timestamps", "True",
                 "-f", "json", "-o", str(tmp), "--condition-on-previous-text", "False"])
        js = Path(tmp) / (Path(wav).stem + ".json")
        if not js.exists():
            sys.exit("mlx_whisper failed:\n" + r.stderr[-800:])
        data = json.loads(js.read_text(encoding="utf-8-sig"))
        words = []
        for seg in data.get("segments", []):
            for w in seg.get("words", []):
                words.append({"text": w["word"].strip(), "start": round(w["start"], 2), "end": round(w["end"], 2)})
        return words
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        WhisperModel = None
    if WhisperModel is not None:
        return transcribe_faster_whisper(WhisperModel, wav, model)
    hint = install_hint()
    if shutil.which("whisper-cli"):
        sys.exit(f"Only whisper-cli was found. Install a Whisper with word timings: {hint}")
    sys.exit(f"No local Whisper found. Install it with: {hint}  (or run with --no-transcribe)")


def install_hint():
    if sys.platform == "darwin" and platform.machine() == "arm64":
        return "python3 -m pip install --user mlx-whisper"
    if os.name == "nt":
        return "python -m pip install faster-whisper"
    return "python3 -m pip install --user faster-whisper"


def transcribe_faster_whisper(WhisperModel, wav, model):
    """faster-whisper (CTranslate2) on the CPU, int8. Same word format as the mlx_whisper path.
    Untested on Windows: written against faster-whisper's documented API. The first run
    downloads the model (small ~0.5 GB, turbo ~1.6 GB) into the Hugging Face cache."""
    name = {"small": "small", "turbo": "large-v3-turbo"}[model]
    try:
        m = WhisperModel(name, device="cpu", compute_type="int8")
        segments, _info = m.transcribe(str(wav), word_timestamps=True, condition_on_previous_text=False)
        words = []
        for seg in segments:  # a generator: transcription happens while iterating
            for w in (seg.words or []):
                words.append({"text": w.word.strip(), "start": round(w.start, 2), "end": round(w.end, 2)})
    except Exception as e:
        sys.exit(f"faster-whisper failed: {e}")
    return words


def drop_hallucinations(words, total):
    """Whisper invents 'Thank you.' over music and silence. Drop repeats of filler phrases."""
    out, seen = [], {}
    for w in words:
        key = re.sub(r"\W", "", w["text"].lower())
        seen[key] = seen.get(key, 0) + 1
        out.append(w)
    bad = {k for k, n in seen.items() if k in ("thank", "you", "thanks") and n > 4}
    return [w for w in out if re.sub(r"\W", "", w["text"].lower()) not in bad]


def sentences(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w["text"]):
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return [{"start": s[0]["start"], "end": s[-1]["end"], "text": " ".join(x["text"] for x in s)} for s in out]


def pauses(words, min_gap=0.6):
    return [{"at": round(a["end"], 2), "length": round(b["start"] - a["end"], 2), "after": a["text"]}
            for a, b in zip(words, words[1:]) if b["start"] - a["end"] >= min_gap]


def loudness(p):
    """Short-term loudness (LUFS) once per second: shows energy, shouting, quiet bits and music swells."""
    r = run(["ffmpeg", "-nostats", "-i", str(p), "-af", "ebur128=peak=none", "-f", "null", "-"])
    per = {}
    for m in re.finditer(r"t:\s*([\d.]+).*?S:\s*(-?[\d.]+|-inf)", r.stderr):
        t, s = float(m.group(1)), m.group(2)
        per.setdefault(int(t), -70.0 if s == "-inf" else float(s))
    return [round(max(per[k], -70.0), 1) for k in sorted(per)]  # -70 = silence (the first ~3 s read as silence while the meter fills)


def scene_cuts(p, threshold=10.0):
    r = run(["ffmpeg", "-nostats", "-i", str(p), "-vf", f"scdet=threshold={threshold}", "-an", "-f", "null", "-"])
    return [round(float(m.group(1)), 2) for m in re.finditer(r"lavfi\.scd\.time:\s*([\d.]+)", r.stderr)]


def contact_sheet(p, out, total):
    step = max(1.0, round(total / 24, 1))
    n = int(total // step) + 1
    cols = 8 if n > 16 else 6
    rows = (n + cols - 1) // cols
    vf = (f"fps=1/{step},scale=200:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=18:fontcolor=white:box=1:boxcolor=black@0.6"
          f",tile={cols}x{rows}")
    r = run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-vf", vf, "-frames:v", "1", str(out)])
    if r.returncode:  # ffmpeg built without drawtext: plain sheet, times listed in analysis.json
        run(["ffmpeg", "-v", "error", "-y", "-i", str(p), "-vf", f"fps=1/{step},scale=200:-2,tile={cols}x{rows}",
             "-frames:v", "1", str(out)])
    return step


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", help="video or audio file")
    ap.add_argument("--out", help="output folder (default: <file name>_analysis next to the file)")
    ap.add_argument("--model", choices=["small", "turbo"], default="turbo", help="Whisper model (turbo = more accurate, small = faster)")
    ap.add_argument("--no-transcribe", action="store_true", help="skip transcription")
    a = ap.parse_args()

    src = Path(a.media).expanduser().resolve()
    if not src.exists():
        sys.exit(f"Not found: {src}")
    out = Path(a.out).expanduser() if a.out else src.with_name(src.stem + "_analysis")
    out.mkdir(parents=True, exist_ok=True)
    total = duration(src)
    video, audio = has_stream(src, "v"), has_stream(src, "a")
    res = {"file": src.name, "duration": round(total, 2), "has_video": video, "has_audio": audio}

    with tempfile.TemporaryDirectory() as tmp:
        if audio and not a.no_transcribe:
            wav = Path(tmp) / "audio.wav"
            run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", str(wav)])
            words = drop_hallucinations(transcribe(wav, a.model, tmp), total)
            res["words"] = words
            res["sentences"] = sentences(words)
            res["pauses"] = pauses(words)
            spoken = sum(w["end"] - w["start"] for w in words)
            res["speech"] = {"word_count": len(words),
                             "words_per_minute": round(len(words) / (total / 60), 0) if total else 0,
                             "speech_share": round(spoken / total, 2) if total else 0,
                             "note": "speech_share under ~0.3 usually means music or no voiceover; read on-screen text from sheet.png"}
            (out / "transcript.txt").write_text("\n".join(f"{s['start']:6.2f}  {s['text']}" for s in res["sentences"]) + "\n", encoding="utf-8")
        if audio:
            res["loudness_per_second"] = loudness(src)
        if video:
            res["scene_cuts"] = scene_cuts(src)
            res["cuts_per_10s"] = round(len(res["scene_cuts"]) / total * 10, 1) if total else 0
            res["sheet_step_seconds"] = contact_sheet(src, out / "sheet.png", total)

    (out / "analysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"{src.name}: {total:.1f}s  video={video} audio={audio}")
    if "speech" in res:
        print(f"  {res['speech']['word_count']} words, {res['speech']['words_per_minute']:.0f} wpm, speech {res['speech']['speech_share']:.0%} of runtime")
    if video:
        print(f"  {len(res['scene_cuts'])} scene cuts ({res['cuts_per_10s']} per 10 s); contact sheet every {res['sheet_step_seconds']} s")
    print(f"  -> {out}/analysis.json" + ("  transcript.txt" if "words" in res else "") + ("  sheet.png" if video else ""))


if __name__ == "__main__":
    main()
