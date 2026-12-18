"""Evidence pack for the video reviewer agent.

usage: python3 review_kit.py <video.mp4> [more.mp4 ...] [--out DIR] [--caption-color "#RRGGBB"]

For each video writes DIR/<name>/:
  report.json   specs, audio, shots, blur, zoom judder, safe-zone text check, still-frame share
                (numbers the reviewer reads)
  sheet_*.jpg   a frame every 0.5 s with the time stamped and TikTok's unsafe zones tinted red
  shot_*.jpg    the first, middle and last frame of every shot at full width (for close looks)

--caption-color  the fill colour of your burned-in caption boxes (default white). Take it from
                 ~/.claude/video-kit/style.json. Used to find captions and check them against the safe zone.
Nothing here judges taste; it measures. The reviewer agent decides.
Needs: pip install opencv-python numpy, and ffmpeg/ffprobe on the PATH.
"""
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

W, H = 1080, 1920
TOP_UNSAFE = 280          # status bar + Following/For You
BOTTOM_UNSAFE = 1440      # username, post caption, sound, product link
RIGHT_UNSAFE_X = 950      # like/comment/share buttons, lower half


def sh(*a):
    return subprocess.run(list(map(str, a)), capture_output=True, text=True)


def probe(p):
    o = json.loads(sh("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p).stdout)
    v = next(s for s in o["streams"] if s["codec_type"] == "video")
    a = next((s for s in o["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    return {"width": v["width"], "height": v["height"], "fps": round(num / den, 2),
            "duration": round(float(o["format"]["duration"]), 2), "size_mb": round(int(o["format"]["size"]) / 1e6, 2),
            "color_transfer": v.get("color_transfer"), "audio_rate": int(a["sample_rate"]) if a else None,
            "audio_channels": a["channels"] if a else 0}


def loudness(p):
    err = sh("ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    out = {}
    for line in err.splitlines()[-14:]:
        line = line.strip()
        if line.startswith("I:"):
            out["integrated_lufs"] = float(line.split()[1])
        elif line.startswith("LRA:"):
            out["lra"] = float(line.split()[1])
        elif line.startswith("Peak:"):
            out["true_peak_db"] = float(line.split()[1])
    sil = sh("ffmpeg", "-hide_banner", "-i", p, "-af", "silencedetect=n=-40dB:d=0.6", "-f", "null", "-").stderr
    out["silences_over_0.6s"] = [l.split("silence_start: ")[1].strip() for l in sil.splitlines() if "silence_start" in l]
    return out


CAPTION_HSV = None       # set from --caption-color in main; (h, s, v) in OpenCV's ranges (h 0-179)


def hex_to_hsv(hex_colour):
    h = hex_colour.lstrip("#")
    b, g, r = int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)
    px = np.uint8([[[b, g, r]]])
    return tuple(int(x) for x in cv2.cvtColor(px, cv2.COLOR_BGR2HSV)[0][0])


def text_mask(bgr):
    """Pixels close to the caption box colour (TikTok Studio headlines aren't burned in, so they don't show)."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = CAPTION_HSV or (0, 0, 255)
    v_lo = max(0, v - 30)
    if s < 25:                                   # white / grey / black boxes: hue means nothing, match on S and V
        mask = cv2.inRange(hsv, (0, 0, v_lo), (179, s + 30, min(255, v + 30)))
    else:
        s_lo, s_hi = max(0, s - 40), min(255, s + 40)
        lo, hi = h - 10, h + 10
        mask = cv2.inRange(hsv, (max(0, lo), s_lo, v_lo), (min(179, hi), s_hi, 255))
        if lo < 0:                               # hue wraps round at red
            mask |= cv2.inRange(hsv, (180 + lo, s_lo, v_lo), (179, s_hi, 255))
        if hi > 179:
            mask |= cv2.inRange(hsv, (0, s_lo, v_lo), (hi - 180, s_hi, 255))
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))


def boxes(mask, min_area=20000):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    return [tuple(int(x) for x in st[i][:4]) for i in range(1, n) if st[i][4] >= min_area and st[i][2] > 250]


def analyse(p, out):
    out.mkdir(parents=True, exist_ok=True)
    info = probe(p)
    cap = cv2.VideoCapture(str(p))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frames, sharp, psharp, diffs, shifts, cap_hits = [], [], [], [], [], []
    prev = None
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if f.shape[1] != W:
            f = cv2.resize(f, (W, H))
        t = i / fps
        g = cv2.cvtColor(cv2.resize(f, (360, 640)), cv2.COLOR_BGR2GRAY)
        band = g[96:544]                                     # skip top/bottom where captions sit
        sharp.append(float(cv2.Laplacian(band, cv2.CV_64F).var()))
        # product band (y 300-1000 at full res): where the held product sits; whole-frame sharpness hides a smeared label
        psharp.append(float(cv2.Laplacian(g[100:333], cv2.CV_64F).var()))
        if prev is not None:
            diffs.append(float(np.mean(cv2.absdiff(g, prev))))
            (dx, dy), _ = cv2.phaseCorrelate(np.float32(prev), np.float32(g))
            shifts.append((round(dx, 2), round(dy, 2)))
        else:
            diffs.append(99.0); shifts.append((0.0, 0.0))
        prev = g
        if i % int(round(fps / 2)) == 0:
            frames.append((t, f.copy()))
        if i % 3 == 0:
            for (x, y, w, h) in boxes(text_mask(f)):
                cap_hits.append({"t": round(t, 2), "x": x, "y": y, "w": w, "h": h})
        i += 1
    n = i
    # shots: big frame difference = cut
    cuts = [0] + [k for k in range(1, n) if diffs[k] > 28 and diffs[k] > 3 * np.median(diffs[max(1, k - 6):k + 6])]
    cuts = [c for j, c in enumerate(cuts) if j == 0 or c - cuts[j - 1] > 8]
    shots = []
    for j, a in enumerate(cuts):
        b = cuts[j + 1] if j + 1 < len(cuts) else n
        s = np.array(sharp[a:b]); d = np.array(diffs[a + 1:b]) if b - a > 1 else np.array([0.0])
        p90 = float(np.percentile(s, 90))
        # skip the first 4 frames of a shot: captions fade in there and read as blur
        blurred = [round(k / fps, 2) for k in range(min(a + 4, b), b) if sharp[k] < 0.5 * p90]
        pp = np.array(psharp[a:b]); pmed = float(np.median(pp))
        pblur = [round(k / fps, 2) for k in range(min(a + 2, b), b) if psharp[k] < 0.4 * pmed]
        sx = [shifts[k][0] for k in range(a + 1, b)]; sy = [shifts[k][1] for k in range(a + 1, b)]
        # judder: frame-to-frame motion that reverses direction or stalls between moving frames
        rev = sum(1 for k in range(1, len(sx)) if abs(sx[k]) > 0.6 and abs(sx[k - 1]) > 0.6 and np.sign(sx[k]) != np.sign(sx[k - 1])) \
            + sum(1 for k in range(1, len(sy)) if abs(sy[k]) > 0.6 and abs(sy[k - 1]) > 0.6 and np.sign(sy[k]) != np.sign(sy[k - 1]))
        stalls = sum(1 for k in range(1, len(d) - 1) if d[k] < 0.15 and d[k - 1] > 0.8 and d[k + 1] > 0.8)
        shots.append({"start": round(a / fps, 2), "end": round(b / fps, 2), "length": round((b - a) / fps, 2),
                      "sharpness_median": round(float(np.median(s)), 1), "sharpness_p90": round(p90, 1),
                      "blurred_frames_at": blurred[:12], "blurred_count": len(blurred),
                      "product_sharpness_median": round(pmed, 1), "product_blurred_frames_at": pblur[:15],
                      "product_blurred_count": len(pblur),
                      "motion_mean": round(float(np.mean(d)), 2), "near_static": bool(np.mean(d) < 0.6),
                      "judder_reversals": rev, "stall_frames": stalls})
        for k, pos in (("a", a), ("m", (a + b) // 2), ("z", b - 1)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, pos); ok, f = cap.read()
            if ok:
                cv2.imwrite(str(out / f"shot_{j:02d}{k}_{pos / fps:05.2f}s.jpg"), cv2.resize(f, (540, 960)),
                            [cv2.IMWRITE_JPEG_QUALITY, 82])
    # caption runs: consecutive samples of the same box, with its widest/lowest extent
    runs = []
    for c in cap_hits:
        r = runs[-1] if runs else None
        if r and c["t"] - r["end"] < 0.25 and abs(c["y"] - r["y_top"]) < 140:
            r["end"] = c["t"]; r["x_left"] = min(r["x_left"], c["x"]); r["x_right"] = max(r["x_right"], c["x"] + c["w"])
            r["y_top"] = min(r["y_top"], c["y"]); r["y_bottom"] = max(r["y_bottom"], c["y"] + c["h"])
        else:
            runs.append({"start": c["t"], "end": c["t"], "x_left": c["x"], "x_right": c["x"] + c["w"],
                         "y_top": c["y"], "y_bottom": c["y"] + c["h"]})
    for r in runs:
        pr = []
        if r["y_top"] < TOP_UNSAFE: pr.append("in top bar")
        if r["y_bottom"] > BOTTOM_UNSAFE: pr.append(f"bottom {r['y_bottom']} > {BOTTOM_UNSAFE}")
        if r["y_bottom"] > H / 2 and r["x_right"] > RIGHT_UNSAFE_X: pr.append(f"right {r['x_right']} > {RIGHT_UNSAFE_X}")
        r["problems"] = pr
    # safe-zone check on caption boxes
    zone = []
    for c in cap_hits:
        probs = []
        if c["y"] < TOP_UNSAFE: probs.append("top bar")
        if c["y"] + c["h"] > BOTTOM_UNSAFE: probs.append(f"bottom edge {c['y'] + c['h']}px > {BOTTOM_UNSAFE}")
        if c["y"] + c["h"] > H / 2 and c["x"] + c["w"] > RIGHT_UNSAFE_X: probs.append(f"right edge {c['x'] + c['w']}px > {RIGHT_UNSAFE_X} (buttons)")
        if probs:
            zone.append({**c, "problems": probs})
    # contact sheets with unsafe zones tinted
    tiles = []
    for t, f in frames:
        o = f.copy(); ov = o.copy()
        cv2.rectangle(ov, (0, 0), (W, TOP_UNSAFE), (0, 0, 255), -1)
        cv2.rectangle(ov, (0, BOTTOM_UNSAFE), (W, H), (0, 0, 255), -1)
        cv2.rectangle(ov, (RIGHT_UNSAFE_X, H // 2), (W, BOTTOM_UNSAFE), (0, 0, 255), -1)
        o = cv2.addWeighted(ov, 0.22, o, 0.78, 0)
        o = cv2.resize(o, (270, 480))
        cv2.rectangle(o, (0, 0), (96, 34), (0, 0, 0), -1)
        cv2.putText(o, f"{t:.1f}s", (4, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        tiles.append(o)
    per = 16
    for s0 in range(0, len(tiles), per):
        chunk = tiles[s0:s0 + per]
        while len(chunk) % 8: chunk.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(chunk[r:r + 8]) for r in range(0, len(chunk), 8)]
        cv2.imwrite(str(out / f"sheet_{s0 // per}.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 80])
    # still-frame share (TikTok Shop policy: 80%+ real moving footage, moving hook, no still run over 2.5 s).
    # A first pass only: a photo with a slow push-in can still measure as "moving", so CHECK means look at frames
    # 0.3 s apart, and PASS doesn't replace a look at the sheets.
    total = n / fps if n else 0.0
    static_shots = [s for s in shots if s["near_static"]]
    static_secs = sum(s["length"] for s in static_shots)
    moving_share = round(1 - static_secs / total, 3) if total else 0.0
    longest_static = max((s["length"] for s in static_shots), default=0.0)
    hook_static = bool(shots and shots[0]["near_static"])
    still = {"moving_share": moving_share, "hook_near_static": hook_static,
             "longest_near_static_shot": longest_static,
             "verdict": "PASS" if moving_share >= 0.8 and not hook_static and longest_static <= 2.5 else "CHECK"}
    cap.set(cv2.CAP_PROP_POS_FRAMES, n - 1); ok, last = cap.read()
    rep = {"file": str(p), **info, "audio": loudness(p), "still_frame": still,
           "last_frame_luma": round(float(np.mean(last)), 1) if ok else None,
           "first_frame_sharpness": round(sharp[0], 1), "video_sharpness_median": round(float(np.median(sharp)), 1),
           "shots": shots, "caption_boxes_outside_safe_zone": zone[:40],
           "caption_box_count_sampled": len(cap_hits), "caption_runs": runs,
           "safe_zone_px": {"top_unsafe_below": TOP_UNSAFE, "bottom_unsafe_from": BOTTOM_UNSAFE,
                            "right_unsafe_from_x_lower_half": RIGHT_UNSAFE_X}}
    (out / "report.json").write_text(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else Path("review")
    if "--caption-color" in args:
        CAPTION_HSV = hex_to_hsv(args[args.index("--caption-color") + 1])
    vids = [a for a in args if a.lower().endswith(".mp4")]
    if not vids:
        sys.exit(__doc__)
    for v in vids:
        r = analyse(Path(v), out / Path(v).stem)
        print(Path(v).stem, f"{r['duration']}s", len(r["shots"]), "shots,",
              sum(s["blurred_count"] for s in r["shots"]), "blurred frames,",
              sum(1 for c in r["caption_runs"] if c["problems"]), "captions outside the safe zone,",
              f"still-frame {r['still_frame']['verdict']} ({r['still_frame']['moving_share']:.0%} moving) ->",
              out / Path(v).stem)
