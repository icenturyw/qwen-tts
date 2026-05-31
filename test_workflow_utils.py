import json
import tempfile
import unittest
from pathlib import Path

import workflow_app as app


class WorkflowUtilsTest(unittest.TestCase):
    def sample_plan(self):
        return {
            "title": "测试视频",
            "speaker": "NotARealSpeaker",
            "scenes": [
                {
                    "visual": "一间安静的工作室",
                    "narration": "这是第一段口播。",
                }
            ],
        }

    def test_safe_json_loads_extracts_json_from_markdown(self):
        data = app.safe_json_loads('prefix\n```json\n{"answer": 42}\n```\nsuffix')
        self.assertEqual(data, {"answer": 42})

    def test_validate_plan_fills_defaults_and_normalizes_voice(self):
        plan = app.validate_plan(self.sample_plan())

        self.assertEqual(plan["title"], "测试视频")
        self.assertEqual(plan["speaker"], app.DEFAULT_SPEAKER)
        self.assertEqual(plan["tone"], app.DEFAULT_TONE)
        self.assertEqual(plan["language"], "Chinese")
        self.assertIn("visual_bible", plan)

        scene = plan["scenes"][0]
        self.assertEqual(scene["id"], 1)
        self.assertEqual(scene["subtitle"], "这是第一段口播。")
        self.assertEqual(scene["image_prompt"], "一间安静的工作室")
        self.assertEqual(scene["tts_instruct"], plan["voice_profile"])

    def test_apply_voice_updates_every_scene_tts_instruction(self):
        plan = app.validate_plan(self.sample_plan())
        app.apply_voice(plan, "Ryan", "新闻播报")

        self.assertEqual(plan["speaker"], "Ryan")
        self.assertEqual(plan["tone"], "新闻播报")
        for scene in plan["scenes"]:
            self.assertEqual(scene["tts_instruct"], plan["voice_profile"])

    def test_safe_filename_keeps_ascii_slug_and_hashes_unicode(self):
        ascii_name = app.safe_filename("News Voice A")
        unicode_name = app.safe_filename("新闻播报")

        self.assertTrue(ascii_name.startswith("News_Voice_A_"))
        self.assertRegex(unicode_name, r"^[0-9a-f]{10}$")

    def test_write_manifest_records_artifact_status(self):
        plan = app.validate_plan(self.sample_plan())
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            (run_dir / "images").mkdir()
            (run_dir / "audio").mkdir()
            (run_dir / "images" / "scene_01.png").write_bytes(b"png")
            (run_dir / "audio" / "narration_full.wav").write_bytes(b"wav")

            app.write_manifest(run_dir, plan, "unit_test")
            manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))

        self.assertEqual(manifest["stage"], "unit_test")
        self.assertEqual(manifest["scene_count"], 1)
        self.assertEqual(manifest["artifacts"]["images_ready"], 1)
        self.assertTrue(manifest["artifacts"]["audio_ready"])


if __name__ == "__main__":
    unittest.main()
