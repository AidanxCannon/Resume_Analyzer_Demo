import json
import unittest
from pathlib import Path

from services.resume_generation import get_style_presets_metadata, infer_tone_mode


class ResumeToneModeTests(unittest.TestCase):
    def setUp(self):
        self.samples_path = Path(__file__).resolve().parent / "sample_resume_cases.json"

    def test_sample_tone_modes(self):
        cases = json.loads(self.samples_path.read_text())
        for case in cases:
            with self.subTest(case=case["name"]):
                tone = infer_tone_mode(None, case["job_type"])
                self.assertEqual(
                    tone,
                    case["expected_tone"],
                    msg=f"Tone for {case['name']} should be {case['expected_tone']}",
                )

    def test_style_presets_schema(self):
        presets = get_style_presets_metadata()
        keys = {preset["key"] for preset in presets}
        self.assertTrue({"modern", "classic", "minimalist", "creative"}.issubset(keys))
        for preset in presets:
            self.assertIn("name", preset)
            self.assertIn("layout", preset)
            self.assertIn("accent", preset)
            self.assertIn("toneGuidance", preset)


if __name__ == "__main__":
    unittest.main()
