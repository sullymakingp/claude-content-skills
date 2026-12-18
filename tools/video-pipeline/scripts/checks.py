"""Quality control gates that run before anything is published.

The expensive mistakes in short-form video are not bad edits, they are files
that technically play but fail somewhere downstream: audio that the platform
silently turns down, a caption sitting underneath the interface chrome, a clip
two seconds over the limit. None of those are visible while you are editing and
all of them are cheap to check automatically.

Each check returns a verdict with the measured value and the threshold it was
judged against, so a failure says what was wrong rather than only that
something was.

    python3 scripts/checks.py report out.mp4 --platform tiktok
    python3 scripts/checks.py report out.mp4 --platform reels --overlays plan.json
    python3 scripts/checks.py safe-area out.mp4 preview.jpg --platform tiktok
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from video import VideoError, _ffmpeg_base, _require_tool, _run, probe  # noqa: E402

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
DEFAULT_PROFILES = CONFIG_DIR / "platforms.json"


@dataclass(frozen=True)
class Verdict:
    """One check, its measurement and whether that measurement is acceptable."""

    name: str
    passed: bool
    measured: str
    expected: str
    advice: str = ""

    def __str__(self) -> str:
        mark = "pass" if self.passed else "FAIL"
        line = f"  [{mark}] {self.name}: {self.measured} (wanted {self.expected})"
        return line if self.passed or not self.advice else f"{line}\n         {self.advice}"


@dataclass(frozen=True)
class Loudness:
    """EBU R128 measurements, which is what every platform normalises against."""

    integrated_lufs: float
    loudness_range: float
    true_peak_dbtp: float


@dataclass(frozen=True)
class Box:
    """A rectangle in pixels, used to describe where an overlay will sit."""

    name: str
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    def overlaps(self, other: "Box") -> bool:
        return not (
            self.right <= other.x or other.right <= self.x
            or self.bottom <= other.y or other.bottom <= self.y
        )


@dataclass(frozen=True)
class SafeArea:
    """Margins, as fractions of the frame, that overlays must stay inside.

    Expressed as fractions rather than pixels so one definition covers every
    output size. Platform chrome scales with the frame, so a 12% top margin
    holds whether the export is 1080 or 720 wide.
    """

    top: float
    bottom: float
    left: float
    right: float

    def rect(self, width: int, height: int) -> Box:
        x = round(width * self.left)
        y = round(height * self.top)
        return Box(
            name="safe area",
            x=x,
            y=y,
            width=round(width * (1 - self.left - self.right)),
            height=round(height * (1 - self.top - self.bottom)),
        )

    def contains(self, box: Box, width: int, height: int) -> bool:
        safe = self.rect(width, height)
        return (
            box.x >= safe.x and box.y >= safe.y
            and box.right <= safe.right and box.bottom <= safe.bottom
        )


@dataclass
class Profile:
    """Everything a platform requires of a file, in one place."""

    name: str
    width: int
    height: int
    max_seconds: float
    max_mb: float
    target_lufs: float
    lufs_tolerance: float
    max_true_peak_dbtp: float
    safe_area: SafeArea

    @classmethod
    def from_dict(cls, name: str, data: dict[str, Any]) -> "Profile":
        try:
            margins = data["safe_area"]
            return cls(
                name=name,
                width=int(data["width"]),
                height=int(data["height"]),
                max_seconds=float(data["max_seconds"]),
                max_mb=float(data["max_mb"]),
                target_lufs=float(data["target_lufs"]),
                lufs_tolerance=float(data.get("lufs_tolerance", 1.5)),
                max_true_peak_dbtp=float(data.get("max_true_peak_dbtp", -1.0)),
                safe_area=SafeArea(
                    top=float(margins["top"]), bottom=float(margins["bottom"]),
                    left=float(margins["left"]), right=float(margins["right"]),
                ),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise VideoError(f"Platform profile {name!r} is malformed: {error}") from error


def load_profiles(path: str | Path | None = None) -> dict[str, Profile]:
    path = Path(path) if path else DEFAULT_PROFILES
    if not path.is_file():
        raise VideoError(
            f"No platform profiles at {path}. "
            "Copy config/platforms.json from the repository, or pass --profiles."
        )
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise VideoError(f"{path} is not valid JSON: {error}") from error
    return {name: Profile.from_dict(name, data) for name, data in raw.items()}


def measure_loudness(src: str | Path) -> Loudness:
    """Run an EBU R128 scan and read the integrated loudness back.

    Integrated loudness is what platforms normalise against, so a mix that is
    too hot gets turned down rather than played loud, and one that is too quiet
    is often left alone and simply sounds weak next to everything around it.
    """
    meta = probe(src)
    if not meta.has_audio:
        raise VideoError(f"{src} has no audio track to measure.")

    ffmpeg = _require_tool("ffmpeg")
    # ebur128 prints its summary at info level, so the usual -loglevel error
    # that keeps the rest of the toolkit quiet would throw away the numbers.
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-nostats", "-loglevel", "info",
         "-i", str(src), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    # The summary goes to stderr even on a successful run.
    text = result.stderr or ""

    # At info level ebur128 also logs a running measurement for every frame,
    # and the early frames read -70 LUFS because the gate has not opened yet.
    # Only the block after the final "Summary:" holds the real numbers, so
    # everything is parsed from there rather than from the whole stream.
    if "Summary:" not in text:
        raise VideoError(
            "ffmpeg produced no EBU R128 summary. The build may lack the "
            "ebur128 filter, or the input may have no decodable audio."
        )
    summary = text.rsplit("Summary:", 1)[-1]

    def grab(pattern: str) -> float:
        match = re.search(pattern, summary)
        return float(match.group(1)) if match else float("nan")

    integrated = grab(r"\bI:\s+(-?[\d.]+)\s+LUFS")
    lra = grab(r"\bLRA:\s+(-?[\d.]+)\s+LU")
    peak = grab(r"Peak:\s+(-?[\d.]+)\s+dBFS")

    if integrated != integrated:  # NaN check without importing math
        raise VideoError(
            "Could not read a loudness measurement from ffmpeg. "
            "The build may lack the ebur128 filter."
        )
    return Loudness(integrated_lufs=integrated, loudness_range=lra, true_peak_dbtp=peak)


def annotate_safe_area(src: str | Path, dst: str | Path, profile: Profile,
                       at: float | None = None,
                       overlays: Sequence[Box] = ()) -> Path:
    """Render a still with the safe area drawn on, for a human to glance at.

    Automated geometry catches overlays whose coordinates are known. It cannot
    catch a caption burnt into the picture earlier in the pipeline, so the
    pipeline produces a picture a person can check in two seconds instead.
    """
    meta = probe(src)
    at = meta.duration / 3 if at is None else at
    safe = profile.safe_area.rect(meta.width, meta.height)

    boxes = [
        f"drawbox=x={safe.x}:y={safe.y}:w={safe.width}:h={safe.height}"
        f":color=lime@0.9:t=4"
    ]
    for box in overlays:
        inside = profile.safe_area.contains(box, meta.width, meta.height)
        colour = "cyan" if inside else "red"
        boxes.append(
            f"drawbox=x={box.x}:y={box.y}:w={box.width}:h={box.height}"
            f":color={colour}@0.9:t=3"
        )

    _run(_ffmpeg_base() + [
        "-ss", str(at), "-i", str(src), "-frames:v", "1",
        "-vf", ",".join(boxes), "-q:v", "2", str(dst),
    ])
    return Path(dst)


def check_overlays(width: int, height: int, overlays: Sequence[Box],
                   profile: Profile) -> list[Verdict]:
    """Confirm every overlay sits inside the safe area and none collide."""
    verdicts: list[Verdict] = []
    safe = profile.safe_area.rect(width, height)

    for box in overlays:
        inside = profile.safe_area.contains(box, width, height)
        verdicts.append(Verdict(
            name=f"{box.name} inside safe area",
            passed=inside,
            measured=f"({box.x}, {box.y}) to ({box.right}, {box.bottom})",
            expected=f"within ({safe.x}, {safe.y}) to ({safe.right}, {safe.bottom})",
            advice="Move it inward or reduce its size." if not inside else "",
        ))

    for index, first in enumerate(overlays):
        for second in overlays[index + 1:]:
            clash = first.overlaps(second)
            verdicts.append(Verdict(
                name=f"{first.name} clear of {second.name}",
                passed=not clash,
                measured="overlapping" if clash else "no overlap",
                expected="no overlap",
                advice="Separate them so neither is obscured." if clash else "",
            ))
    return verdicts


def run_checks(src: str | Path, profile: Profile,
               overlays: Sequence[Box] = ()) -> list[Verdict]:
    """Every gate that can be judged from the file itself."""
    meta = probe(src)
    verdicts: list[Verdict] = []

    verdicts.append(Verdict(
        name="frame size",
        passed=(meta.width, meta.height) == (profile.width, profile.height),
        measured=f"{meta.width}x{meta.height}",
        expected=f"{profile.width}x{profile.height}",
        advice=f"Run reframe with --aspect {profile.width}x{profile.height}.",
    ))

    verdicts.append(Verdict(
        name="duration",
        passed=meta.duration <= profile.max_seconds,
        measured=f"{meta.duration:.1f}s",
        expected=f"at most {profile.max_seconds:.0f}s",
        advice="Trim it down before publishing.",
    ))

    size_mb = Path(src).stat().st_size / 1024 / 1024
    verdicts.append(Verdict(
        name="file size",
        passed=size_mb <= profile.max_mb,
        measured=f"{size_mb:.2f}MB",
        expected=f"at most {profile.max_mb:.0f}MB",
        advice=f"Run compress with --target-mb {profile.max_mb:.0f}.",
    ))

    if meta.has_audio:
        loudness = measure_loudness(src)
        drift = abs(loudness.integrated_lufs - profile.target_lufs)
        verdicts.append(Verdict(
            name="integrated loudness",
            passed=drift <= profile.lufs_tolerance,
            measured=f"{loudness.integrated_lufs:.1f} LUFS",
            expected=f"{profile.target_lufs:.1f} +/- {profile.lufs_tolerance} LUFS",
            advice=(
                "Too quiet next to everything else in the feed."
                if loudness.integrated_lufs < profile.target_lufs
                else "The platform will turn this down, so mix it rather than let it."
            ),
        ))
        if loudness.true_peak_dbtp == loudness.true_peak_dbtp:  # not NaN
            verdicts.append(Verdict(
                name="true peak",
                passed=loudness.true_peak_dbtp <= profile.max_true_peak_dbtp,
                measured=f"{loudness.true_peak_dbtp:.1f} dBTP",
                expected=f"at most {profile.max_true_peak_dbtp:.1f} dBTP",
                advice="Peaks this high distort once the platform re-encodes.",
            ))
    else:
        verdicts.append(Verdict(
            name="audio present",
            passed=False,
            measured="no audio track",
            expected="an audio track",
            advice="Silent video is usually a mistake rather than a choice.",
        ))

    verdicts.extend(check_overlays(meta.width, meta.height, overlays, profile))
    return verdicts


def load_overlays(path: str | Path) -> list[Box]:
    """Read the planned overlay positions, as the build step would emit them."""
    path = Path(path)
    if not path.is_file():
        raise VideoError(f"No such overlay plan: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise VideoError(f"{path} is not valid JSON: {error}") from error

    boxes = []
    for index, item in enumerate(raw):
        try:
            boxes.append(Box(
                name=str(item.get("name", f"overlay {index + 1}")),
                x=int(item["x"]), y=int(item["y"]),
                width=int(item["width"]), height=int(item["height"]),
            ))
        except (KeyError, TypeError, ValueError) as error:
            raise VideoError(
                f"Overlay {index + 1} in {path} is malformed: {error}. "
                'Each needs name, x, y, width and height.'
            ) from error
    return boxes


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="checks.py",
        description="Quality control gates that run before anything is published.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="run every gate and print the verdicts")
    report.add_argument("src")
    report.add_argument("--platform", required=True)
    report.add_argument("--profiles", help="path to an alternative platforms.json")
    report.add_argument("--overlays", help="JSON file of planned overlay positions")
    report.add_argument("--json", action="store_true", help="machine-readable output")

    area = sub.add_parser("safe-area", help="render a still with the safe area drawn on")
    area.add_argument("src"); area.add_argument("dst")
    area.add_argument("--platform", required=True)
    area.add_argument("--profiles")
    area.add_argument("--overlays")
    area.add_argument("--at", type=float)

    platforms = sub.add_parser("platforms", help="list the configured platforms")
    platforms.add_argument("--profiles")

    args = parser.parse_args(argv)

    try:
        profiles = load_profiles(getattr(args, "profiles", None))

        if args.command == "platforms":
            for name, profile in sorted(profiles.items()):
                print(f"{name:10s} {profile.width}x{profile.height}  "
                      f"max {profile.max_seconds:.0f}s  {profile.max_mb:.0f}MB  "
                      f"{profile.target_lufs:.0f} LUFS")
            return 0

        if args.platform not in profiles:
            raise VideoError(
                f"Unknown platform {args.platform!r}. "
                f"Configured: {', '.join(sorted(profiles))}."
            )
        profile = profiles[args.platform]
        overlays = load_overlays(args.overlays) if args.overlays else []

        if args.command == "safe-area":
            out = annotate_safe_area(args.src, args.dst, profile, args.at, overlays)
            print(out)
            return 0

        verdicts = run_checks(args.src, profile, overlays)

        if args.json:
            print(json.dumps(
                {"platform": profile.name,
                 "passed": all(v.passed for v in verdicts),
                 "checks": [v.__dict__ for v in verdicts]},
                indent=2,
            ))
        else:
            failures = [v for v in verdicts if not v.passed]
            print(f"{Path(args.src).name} against {profile.name}")
            for verdict in verdicts:
                print(verdict)
            print()
            print(f"{len(verdicts) - len(failures)}/{len(verdicts)} checks passed")
        return 0 if all(v.passed for v in verdicts) else 1

    except VideoError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
