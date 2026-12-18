"""Scenario evaluation for the toolkit.

The unit tests check that each operation does what it says. This checks
something different and more useful: that a realistic multi-step job produces
output a platform would actually accept.

Each case states a goal in plain language, runs the pipeline a person would
run, and asserts against acceptance criteria rather than against an exact
output, because encoders are not bit-reproducible across versions.

    python3 tests/eval.py
    python3 tests/eval.py --case vertical_captioned_under_limit

Exits non-zero if any case fails, so it can gate a commit.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import checks  # noqa: E402
import deliver  # noqa: E402
import video  # noqa: E402


@dataclass
class Result:
    name: str
    goal: str
    passed: bool
    seconds: float
    checks: list[tuple[str, bool, str]] = field(default_factory=list)
    error: str = ""


class Checker:
    """Collects named assertions so a case reports every failure, not just the first."""

    def __init__(self) -> None:
        self.checks: list[tuple[str, bool, str]] = []

    def expect(self, label: str, condition: bool, detail: str = "") -> None:
        self.checks.append((label, bool(condition), detail))

    def close_to(self, label: str, actual: float, expected: float, tolerance: float) -> None:
        ok = abs(actual - expected) <= tolerance
        self.expect(label, ok, f"got {actual:.2f}, wanted {expected:.2f} +/- {tolerance}")

    @property
    def passed(self) -> bool:
        return all(ok for _, ok, _ in self.checks)


def _source_clip(path: Path, seconds: int = 12) -> Path:
    """A landscape clip with audio, standing in for raw footage off a phone."""
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size=1920x1080:rate=30",
        "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
        "-c:v", "libx264", "-c:a", "aac", "-shortest", str(path),
    ], check=True, capture_output=True)
    return path


# Each case takes a working directory and a Checker, and runs a real pipeline.

def case_vertical_captioned_under_limit(work: Path, check: Checker) -> None:
    """A landscape clip becomes a captioned vertical cut inside a size budget."""
    source = _source_clip(work / "source.mp4")

    srt = work / "captions.srt"
    srt.write_text(
        "1\n00:00:00,500 --> 00:00:03,000\nOpening line\n\n"
        "2\n00:00:03,500 --> 00:00:06,000\nSecond line\n",
        encoding="utf-8",
    )

    # The order the skill recommends: trim, reframe, caption, compress last.
    cut = video.trim(source, work / "1_cut.mp4", 2.0, 9.0)
    vertical = video.reframe(cut, work / "2_vertical.mp4", "9:16", "pad")
    captioned = video.burn_subtitles(vertical, work / "3_captioned.mp4", srt)
    final = video.compress(captioned, work / "4_final.mp4", 2.0)

    meta = video.probe(final)
    check.close_to("duration survives the pipeline", meta.duration, 7.0, 0.4)
    check.expect("exact vertical dimensions", (meta.width, meta.height) == (1080, 1920),
                 f"got {meta.width}x{meta.height}")
    check.expect("audio preserved", meta.has_audio)
    size_mb = final.stat().st_size / 1024 / 1024
    check.expect("inside the 2MB budget", size_mb <= 2.0, f"got {size_mb:.2f}MB")
    check.expect("not degenerate", size_mb > 0.05, f"got {size_mb:.2f}MB")


def case_mixed_sources_join_cleanly(work: Path, check: Checker) -> None:
    """Clips from different cameras join into one consistent file."""
    landscape = _source_clip(work / "landscape.mp4", seconds=5)
    square = work / "square.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "smptebars=duration=4:size=720x720:rate=24",
        "-c:v", "libx264", "-an", str(square),
    ], check=True, capture_output=True)

    joined = video.concat([landscape, square], work / "joined.mp4")
    meta = video.probe(joined)

    check.close_to("durations add up", meta.duration, 9.0, 0.6)
    check.expect("normalised to the first clip's size",
                 (meta.width, meta.height) == (1920, 1080),
                 f"got {meta.width}x{meta.height}")
    check.expect("silent clip did not drop the audio stream", meta.has_audio)


def case_ready_for_telegram(work: Path, check: Checker) -> None:
    """A finished cut passes delivery's pre-flight checks without credentials."""
    source = _source_clip(work / "source.mp4", seconds=8)
    final = video.compress(source, work / "final.mp4", 1.0)

    report = deliver.deliver(final, caption="Evaluation run", dry_run=True)
    check.expect("delivery accepted the file", report.get("ok") is True)
    check.expect("sent inline as a video", report.get("method") == "sendVideo",
                 f"chose {report.get('method')}")
    check.expect("size reported under the bot ceiling",
                 report["size_mb"] <= deliver.MAX_UPLOAD_MB,
                 f"{report['size_mb']}MB")


def case_oversized_file_is_refused_early(work: Path, check: Checker) -> None:
    """Something past the upload ceiling fails before any transfer starts."""
    oversized = work / "oversized.mp4"
    with oversized.open("wb") as handle:
        handle.write(b"\0" * int((deliver.MAX_UPLOAD_MB + 5) * 1024 * 1024))

    try:
        deliver.deliver(oversized, dry_run=True)
        check.expect("refused before upload", False, "it was accepted")
    except deliver.DeliveryError as error:
        message = str(error)
        check.expect("refused before upload", True)
        check.expect("error names the limit", "50MB" in message, message)
        check.expect("error suggests the fix", "compress" in message, message)


def case_impossible_request_fails_clearly(work: Path, check: Checker) -> None:
    """An unmeetable size target is refused rather than silently botched."""
    source = _source_clip(work / "source.mp4", seconds=10)
    try:
        video.compress(source, work / "tiny.mp4", 0.005)
        check.expect("refused an unmeetable target", False, "it produced a file")
    except video.VideoError as error:
        message = str(error)
        check.expect("refused an unmeetable target", True)
        check.expect("error explains why", "watchable" in message, message)
        check.expect("error says what to do", "Trim" in message or "raise" in message,
                     message)


def case_publish_gate_catches_problems(work: Path, check: Checker) -> None:
    """The gate passes a conforming file and refuses a non-conforming one."""
    profile = checks.load_profiles()["tiktok"]

    # Conforming: vertical, short, normalised to the platform's target.
    good = work / "good.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc=duration=6:size=1080x1920:rate=30",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:v", "libx264", "-c:a", "aac", "-shortest", str(good),
    ], check=True, capture_output=True)

    overlays = checks.load_overlays(
        Path(__file__).resolve().parent.parent / "config" / "overlays.example.json"
    )
    verdicts = checks.run_checks(good, profile, overlays)
    failed = [v.name for v in verdicts if not v.passed]
    check.expect("conforming file clears every gate", not failed, f"failed: {failed}")

    # Non-conforming: landscape, so the wrong shape for a vertical platform.
    bad = work / "bad.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc=duration=6:size=1920x1080:rate=30",
        "-c:v", "libx264", "-an", str(bad),
    ], check=True, capture_output=True)

    verdicts = checks.run_checks(bad, profile)
    by_name = {v.name: v for v in verdicts}
    check.expect("wrong frame size is caught", not by_name["frame size"].passed)
    check.expect("missing audio is caught", not by_name["audio present"].passed)
    check.expect("the frame size failure says what to run",
                 "reframe" in by_name["frame size"].advice,
                 by_name["frame size"].advice)

    # An overlay outside the safe area is caught by geometry alone.
    stray = [checks.Box("logo", x=1000, y=250, width=240, height=110)]
    verdicts = checks.check_overlays(1080, 1920, stray, profile)
    check.expect("overlay outside the safe area is caught",
                 not all(v.passed for v in verdicts))


def case_safe_area_still_is_reviewable(work: Path, check: Checker) -> None:
    """A human-review still is produced, since geometry cannot see burnt-in text."""
    profile = checks.load_profiles()["reels"]
    clip = _source_clip(work / "source.mp4", seconds=5)
    vertical = video.reframe(clip, work / "vertical.mp4", "9:16", "pad")

    overlays = checks.load_overlays(
        Path(__file__).resolve().parent.parent / "config" / "overlays.example.json"
    )
    still = checks.annotate_safe_area(
        vertical, work / "preview.jpg", profile, overlays=overlays
    )
    check.expect("a still was produced", still.is_file())
    check.expect("the still is not blank", still.stat().st_size > 5000,
                 f"{still.stat().st_size} bytes")


CASES: dict[str, tuple[str, Callable[[Path, Checker], None]]] = {
    "vertical_captioned_under_limit": (
        "Turn landscape footage into a captioned 9:16 cut under 2MB",
        case_vertical_captioned_under_limit,
    ),
    "mixed_sources_join_cleanly": (
        "Join clips of different sizes, frame rates and audio into one file",
        case_mixed_sources_join_cleanly,
    ),
    "ready_for_telegram": (
        "Confirm a finished cut will be accepted by the delivery step",
        case_ready_for_telegram,
    ),
    "oversized_file_is_refused_early": (
        "Refuse an oversized upload before spending the transfer",
        case_oversized_file_is_refused_early,
    ),
    "impossible_request_fails_clearly": (
        "Refuse an unmeetable size target with an actionable message",
        case_impossible_request_fails_clearly,
    ),
    "publish_gate_catches_problems": (
        "Pass a conforming file and refuse a non-conforming one at the gate",
        case_publish_gate_catches_problems,
    ),
    "safe_area_still_is_reviewable": (
        "Produce a human-review still, since geometry cannot see burnt-in text",
        case_safe_area_still_is_reviewable,
    ),
}


def run(selected: list[str] | None = None) -> list[Result]:
    results: list[Result] = []
    for name, (goal, func) in CASES.items():
        if selected and name not in selected:
            continue
        work = Path(tempfile.mkdtemp(prefix=f"eval-{name}-"))
        check = Checker()
        started = time.monotonic()
        error = ""
        try:
            func(work, check)
            passed = check.passed
        except Exception as exc:  # noqa: BLE001 - a crash is a failed case, not a stop
            passed = False
            error = f"{type(exc).__name__}: {exc}"
        finally:
            shutil.rmtree(work, ignore_errors=True)
        results.append(Result(name, goal, passed, time.monotonic() - started,
                              check.checks, error))
    return results


def report(results: list[Result]) -> int:
    for result in results:
        mark = "PASS" if result.passed else "FAIL"
        print(f"[{mark}] {result.name}  ({result.seconds:.1f}s)")
        print(f"       {result.goal}")
        for label, ok, detail in result.checks:
            tick = "  ok " if ok else "  XX "
            suffix = f"  ({detail})" if detail and not ok else ""
            print(f"     {tick}{label}{suffix}")
        if result.error:
            print(f"       error: {result.error}")
        print()

    passed = sum(1 for r in results if r.passed)
    total = len(results)
    print(f"{passed}/{total} cases passed")
    return 0 if passed == total else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the scenario evaluation.")
    parser.add_argument("--case", action="append", choices=sorted(CASES),
                        help="run only this case; repeatable")
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        print("ffmpeg is not installed, so the evaluation cannot run.", file=sys.stderr)
        return 1
    return report(run(args.case))


if __name__ == "__main__":
    raise SystemExit(main())
