#!/usr/bin/env python3
"""Tone-map HDR / wide-colour footage (iPhone HLG, Dolby Vision, Display P3) to plain SDR BT.709.

    python3 hdr_to_sdr.py in.MOV in_sdr.mov [--start 12.5 --duration 4]

Used by build_video.py and seq_cut.py, and on its own to convert a talking-head clip once.

How it converts:
- On a Mac it uses Apple's built-in `avconvert` (best result, also bakes in rotation).
- Everywhere else (Windows, Linux) it uses ffmpeg: zscale + tonemap (hable). Most ffmpeg builds
  have zscale, including the Windows build from `winget install Gyan.FFmpeg`.
- If this ffmpeg has no zscale, it falls back to a plain colour-matrix conversion and warns:
  colours are close but HDR highlights may look flat.

Set VIDEO_KIT_TONEMAP to force a method: `avconvert`, `zscale` or `matrix` (default `auto`).
"""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

if sys.platform == "win32":  # Windows pipes use a legacy code page: keep emoji and accents printable
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

HDR_TRC = {"arib-std-b67", "smpte2084"}
WIDE_PRIM = {"bt2020", "smpte432", "smpte431"}
# ffprobe names -> zscale names
Z_TRC = {"arib-std-b67": "arib-std-b67", "smpte2084": "smpte2084", "bt709": "709", "iec61966-2-1": "iec61966-2-1",
         "smpte170m": "601", "bt2020-10": "2020_10", "bt2020-12": "2020_12", "linear": "linear"}
Z_PRIM = {"bt2020": "2020", "smpte432": "smpte432", "smpte431": "smpte431", "bt709": "709",
          "smpte170m": "170m", "bt470bg": "bt470bg"}
Z_MAT = {"bt2020nc": "2020_ncl", "bt2020c": "2020_cl", "bt709": "709", "smpte170m": "170m", "bt470bg": "bt470bg"}
# ffprobe names -> colorspace-filter names (fallback path)
C_PRIM = {"bt2020": "bt2020", "smpte432": "smpte432", "smpte431": "smpte431", "bt709": "bt709",
          "smpte170m": "smpte170m", "bt470bg": "bt470bg"}
C_SPACE = {"bt2020nc": "bt2020ncl", "bt2020c": "bt2020ncl", "bt709": "bt709", "smpte170m": "smpte170m", "bt470bg": "bt470bg"}


def probe_colour(src):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_transfer,color_primaries,color_space", "-of", "json", str(src)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(r.stdout)["streams"][0]
    except (ValueError, KeyError, IndexError):
        return {}


def needs_sdr(src, info=None):
    s = info if info is not None else probe_colour(src)
    return s.get("color_transfer") in HDR_TRC or s.get("color_primaries") in WIDE_PRIM


_ZSCALE = None


def has_zscale():
    global _ZSCALE
    if _ZSCALE is None:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        names = {ln.split()[1] for ln in r.stdout.splitlines() if len(ln.split()) > 2}
        _ZSCALE = "zscale" in names and "tonemap" in names
    return _ZSCALE


def method():
    m = os.environ.get("VIDEO_KIT_TONEMAP", "auto").strip().lower()
    if m in ("avconvert", "zscale", "matrix"):
        return m
    if sys.platform == "darwin" and shutil.which("avconvert"):
        return "avconvert"
    return "zscale" if has_zscale() else "matrix"


def ffmpeg_filter(info, how):
    trc, prim, mat = info.get("color_transfer"), info.get("color_primaries"), info.get("color_space")
    if how == "zscale":
        tin = Z_TRC.get(trc, "709")
        pin = Z_PRIM.get(prim, "2020" if trc in HDR_TRC else "709")
        mi = Z_MAT.get(mat, "2020_ncl" if pin == "2020" else "709")
        head = f"zscale=tin={tin}:pin={pin}:min={mi}:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
        tm = "tonemap=tonemap=hable:desat=0," if trc in HDR_TRC else ""
        return head + tm + "zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    # matrix fallback: primaries + matrix only; HDR transfer curves are treated as BT.709 gamma
    ip = C_PRIM.get(prim, "bt2020" if trc in HDR_TRC else "bt709")
    isp = C_SPACE.get(mat, "bt2020ncl" if ip == "bt2020" else "bt709")
    return f"colorspace=all=bt709:iprimaries={ip}:ispace={isp}:itrc=bt709:irange=tv:format=yuv420p,format=yuv420p"


def to_sdr(src, out, start=None, duration=None, quiet=False):
    """Write an SDR BT.709 copy of src (optionally just a window) to out. Returns out."""
    src, out = Path(src), Path(out)
    how = method()
    if how == "avconvert":
        cmd = ["avconvert", "-s", str(src), "-p", "Preset3840x2160", "-o", str(out)]
        if start is not None:
            cmd += ["--start", f"{start:.3f}"]
        if duration is not None:
            cmd += ["--duration", f"{duration:.3f}"]
        cmd.append("--replace")
    else:
        if how == "matrix" and not quiet:
            print(f"warning: this ffmpeg has no zscale, so {src.name} gets a simple colour-matrix conversion. "
                  "HDR highlights may look flat. Install a full ffmpeg build (Windows: winget install Gyan.FFmpeg).",
                  file=sys.stderr)
        info = probe_colour(src)
        cmd = ["ffmpeg", "-y", "-v", "error"]
        if start is not None:
            cmd += ["-ss", f"{start:.3f}"]
        cmd += ["-i", str(src)]
        if duration is not None:
            cmd += ["-t", f"{duration:.3f}"]
        cmd += ["-map", "0:v:0", "-map", "0:a:0?", "-vf", ffmpeg_filter(info, how),
                "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                "-c:a", "aac", "-b:a", "256k", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"HDR conversion ({how}) failed for {src}:\n{r.stderr[-800:]}{r.stdout[-300:]}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Tone-map HDR / wide-colour footage to SDR BT.709.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("src", help="input clip")
    ap.add_argument("out", help="output .mov or .mp4")
    ap.add_argument("--start", type=float, help="start time in seconds (default: from the beginning)")
    ap.add_argument("--duration", type=float, help="length in seconds (default: to the end)")
    ap.add_argument("--force", action="store_true", help="convert even if the clip is already SDR")
    a = ap.parse_args()
    src = Path(a.src).expanduser()
    if not src.exists():
        sys.exit(f"not found: {src}")
    if not a.force and not needs_sdr(src):
        print(f"{src.name} is already SDR; nothing to do (use --force to convert anyway).")
        return
    out = to_sdr(src, Path(a.out).expanduser(), a.start, a.duration)
    print(f"{out}  (method: {method()})")


if __name__ == "__main__":
    main()
