"""Unit tests for the quality control gates.

The geometry tests run without ffmpeg, because they are pure arithmetic and
there is no reason to make them slow. The measurement tests need it.

    python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import checks  # noqa: E402
import video  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


class SafeAreaGeometryTest(unittest.TestCase):
    """Pure geometry, so no ffmpeg and no temporary files."""

    def setUp(self) -> None:
        self.area = checks.SafeArea(top=0.10, bottom=0.20, left=0.05, right=0.15)

    def test_rect_is_computed_from_the_frame_size(self):
        rect = self.area.rect(1000, 2000)
        self.assertEqual((rect.x, rect.y), (50, 200))
        self.assertEqual((rect.width, rect.height), (800, 1400))

    def test_fractions_scale_with_the_frame(self):
        small = self.area.rect(540, 960)
        large = self.area.rect(1080, 1920)
        self.assertEqual(small.x * 2, large.x)
        self.assertEqual(small.width * 2, large.width)

    def test_a_box_inside_the_area_is_accepted(self):
        box = checks.Box("caption", x=100, y=300, width=600, height=200)
        self.assertTrue(self.area.contains(box, 1000, 2000))

    def test_a_box_breaching_the_right_margin_is_rejected(self):
        box = checks.Box("caption", x=100, y=300, width=900, height=200)
        self.assertFalse(self.area.contains(box, 1000, 2000))

    def test_a_box_breaching_the_bottom_margin_is_rejected(self):
        box = checks.Box("caption", x=100, y=1500, width=400, height=200)
        self.assertFalse(self.area.contains(box, 1000, 2000))

    def test_a_box_exactly_on_the_boundary_is_accepted(self):
        box = checks.Box("caption", x=50, y=200, width=800, height=1400)
        self.assertTrue(self.area.contains(box, 1000, 2000))


class OverlayCollisionTest(unittest.TestCase):

    def test_separated_boxes_do_not_overlap(self):
        first = checks.Box("a", 0, 0, 100, 100)
        second = checks.Box("b", 200, 200, 100, 100)
        self.assertFalse(first.overlaps(second))

    def test_boxes_sharing_an_edge_do_not_overlap(self):
        first = checks.Box("a", 0, 0, 100, 100)
        second = checks.Box("b", 100, 0, 100, 100)
        self.assertFalse(first.overlaps(second))

    def test_boxes_sharing_area_do_overlap(self):
        first = checks.Box("a", 0, 0, 100, 100)
        second = checks.Box("b", 50, 50, 100, 100)
        self.assertTrue(first.overlaps(second))

    def test_overlap_is_symmetric(self):
        first = checks.Box("a", 0, 0, 100, 100)
        second = checks.Box("b", 50, 50, 100, 100)
        self.assertEqual(first.overlaps(second), second.overlaps(first))

    def test_a_clash_is_reported_once_not_twice(self):
        profile = checks.load_profiles()["tiktok"]
        overlays = [
            checks.Box("a", 100, 400, 400, 200),
            checks.Box("b", 300, 500, 400, 200),
        ]
        verdicts = checks.check_overlays(1080, 1920, overlays, profile)
        clashes = [v for v in verdicts if "clear of" in v.name]
        self.assertEqual(len(clashes), 1)
        self.assertFalse(clashes[0].passed)


class ProfileLoadingTest(unittest.TestCase):

    def test_the_shipped_profiles_all_parse(self):
        profiles = checks.load_profiles()
        self.assertIn("tiktok", profiles)
        for name, profile in profiles.items():
            with self.subTest(platform=name):
                self.assertGreater(profile.width, 0)
                self.assertGreater(profile.max_seconds, 0)
                self.assertLess(profile.target_lufs, 0)

    def test_the_example_overlay_plan_sits_inside_every_vertical_safe_area(self):
        overlays = checks.load_overlays(REPO / "config" / "overlays.example.json")
        profiles = checks.load_profiles()
        for name in ("tiktok", "reels", "shorts"):
            with self.subTest(platform=name):
                verdicts = checks.check_overlays(1080, 1920, overlays, profiles[name])
                self.assertTrue(all(v.passed for v in verdicts),
                                [v.name for v in verdicts if not v.passed])

    def test_a_missing_profile_file_is_reported_clearly(self):
        with self.assertRaises(video.VideoError) as caught:
            checks.load_profiles("/nonexistent/platforms.json")
        self.assertIn("platforms", str(caught.exception))

    def test_malformed_json_is_reported_clearly(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            handle.write("{not json")
            path = handle.name
        try:
            with self.assertRaises(video.VideoError) as caught:
                checks.load_profiles(path)
            self.assertIn("valid JSON", str(caught.exception))
        finally:
            Path(path).unlink()

    def test_a_profile_missing_a_field_is_reported_clearly(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"broken": {"width": 1080}}, handle)
            path = handle.name
        try:
            with self.assertRaises(video.VideoError) as caught:
                checks.load_profiles(path)
            self.assertIn("malformed", str(caught.exception))
        finally:
            Path(path).unlink()

    def test_a_malformed_overlay_plan_names_the_offending_entry(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump([{"name": "only a name"}], handle)
            path = handle.name
        try:
            with self.assertRaises(video.VideoError) as caught:
                checks.load_overlays(path)
            self.assertIn("Overlay 1", str(caught.exception))
        finally:
            Path(path).unlink()


@unittest.skipIf(shutil.which("ffmpeg") is None, "ffmpeg is not installed")
class MeasurementTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
        cls.dir = Path(tempfile.mkdtemp(prefix="vt-checks-"))
        cls.profiles = checks.load_profiles()

        # A vertical clip at roughly the right loudness for social.
        cls.clip = cls.dir / "vertical.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=5:size=1080x1920:rate=30",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=5",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "libx264", "-c:a", "aac", "-shortest", str(cls.clip),
        ], check=True, capture_output=True)

        cls.silent = cls.dir / "silent.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "lavfi", "-i", "testsrc=duration=3:size=1080x1920:rate=30",
            "-c:v", "libx264", "-an", str(cls.silent),
        ], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_loudness_is_measured_in_a_plausible_range(self):
        loudness = checks.measure_loudness(self.clip)
        self.assertLess(loudness.integrated_lufs, 0)
        self.assertGreater(loudness.integrated_lufs, -70)

    def test_normalising_to_a_target_lands_near_it(self):
        loudness = checks.measure_loudness(self.clip)
        self.assertAlmostEqual(loudness.integrated_lufs, -14.0, delta=2.0)

    def test_measuring_a_silent_clip_is_refused(self):
        with self.assertRaises(video.VideoError):
            checks.measure_loudness(self.silent)

    def test_a_conforming_clip_passes_the_structural_gates(self):
        verdicts = checks.run_checks(self.clip, self.profiles["tiktok"])
        by_name = {v.name: v for v in verdicts}
        self.assertTrue(by_name["frame size"].passed)
        self.assertTrue(by_name["duration"].passed)
        self.assertTrue(by_name["file size"].passed)

    def test_the_wrong_frame_size_fails_with_advice(self):
        verdicts = checks.run_checks(self.clip, self.profiles["landscape"])
        verdict = next(v for v in verdicts if v.name == "frame size")
        self.assertFalse(verdict.passed)
        self.assertIn("reframe", verdict.advice)

    def test_a_silent_clip_fails_the_audio_gate(self):
        verdicts = checks.run_checks(self.silent, self.profiles["tiktok"])
        verdict = next(v for v in verdicts if v.name == "audio present")
        self.assertFalse(verdict.passed)

    def test_the_safe_area_still_is_rendered(self):
        overlays = checks.load_overlays(REPO / "config" / "overlays.example.json")
        out = checks.annotate_safe_area(
            self.clip, self.dir / "preview.jpg", self.profiles["tiktok"],
            overlays=overlays,
        )
        self.assertTrue(out.is_file())
        self.assertGreater(out.stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
