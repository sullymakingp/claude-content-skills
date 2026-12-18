#!/usr/bin/env python3
"""Find the spoken labels in long takes and cut each attempt into its own clip.

The creator says a label before every attempt: "Hook one", "Hook two", "Middle one",
"Call to action one". This script reads the word timings (from transcribe.py), finds
those labels (also "hook 1", "hook number one", "hook #1", "CTA two", "body one"),
and cuts each attempt from just after its label to just before the next one, with
dead air trimmed off the ends and long pauses inside shortened.

    cut_takes.py --job JOB_DIR TAKE [TAKE ...]            find labels and cut
    cut_takes.py --job JOB_DIR TAKE [TAKE ...] --dry-run  only list what it found

Words are read from JOB_DIR/transcripts/<take name>.words.json (made by
transcribe.py), or pass --words FILE once per take, in the same order.

Writes JOB_DIR/segments/hook_1.mp4, middle_1.mp4, cta_1.mp4 ... (1080x1920, 30 fps,
48 kHz) and JOB_DIR/segments/segments.json describing each one.

If a label is said more than once (a retake), the last attempt is kept, unless
you pass --keep first. No paid calls are made by this script.
"""
import argparse, difflib, json, re, shutil, subprocess, sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

W, H, FPS = 1080, 1920, 30
NUM_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
    "ninth": 9, "tenth": 10,
}
# Sound-alikes the transcriber sometimes writes. Only trusted when a pause follows.
HOMOPHONES = {"won": 1, "to": 2, "too": 2, "for": 4, "fore": 4, "ate": 8}
FILLER_BEFORE_NUMBER = {"number", "no", "num", "#", "nr"}
CATEGORY_WORDS = {
    "hook": {"hook", "hooks", "hook's", "hooked"},
    "middle": {"middle", "middles", "mid", "body", "main", "content"},
    "cta": {"cta", "ctas"},
}
CTA_PHRASES = [("call", "to", "action"), ("calls", "to", "action"), ("call", "for", "action"),
               ("c", "t", "a"), ("call", "action")]
STRONG_WORDS = {"hook", "hooks", "hook's", "middle", "middles", "cta", "ctas"}
TAIL_JUNK = {"um", "uh", "erm", "er", "okay", "ok", "cut", "right", "and", "so"}
ORDER = {"hook": 0, "middle": 1, "cta": 2}


# ---------------------------------------------------------------- words
def tokens_from(words_json):
    d = json.loads(Path(words_json).read_text(encoding="utf-8-sig"))
    ws = d["words"] if isinstance(d, dict) else d
    toks = []
    for w in ws:
        if w.get("type", "word") != "word" or "start" not in w:
            continue
        raw = w["text"].strip().lower().replace("’", "'")
        raw = raw.replace("-", " ").replace(".", " ").replace(",", " ").replace("!", " ").replace("?", " ")
        raw = re.sub(r"(#)(\d+)", r"\1 \2", raw)
        raw = re.sub(r"([a-z])(\d+)", r"\1 \2", raw)  # hook1 -> hook 1
        parts = [p.strip(":;\"()") for p in raw.split() if p.strip(":;\"()")]
        for p in parts:
            p = re.sub(r"^(\d+)(st|nd|rd|th)$", r"\1", p)
            toks.append({"t": p, "start": float(w["start"]), "end": float(w["end"]), "orig": w["text"].strip()})
    return toks


def heard(toks):
    """The original words behind a run of tokens (a split word like 'hook1' appears once)."""
    out, seen = [], set()
    for x in toks:
        if x["start"] not in seen:
            seen.add(x["start"]); out.append(x["orig"])
    return " ".join(out)


def number_at(toks, i, strict_gap):
    """Return (number, index of last token used) or None."""
    if i >= len(toks):
        return None
    t = toks[i]["t"]
    if t.isdigit():
        return int(t), i
    if t in NUM_WORDS:
        return NUM_WORDS[t], i
    if t in HOMOPHONES:
        gap_after = toks[i + 1]["start"] - toks[i]["end"] if i + 1 < len(toks) else 9
        if gap_after >= strict_gap:
            return HOMOPHONES[t], i
    return None


def category_at(toks, i, fuzzy):
    t = toks[i]["t"]
    for phrase in CTA_PHRASES:
        n = len(phrase)
        if tuple(x["t"] for x in toks[i:i + n]) == phrase:
            return "cta", i + n - 1
    for cat, words in CATEGORY_WORDS.items():
        if t in words:
            return cat, i
    if fuzzy:
        if difflib.SequenceMatcher(None, t, "hook").ratio() >= 0.75 and len(t) <= 5:
            return "hook", i
        if difflib.SequenceMatcher(None, t, "middle").ratio() >= 0.8:
            return "middle", i
    return None


def find_labels(toks, min_pause=0.3, fuzzy=True, loose=False):
    labels, i = [], 0
    while i < len(toks):
        gap_before = toks[i]["start"] - toks[i - 1]["end"] if i > 0 else 9
        c = category_at(toks, i, fuzzy)
        if c and (loose or gap_before >= min_pause):
            cat, j = c
            k = j + 1
            if k < len(toks) and toks[k]["t"] in FILLER_BEFORE_NUMBER:
                k += 1
            n = number_at(toks, k, 0.25)
            if n:
                num, last = n
                strong = cat == "cta" or toks[i]["t"] in STRONG_WORDS
                gap_mid = toks[k]["start"] - toks[j]["end"]
                gap_after = toks[last + 1]["start"] - toks[last]["end"] if last + 1 < len(toks) else 9
                # Weak matches ("body one", "book one") need a pause after the number too,
                # and nobody leaves a long pause inside a label.
                if gap_mid > 0.6 or (not strong and gap_after < 0.25):
                    i += 1
                    continue
                exact = strong
                # "take two" straight after a label belongs to the label, not the attempt.
                if last + 2 < len(toks) and toks[last + 1]["t"] == "take" and number_at(toks, last + 2, 0.0):
                    last += 2
                labels.append({"cat": cat, "num": num, "start": toks[i]["start"], "end": toks[last]["end"],
                               "heard": heard(toks[i:last + 1]), "fuzzy": not exact,
                               "first_tok": i, "last_tok": last})
                i = last + 1
                continue
        i += 1
    return labels


# ---------------------------------------------------------------- segments
def plan_segments(toks, labels, take_end, pre=0.12, post=0.3, max_gap=0.9, keep_gap=0.35, drop_tail=True):
    segs = []
    for n, L in enumerate(labels):
        nxt = labels[n + 1] if n + 1 < len(labels) else None
        lo, hi = L["last_tok"] + 1, (nxt["first_tok"] if nxt else len(toks))
        words = toks[lo:hi]
        # Drop stray "okay", "um", "cut" said after a pause at the end of an attempt.
        while drop_tail and len(words) > 1 and words[-1]["t"] in TAIL_JUNK and words[-1]["start"] - words[-2]["end"] >= 0.6:
            words = words[:-1]
        if not words:
            segs.append(dict(L, words=[], intervals=[], text="", empty=True))
            continue
        floor = L["end"] + 0.04
        ceil = (nxt["start"] - 0.08) if nxt else take_end
        intervals, cur = [], [max(floor, words[0]["start"] - pre), None]
        for a, b in zip(words, words[1:]):
            if max_gap and b["start"] - a["end"] > max_gap:
                cur[1] = a["end"] + keep_gap / 2 + 0.05
                intervals.append(cur)
                cur = [b["start"] - keep_gap / 2, None]
        cur[1] = min(ceil, words[-1]["end"] + post)
        intervals.append(cur)
        text = heard(words)
        segs.append(dict(L, intervals=[(round(a, 3), round(b, 3)) for a, b in intervals], text=text, empty=False,
                         length=round(sum(b - a for a, b in intervals), 2)))
    return segs


def has_audio(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return bool(r.stdout.strip())


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return float(r.stdout.strip())


def cut(src, intervals, out, audio):
    t0 = max(0.0, intervals[0][0] - 1.0)
    t1 = intervals[-1][1]
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0 + 0.5:.3f}", "-i", str(src)]
    if not audio:
        cmd += ["-f", "lavfi", "-t", f"{t1 - t0 + 0.5:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    aidx = "0:a" if audio else "1:a"
    fc, cat = "", ""
    for k, (a, b) in enumerate(intervals):
        a, b = a - t0, b - t0
        d = b - a
        fo = max(0.0, d - 0.04)
        fc += (f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{k}];"
               f"[{aidx}]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS,"
               f"afade=t=in:d=0.02,afade=t=out:st={fo:.3f}:d=0.04[a{k}];")
        cat += f"[v{k}][a{k}]"
    fc += (f"{cat}concat=n={len(intervals)}:v=1:a=1[vc][ac];"
           f"[vc]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={FPS},format=yuv420p[v];"
           f"[ac]aresample=48000,aformat=channel_layouts=stereo[a]")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium",
                          "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("takes", nargs="+", help="the long takes, in any order")
    ap.add_argument("--job", required=True, help="the job folder (transcripts/ is read, segments/ is written)")
    ap.add_argument("--words", action="append", help="words.json for each take, in the same order (optional)")
    ap.add_argument("--dry-run", action="store_true", help="list the labels and planned cuts, cut nothing")
    ap.add_argument("--keep", choices=["last", "first"], default="last", help="which attempt to keep when a label is repeated")
    ap.add_argument("--min-pause", type=float, default=0.3, help="pause (s) needed before a label (default 0.3)")
    ap.add_argument("--loose", action="store_true", help="accept labels even without a pause before them")
    ap.add_argument("--no-fuzzy", action="store_true", help="only accept exact words (hook, middle, call to action)")
    ap.add_argument("--max-gap", type=float, default=0.9, help="shorten pauses longer than this inside an attempt (0 = keep all)")
    ap.add_argument("--keep-gap", type=float, default=0.35, help="length a long pause is shortened to (default 0.35)")
    ap.add_argument("--pre", type=float, default=0.12, help="seconds kept before the first word (default 0.12)")
    ap.add_argument("--post", type=float, default=0.3, help="seconds kept after the last word (default 0.3)")
    a = ap.parse_args()

    if not a.dry_run and not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found. Install it with: " + ("winget install Gyan.FFmpeg" if sys.platform == "win32" else "brew install ffmpeg"))
    job = Path(a.job).expanduser().resolve()
    if a.words and len(a.words) != len(a.takes):
        sys.exit("Give one --words file per take, in the same order.")

    found = []
    for n, t in enumerate(a.takes):
        take = Path(t).expanduser().resolve()
        if not take.exists():
            sys.exit(f"Not found: {take}")
        wj = Path(a.words[n]).expanduser() if a.words else job / "transcripts" / f"{take.stem}.words.json"
        if not wj.exists():
            sys.exit(f"No transcript for {take.name} at {wj}. Run transcribe.py first.")
        toks = tokens_from(wj)
        labels = find_labels(toks, a.min_pause, not a.no_fuzzy, a.loose)
        end = duration(take) if shutil.which("ffprobe") else (toks[-1]["end"] + 1 if toks else 0)
        segs = plan_segments(toks, labels, end, a.pre, a.post, a.max_gap, a.keep_gap)
        print(f"\n{take.name}: {len(labels)} label(s)")
        for s in segs:
            flag = "  (sound-alike, check it)" if s["fuzzy"] else ""
            if s["empty"]:
                print(f"  {s['cat']:6} {s['num']:>2} at {s['start']:7.2f}s heard '{s['heard']}' -> nothing said after it{flag}")
            else:
                print(f"  {s['cat']:6} {s['num']:>2} at {s['start']:7.2f}s heard '{s['heard']}' -> {s['length']:.1f}s in "
                      f"{len(s['intervals'])} piece(s): {s['text'][:70]}{'...' if len(s['text']) > 70 else ''}{flag}")
        for s in segs:
            s["source"] = str(take)
            found.append(s)

    # Retakes: keep the last (or first) attempt of each label.
    chosen, repeats = {}, {}
    for s in found:
        if s["empty"]:
            continue
        key = (s["cat"], s["num"])
        repeats[key] = repeats.get(key, 0) + 1
        if key not in chosen or a.keep == "last":
            chosen[key] = s
    for key, c in repeats.items():
        if c > 1:
            print(f"note: {key[0]} {key[1]} was said {c} times; kept the {a.keep} attempt.")
    if not chosen:
        sys.exit("\nNo labels found. Check the transcript, or try --loose. See references/FILMING_GUIDE.md.")
    for cat in ("hook", "middle", "cta"):
        nums = sorted(n for c, n in chosen if c == cat)
        if not nums:
            print(f"warning: no {cat} attempts found.")
        elif nums != list(range(1, max(nums) + 1)):
            missing = sorted(set(range(1, max(nums) + 1)) - set(nums))
            print(f"warning: {cat} numbers found {nums}; missing {missing}. A label may have been misheard.")

    if a.dry_run:
        print("\nDry run: nothing cut.")
        return
    outdir = job / "segments"
    manifest = []
    for (cat, num), s in sorted(chosen.items(), key=lambda kv: (ORDER[kv[0][0]], kv[0][1])):
        out = outdir / f"{cat}_{num}.mp4"
        cut(Path(s["source"]), s["intervals"], out, has_audio(s["source"]))
        manifest.append({"name": f"{cat}_{num}", "cat": cat, "num": num, "file": str(out), "source": s["source"],
                         "label_heard": s["heard"], "label_at": s["start"], "intervals": s["intervals"],
                         "length": round(duration(out), 2), "text": s["text"]})
        print(f"cut {out.name}  {manifest[-1]['length']:.1f}s")
    (outdir / "segments.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n{len(manifest)} clip(s) in {outdir}")


if __name__ == "__main__":
    main()
