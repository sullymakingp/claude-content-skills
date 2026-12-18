"""Drop black frames from the end of finished videos (some renders end on one, which flashes when TikTok loops
the video). Stream copy, no re-encode, so the file size doesn't grow past an upload cap.

usage: python3 trim_black_end.py video.mp4 [...]      (replaces each file in place when it trims)"""
import subprocess
import sys
from pathlib import Path


def probe(args):
    return subprocess.run(["ffprobe", "-v", "error", *args], capture_output=True, text=True).stdout


for v in sys.argv[1:]:
    n = int(probe(["-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames",
                   "-of", "csv=p=0", v]).strip().strip(","))
    fps_s = probe(["-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", v]).strip()
    num, den = map(int, fps_s.strip(",").split("/"))
    fps = num / den
    start = max(0.0, (n - 8) / fps)
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", v, "-vf",
                          "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                         capture_output=True, text=True).stdout
    yavg = [float(l.split("=")[1]) for l in out.splitlines() if "YAVG" in l]
    black = 0
    for y in reversed(yavg):
        if y < 20:
            black += 1
        else:
            break
    if not black:
        print(f"OK   {Path(v).name}  last frame YAVG {yavg[-1]:.0f}")
        continue
    tmp = Path(v).with_suffix(".trim.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", v, "-map", "0", "-c", "copy", "-frames:v", str(n - black),
                    "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(v)
    print(f"TRIM {Path(v).name}  dropped {black} black frame(s)")
