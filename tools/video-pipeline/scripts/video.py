"""Video operations backed by ffmpeg.

Every operation is a thin, predictable wrapper around a single ffmpeg
invocation. Nothing here shells out through a string, so filenames with
spaces or quotes are safe, and every failure surfaces ffmpeg's own stderr
rather than a bare non-zero exit code.

Run `python3 scripts/video.py --help` for the command line interface.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

# Aspect ratios worth having as presets. Anything else can be passed as WxH.
PRESETS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),   # TikTok, Reels, Shorts
    "1:1": (1080, 1080),    # square feed posts
    "4:5": (1080, 1350),    # Instagram portrait
    "16:9": (1920, 1080),   # YouTube, landscape
}


class VideoError(RuntimeError):
    """Raised when ffmpeg fails or an input will not survive the operation."""


@dataclass(frozen=True)
class Probe:
    """The handful of facts about a file that the operations actually need."""

    duration: float
    width: int
    height: int
    fps: float
    has_audio: bool
    size_bytes: int

    @property
    def aspect(self) -> float:
        return self.width / self.height if self.height else 0.0


def _require_tool(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise VideoError(
            f"{name} is not installed or not on PATH. "
            "Install ffmpeg (which ships ffprobe) and try again."
        )
    return path


def _run(cmd: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """Run a command, raising VideoError with ffmpeg's own message on failure."""
    result = subprocess.run(
        list(cmd), capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        # ffmpeg puts the useful line at the end of stderr, so lead with that.
        tail = (result.stderr or "").strip().splitlines()
        detail = tail[-1] if tail else f"exit code {result.returncode}"
        raise VideoError(f"{Path(cmd[0]).name} failed: {detail}")
    return result


def probe(src: str | Path) -> Probe:
    """Read duration, dimensions, frame rate and audio presence from a file."""
    src = Path(src)
    if not src.is_file():
        raise VideoError(f"No such file: {src}")

    ffprobe = _require_tool("ffprobe")
    raw = _run([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(src),
    ]).stdout
    data = json.loads(raw)

    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if video is None:
        raise VideoError(f"{src} contains no video stream.")
    has_audio = any(s.get("codec_type") == "audio" for s in streams)

    # Frame rate arrives as a rational string such as "30000/1001".
    num, _, den = video.get("avg_frame_rate", "0/1").partition("/")
    try:
        fps = float(num) / float(den) if float(den) else 0.0
    except (ValueError, ZeroDivisionError):
        fps = 0.0

    duration = float(data.get("format", {}).get("duration") or 0.0)
    return Probe(
        duration=duration,
        width=int(video.get("width", 0)),
        height=int(video.get("height", 0)),
        fps=fps,
        has_audio=has_audio,
        size_bytes=src.stat().st_size,
    )


def _ffmpeg_base(overwrite: bool = True) -> list[str]:
    cmd = [_require_tool("ffmpeg"), "-hide_banner", "-loglevel", "error"]
    cmd.append("-y" if overwrite else "-n")
    return cmd


def _resolve_size(aspect: str) -> tuple[int, int]:
    if aspect in PRESETS:
        return PRESETS[aspect]
    if "x" in aspect.lower():
        w, _, h = aspect.lower().partition("x")
        try:
            return int(w), int(h)
        except ValueError:
            pass
    raise VideoError(
        f"Unrecognised aspect {aspect!r}. "
        f"Use one of {', '.join(PRESETS)} or an explicit size such as 1080x1920."
    )


def trim(src: str | Path, dst: str | Path, start: float, end: float | None = None) -> Path:
    """Cut a section out of a clip, re-encoding so the cut lands on the frame asked for.

    Stream copying would be faster but snaps to the nearest keyframe, which is
    why social clips trimmed with `-c copy` so often start a second late.
    """
    meta = probe(src)
    if start < 0:
        raise VideoError("start must not be negative.")
    if start >= meta.duration:
        raise VideoError(
            f"start {start}s is beyond the clip duration of {meta.duration:.2f}s."
        )
    if end is not None:
        if end <= start:
            raise VideoError("end must be greater than start.")
        end = min(end, meta.duration)

    cmd = _ffmpeg_base() + ["-ss", str(start), "-i", str(src)]
    if end is not None:
        cmd += ["-t", str(end - start)]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20"]
    cmd += ["-c:a", "aac", "-b:a", "128k"] if meta.has_audio else ["-an"]
    cmd += ["-movflags", "+faststart", str(dst)]
    _run(cmd)
    return Path(dst)


def concat(srcs: Iterable[str | Path], dst: str | Path) -> Path:
    """Join clips end to end.

    Clips that already agree on resolution and frame rate go through the concat
    demuxer, which copies streams and is close to instant. Mixed inputs fall
    back to a filter graph that normalises them first, which is slower but is
    the only thing that survives mismatched sources.
    """
    paths = [Path(p) for p in srcs]
    if len(paths) < 2:
        raise VideoError("concat needs at least two input files.")
    metas = [probe(p) for p in paths]

    uniform = all(
        (m.width, m.height, round(m.fps, 2), m.has_audio)
        == (metas[0].width, metas[0].height, round(metas[0].fps, 2), metas[0].has_audio)
        for m in metas
    )

    if uniform:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            for path in paths:
                # The concat demuxer needs single quotes escaped, not shell quoting.
                safe = str(path.resolve()).replace("'", r"'\''")
                handle.write(f"file '{safe}'\n")
            listing = handle.name
        try:
            _run(_ffmpeg_base() + [
                "-f", "concat", "-safe", "0", "-i", listing,
                "-c", "copy", "-movflags", "+faststart", str(dst),
            ])
        finally:
            os.unlink(listing)
        return Path(dst)

    width, height = metas[0].width, metas[0].height
    fps = round(metas[0].fps) or 30
    any_audio = any(m.has_audio for m in metas)

    cmd = _ffmpeg_base()
    for path in paths:
        cmd += ["-i", str(path)]

    parts, labels = [], []
    for index, meta in enumerate(metas):
        parts.append(
            f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps}[v{index}]"
        )
        labels.append(f"[v{index}]")
        if any_audio:
            if meta.has_audio:
                parts.append(f"[{index}:a]aresample=48000,asetpts=PTS-STARTPTS[a{index}]")
            else:
                # A silent track keeps the audio stream count consistent.
                parts.append(
                    f"anullsrc=channel_layout=stereo:sample_rate=48000,"
                    f"atrim=duration={meta.duration}[a{index}]"
                )
            labels.append(f"[a{index}]")

    streams = 2 if any_audio else 1
    outputs = "[outv][outa]" if any_audio else "[outv]"
    parts.append(f"{''.join(labels)}concat=n={len(paths)}:v=1:a={streams - 1}{outputs}")

    cmd += ["-filter_complex", ";".join(parts), "-map", "[outv]"]
    if any_audio:
        cmd += ["-map", "[outa]", "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-movflags", "+faststart", str(dst)]
    _run(cmd)
    return Path(dst)


def reframe(src: str | Path, dst: str | Path, aspect: str = "9:16",
            mode: str = "pad") -> Path:
    """Change a clip's shape for a different platform.

    `crop` fills the frame by cutting the edges off, which suits footage where
    the subject is centred. `pad` keeps the whole frame and fills the gap with a
    blurred copy of itself, which is what most vertical social edits do because
    nothing gets lost.
    """
    width, height = _resolve_size(aspect)
    meta = probe(src)

    if mode == "crop":
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1"
        )
    elif mode == "pad":
        vf = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},boxblur=20:3[bg];"
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
        )
    else:
        raise VideoError(f"mode must be 'crop' or 'pad', got {mode!r}.")

    flag = "-vf" if mode == "crop" else "-filter_complex"
    cmd = _ffmpeg_base() + ["-i", str(src), flag, vf,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "20"]
    cmd += ["-c:a", "copy"] if meta.has_audio else ["-an"]
    cmd += ["-movflags", "+faststart", str(dst)]
    _run(cmd)
    return Path(dst)


def burn_subtitles(src: str | Path, dst: str | Path, srt: str | Path,
                   font_size: int = 24) -> Path:
    """Burn an SRT file into the picture so captions survive silent autoplay."""
    srt = Path(srt)
    if not srt.is_file():
        raise VideoError(f"No such subtitle file: {srt}")

    meta = probe(src)
    # The subtitles filter parses its argument, so colons and backslashes in the
    # path have to be escaped rather than shell quoted.
    escaped = str(srt.resolve()).replace("\\", "/").replace(":", r"\:").replace("'", r"\'")
    style = (
        f"FontSize={font_size},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
        "BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=60"
    )
    cmd = _ffmpeg_base() + [
        "-i", str(src),
        "-vf", f"subtitles='{escaped}':force_style='{style}'",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
    ]
    cmd += ["-c:a", "copy"] if meta.has_audio else ["-an"]
    cmd += ["-movflags", "+faststart", str(dst)]
    _run(cmd)
    return Path(dst)


def compress(src: str | Path, dst: str | Path, target_mb: float,
             max_attempts: int = 3) -> Path:
    """Re-encode to land under a size limit, using two passes to hit it accurately.

    Upload limits are a hard ceiling rather than a preference, so the bitrate is
    solved for from the duration rather than guessing at a CRF and hoping.

    Rate control still misses on short clips, because container and header
    overhead is close to fixed per file and so weighs much more heavily on a
    four second clip than a four minute one. Rather than pad the margin enough
    to cover the worst case, which would waste quality on every long clip, the
    encode measures what it actually produced and corrects the bitrate by the
    ratio it was out by. In practice the first correction is enough.
    """
    meta = probe(src)
    if meta.duration <= 0:
        raise VideoError("Cannot compress a clip with no measurable duration.")
    if target_mb <= 0:
        raise VideoError("target_mb must be greater than zero.")

    audio_kbps = 96 if meta.has_audio else 0
    budget_bits = target_mb * 1024 * 1024 * 8 * 0.97
    video_kbps = math.floor(budget_bits / meta.duration / 1000) - audio_kbps
    if video_kbps < 100:
        raise VideoError(
            f"A {target_mb}MB target over {meta.duration:.1f}s leaves only "
            f"{video_kbps}kbps for video, which will not be watchable. "
            "Trim the clip or raise the target."
        )

    attempt = 0
    while True:
        attempt += 1
        _encode_two_pass(src, dst, video_kbps, audio_kbps, meta.has_audio)
        actual_mb = Path(dst).stat().st_size / 1024 / 1024

        if actual_mb <= target_mb:
            return Path(dst)
        if attempt >= max_attempts:
            raise VideoError(
                f"Could not reach {target_mb}MB after {attempt} attempts, "
                f"closest was {actual_mb:.2f}MB. The clip is probably too short "
                "for rate control to settle, so trim it or raise the target."
            )

        # Scale by how far out we were, with a little extra so the correction
        # overshoots downward rather than creeping toward the limit.
        correction = (target_mb / actual_mb) * 0.97
        video_kbps = math.floor((video_kbps + audio_kbps) * correction) - audio_kbps
        if video_kbps < 100:
            raise VideoError(
                f"Reaching {target_mb}MB would need under 100kbps of video, "
                "which will not be watchable. Trim the clip or raise the target."
            )


def _encode_two_pass(src: str | Path, dst: str | Path, video_kbps: int,
                     audio_kbps: int, has_audio: bool) -> None:
    """Run a two-pass x264 encode at a fixed bitrate, cleaning up the pass log."""
    log_dir = tempfile.mkdtemp(prefix="vt-pass-")
    log = str(Path(log_dir) / "passlog")
    try:
        common = ["-i", str(src), "-c:v", "libx264", "-b:v", f"{video_kbps}k",
                  "-preset", "medium", "-passlogfile", log]
        _run(_ffmpeg_base() + common + ["-pass", "1", "-an", "-f", "null", os.devnull])

        second = _ffmpeg_base() + common + ["-pass", "2"]
        second += ["-c:a", "aac", "-b:a", f"{audio_kbps}k"] if has_audio else ["-an"]
        second += ["-movflags", "+faststart", str(dst)]
        _run(second)
    finally:
        shutil.rmtree(log_dir, ignore_errors=True)


def extract_audio(src: str | Path, dst: str | Path, bitrate: str = "192k") -> Path:
    """Pull the audio track out as MP3, for transcription or a voiceover edit."""
    if not probe(src).has_audio:
        raise VideoError(f"{src} has no audio track to extract.")
    _run(_ffmpeg_base() + [
        "-i", str(src), "-vn", "-acodec", "libmp3lame", "-b:a", bitrate, str(dst),
    ])
    return Path(dst)


def thumbnail(src: str | Path, dst: str | Path, at: float | None = None) -> Path:
    """Grab a still. Defaults to a third of the way in, which beats frame one.

    Opening frames are very often a fade from black, so a poster frame taken at
    zero tends to be a black rectangle.
    """
    meta = probe(src)
    at = meta.duration / 3 if at is None else min(at, max(meta.duration - 0.1, 0))
    _run(_ffmpeg_base() + [
        "-ss", str(at), "-i", str(src), "-frames:v", "1", "-q:v", "2", str(dst),
    ])
    return Path(dst)


def change_speed(src: str | Path, dst: str | Path, factor: float) -> Path:
    """Speed up or slow down, keeping audio in step and at the right pitch."""
    if not 0.25 <= factor <= 4.0:
        raise VideoError("factor must be between 0.25 and 4.0 to stay watchable.")
    meta = probe(src)

    cmd = _ffmpeg_base() + ["-i", str(src)]
    if meta.has_audio:
        # atempo only accepts 0.5 to 2.0, so anything outside that is chained.
        tempos, remaining = [], factor
        while remaining > 2.0:
            tempos.append(2.0)
            remaining /= 2.0
        while remaining < 0.5:
            tempos.append(0.5)
            remaining /= 0.5
        tempos.append(remaining)
        chain = ",".join(f"atempo={t:.4f}" for t in tempos)
        cmd += ["-filter_complex",
                f"[0:v]setpts={1 / factor:.6f}*PTS[v];[0:a]{chain}[a]",
                "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-filter:v", f"setpts={1 / factor:.6f}*PTS", "-an"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-movflags", "+faststart", str(dst)]
    _run(cmd)
    return Path(dst)


OPERATIONS = {
    "probe": probe,
    "trim": trim,
    "concat": concat,
    "reframe": reframe,
    "subtitles": burn_subtitles,
    "compress": compress,
    "audio": extract_audio,
    "thumbnail": thumbnail,
    "speed": change_speed,
}


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="video.py",
        description="ffmpeg operations for short-form video, with sane defaults.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("probe", help="print duration, dimensions and frame rate")
    p.add_argument("src")

    p = sub.add_parser("trim", help="cut a section out of a clip")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--start", type=float, required=True)
    p.add_argument("--end", type=float)

    p = sub.add_parser("concat", help="join clips end to end")
    p.add_argument("srcs", nargs="+"); p.add_argument("--out", required=True)

    p = sub.add_parser("reframe", help="change aspect ratio for another platform")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--aspect", default="9:16")
    p.add_argument("--mode", default="pad", choices=["pad", "crop"])

    p = sub.add_parser("subtitles", help="burn an SRT into the picture")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--srt", required=True)
    p.add_argument("--font-size", type=int, default=24)

    p = sub.add_parser("compress", help="re-encode under a size limit")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--target-mb", type=float, required=True)

    p = sub.add_parser("audio", help="extract the audio track as MP3")
    p.add_argument("src"); p.add_argument("dst")

    p = sub.add_parser("thumbnail", help="grab a poster frame")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--at", type=float)

    p = sub.add_parser("speed", help="speed up or slow down")
    p.add_argument("src"); p.add_argument("dst")
    p.add_argument("--factor", type=float, required=True)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "probe":
            meta = probe(args.src)
            print(json.dumps(meta.__dict__, indent=2))
        elif args.command == "trim":
            print(trim(args.src, args.dst, args.start, args.end))
        elif args.command == "concat":
            print(concat(args.srcs, args.out))
        elif args.command == "reframe":
            print(reframe(args.src, args.dst, args.aspect, args.mode))
        elif args.command == "subtitles":
            print(burn_subtitles(args.src, args.dst, args.srt, args.font_size))
        elif args.command == "compress":
            print(compress(args.src, args.dst, args.target_mb))
        elif args.command == "audio":
            print(extract_audio(args.src, args.dst))
        elif args.command == "thumbnail":
            print(thumbnail(args.src, args.dst, args.at))
        elif args.command == "speed":
            print(change_speed(args.src, args.dst, args.factor))
    except VideoError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
