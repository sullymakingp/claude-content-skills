#!/usr/bin/env python3
"""Example animation layer: copy this into a project folder and rewrite draw() for that video.

    python3 anim_example.py --demo [--out demo_anim.mp4]                  # free test, no files needed
    python3 anim_example.py base_9x16.mp4 vo_words.json anim_9x16.mp4 [--clean]

The timings below belong to a made-up 12-second video ("my first 5K in a month") and only
make sense for the demo. For a real video, take every start time from the words file with
caps.at("word") so each graphic lands on its word, and check the hero frame of every
graphic with qc_sheet().

--demo makes a 12-second test picture and a fake words file in a temp folder and renders
the layer over it, so you can see the style (from style.json) moving without any footage.
--clean renders without captions (brands often add their own).
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

sys.path.insert(0, str(Path(__file__).resolve().parent))
from animkit import *  # noqa: E402,F403

DEMO_TEXT = ("I tried to run my first 5K in a month. Week one I could barely do a mile. "
             "By week three I was running three times a week. Did I make it? Follow for part two.")


def draw_layer(caps):
    at = caps.at
    def draw(c, t):
        # 1. kinetic hook title, each line slams in on its word; the payoff word on an accent box
        title(c, t, [("MY FIRST", at("first")), ("5K", at("5K"), ACCENT)], until=at("Week"))
        # 2. one graphic per beat, each starting on its word
        pill(c, t, "week 1", at("Week"), at("mile") + 0.6, icon="🏃")
        flap(c, t, [("MILES 1", at("barely"))], at("barely"), at("By"), label="WEEK ONE")
        checklist(c, t, "THIS WEEK", [("run 1", at("running")), ("run 2", at("three", 2)), ("run 3", at("week", 3))],
                  at("By"), at("Did"))
        stamp(c, t, "RESULT HIDDEN", at("make"), at("Follow"))
        pill(c, t, "FOLLOW FOR PART 2", at("Follow"), 99, bg=WHITE)
    return draw


def demo_files(td):
    base, words = Path(td) / "demo_base.mp4", Path(td) / "demo_words.json"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=220", "-t", "12", "-vf", "eq=brightness=-0.25:saturation=0.4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(base)], check=True)
    toks = DEMO_TEXT.split(); step = 11.0 / len(toks)
    words.write_text(json.dumps({"words": [{"text": w, "start": round(0.3 + i * step, 2),
                                            "end": round(0.3 + i * step + step * 0.85, 2), "type": "word"}
                                           for i, w in enumerate(toks)]}), encoding="utf-8")
    return base, words


def main():
    ap = argparse.ArgumentParser(description="Example animation layer built on animkit.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("base", nargs="?", help="base video (the cut with voice)")
    ap.add_argument("words", nargs="?", help="words.json for the base video's voice (vo_words.json)")
    ap.add_argument("out", nargs="?", help="output video")
    ap.add_argument("--demo", action="store_true", help="render over a generated test video")
    ap.add_argument("--clean", action="store_true", help="no captions")
    a = ap.parse_args()
    if a.demo:
        with tempfile.TemporaryDirectory() as td:
            base, words = demo_files(td)
            caps = Captions(words)
            out = a.out or a.base or "demo_anim_9x16.mp4"
            render(base, out, draw_layer(caps), None if a.clean else caps)
        return
    if not (a.base and a.words and a.out):
        ap.error("give base, words and out, or --demo")
    caps = Captions(a.words)
    render(a.base, a.out, draw_layer(caps), None if a.clean else caps)


if __name__ == "__main__":
    main()
