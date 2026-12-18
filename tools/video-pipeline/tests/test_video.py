"""Unit tests for the video operations.

Fixtures are generated with ffmpeg rather than committed, which keeps the repo
small and means the tests exercise real encoding rather than a stub.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import video  # noqa: E402


def _make_clip(path: Path, seconds: int, size: str, fps: int, audio: bool) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size={size}:rate={fps}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}"]
    cmd += ["-c:v", "libx264"]
    cmd += ["-c:a", "aac", "-shortest"] if audio else ["-an"]
    cmd += [str(path)]
    subprocess.run(cmd, check=True, capture_output=True)


@unittest.skipIf(shutil.which("ffmpeg") is None, "ffmpeg is not installed")
class VideoOperationsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = Path(tempfile.mkdtemp(prefix="vt-tests-"))
        cls.with_audio = cls.dir / "with_audio.mp4"
        cls.no_audio = cls.dir / "no_audio.mp4"
        cls.odd_shape = cls.dir / "odd_shape.mp4"
        _make_clip(cls.with_audio, 6, "1280x720", 30, audio=True)
        _make_clip(cls.no_audio, 4, "1280x720", 30, audio=False)
        _make_clip(cls.odd_shape, 3, "640x480", 25, audio=False)

        cls.srt = cls.dir / "captions.srt"
        cls.srt.write_text(
            "1\n00:00:00,500 --> 00:00:02,500\nFirst line\n\n"
            "2\n00:00:03,000 --> 00:00:05,000\nSecond line\n",
            encoding="utf-8",
        )

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.dir, ignore_errors=True)

    def out(self, name: str) -> Path:
        return self.dir / name

    # probe

    def test_probe_reads_the_real_properties(self):
        meta = video.probe(self.with_audio)
        self.assertAlmostEqual(meta.duration, 6.0, delta=0.2)
        self.assertEqual((meta.width, meta.height), (1280, 720))
        self.assertAlmostEqual(meta.fps, 30.0, delta=0.5)
        self.assertTrue(meta.has_audio)

    def test_probe_detects_a_missing_audio_track(self):
        self.assertFalse(video.probe(self.no_audio).has_audio)

    def test_probe_rejects_a_missing_file(self):
        with self.assertRaises(video.VideoError):
            video.probe(self.dir / "does_not_exist.mp4")

    # trim

    def test_trim_produces_the_requested_duration(self):
        out = video.trim(self.with_audio, self.out("trimmed.mp4"), 1.0, 3.0)
        self.assertAlmostEqual(video.probe(out).duration, 2.0, delta=0.2)

    def test_trim_to_the_end_when_no_end_is_given(self):
        out = video.trim(self.with_audio, self.out("tail.mp4"), 4.0)
        self.assertAlmostEqual(video.probe(out).duration, 2.0, delta=0.3)

    def test_trim_clamps_an_end_beyond_the_clip(self):
        out = video.trim(self.with_audio, self.out("clamped.mp4"), 0.0, 99.0)
        self.assertAlmostEqual(video.probe(out).duration, 6.0, delta=0.3)

    def test_trim_rejects_a_start_past_the_end_of_the_clip(self):
        with self.assertRaises(video.VideoError):
            video.trim(self.with_audio, self.out("bad.mp4"), 99.0)

    def test_trim_rejects_an_inverted_range(self):
        with self.assertRaises(video.VideoError):
            video.trim(self.with_audio, self.out("bad.mp4"), 3.0, 1.0)

    # concat

    def test_concat_of_matching_clips_sums_the_durations(self):
        second = self.out("second.mp4")
        _make_clip(second, 4, "1280x720", 30, audio=True)
        out = video.concat([self.with_audio, second], self.out("joined.mp4"))
        self.assertAlmostEqual(video.probe(out).duration, 10.0, delta=0.4)

    def test_concat_normalises_mismatched_clips(self):
        out = video.concat(
            [self.with_audio, self.odd_shape], self.out("mixed.mp4")
        )
        meta = video.probe(out)
        self.assertAlmostEqual(meta.duration, 9.0, delta=0.5)
        self.assertEqual((meta.width, meta.height), (1280, 720))
        # The silent clip gets a generated track so the streams line up.
        self.assertTrue(meta.has_audio)

    def test_concat_needs_more_than_one_input(self):
        with self.assertRaises(video.VideoError):
            video.concat([self.with_audio], self.out("nope.mp4"))

    # reframe

    def test_reframe_pad_hits_the_exact_preset_size(self):
        out = video.reframe(self.with_audio, self.out("pad.mp4"), "9:16", "pad")
        meta = video.probe(out)
        self.assertEqual((meta.width, meta.height), (1080, 1920))

    def test_reframe_crop_hits_the_exact_preset_size(self):
        out = video.reframe(self.with_audio, self.out("crop.mp4"), "1:1", "crop")
        meta = video.probe(out)
        self.assertEqual((meta.width, meta.height), (1080, 1080))

    def test_reframe_accepts_an_explicit_size(self):
        out = video.reframe(self.no_audio, self.out("explicit.mp4"), "720x1280", "crop")
        meta = video.probe(out)
        self.assertEqual((meta.width, meta.height), (720, 1280))

    def test_reframe_rejects_an_unknown_aspect(self):
        with self.assertRaises(video.VideoError):
            video.reframe(self.with_audio, self.out("nope.mp4"), "7:3")

    def test_reframe_rejects_an_unknown_mode(self):
        with self.assertRaises(video.VideoError):
            video.reframe(self.with_audio, self.out("nope.mp4"), "9:16", "stretch")

    # subtitles

    def test_subtitles_burn_in_without_changing_the_duration(self):
        out = video.burn_subtitles(self.with_audio, self.out("subs.mp4"), self.srt)
        self.assertAlmostEqual(video.probe(out).duration, 6.0, delta=0.3)

    def test_subtitles_reject_a_missing_srt(self):
        with self.assertRaises(video.VideoError):
            video.burn_subtitles(
                self.with_audio, self.out("nope.mp4"), self.dir / "absent.srt"
            )

    # compress

    def test_compress_lands_under_the_target(self):
        target = 0.4
        out = video.compress(self.with_audio, self.out("small.mp4"), target)
        self.assertLessEqual(out.stat().st_size / 1024 / 1024, target)

    def test_compress_preserves_the_duration(self):
        out = video.compress(self.with_audio, self.out("small2.mp4"), 0.5)
        self.assertAlmostEqual(video.probe(out).duration, 6.0, delta=0.3)

    def test_compress_refuses_an_impossible_target(self):
        with self.assertRaises(video.VideoError):
            video.compress(self.with_audio, self.out("nope.mp4"), 0.001)

    def test_compress_rejects_a_nonsense_target(self):
        with self.assertRaises(video.VideoError):
            video.compress(self.with_audio, self.out("nope.mp4"), 0)

    # audio, thumbnail, speed

    def test_extract_audio_writes_a_file(self):
        out = video.extract_audio(self.with_audio, self.out("track.mp3"))
        self.assertGreater(out.stat().st_size, 1000)

    def test_extract_audio_refuses_a_silent_clip(self):
        with self.assertRaises(video.VideoError):
            video.extract_audio(self.no_audio, self.out("nope.mp3"))

    def test_thumbnail_defaults_away_from_the_first_frame(self):
        out = video.thumbnail(self.with_audio, self.out("thumb.jpg"))
        self.assertGreater(out.stat().st_size, 1000)

    def test_speed_up_shortens_the_clip(self):
        out = video.change_speed(self.with_audio, self.out("fast.mp4"), 2.0)
        self.assertAlmostEqual(video.probe(out).duration, 3.0, delta=0.3)

    def test_slow_down_lengthens_the_clip(self):
        out = video.change_speed(self.no_audio, self.out("slow.mp4"), 0.5)
        self.assertAlmostEqual(video.probe(out).duration, 8.0, delta=0.4)

    def test_extreme_speed_factors_are_rejected(self):
        for factor in (0.1, 10.0):
            with self.subTest(factor=factor), self.assertRaises(video.VideoError):
                video.change_speed(self.with_audio, self.out("nope.mp4"), factor)

    # paths

    def test_filenames_with_spaces_and_quotes_survive(self):
        awkward = self.dir / "a clip's name.mp4"
        shutil.copy(self.with_audio, awkward)
        out = video.trim(awkward, self.dir / "an output file.mp4", 0.0, 2.0)
        self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
