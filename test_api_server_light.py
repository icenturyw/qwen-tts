import os
import tempfile
import unittest
from pathlib import Path

os.environ["QWEN_TTS_SKIP_STARTUP_LOAD"] = "1"

from fastapi.testclient import TestClient

import api_server


class ApiServerLightTest(unittest.TestCase):
    def test_health_does_not_load_model(self):
        with TestClient(api_server.app) as client:
            response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertFalse(data["model_loaded"])
        self.assertIn("custom", data["models"])
        self.assertIn("clone", data["models"])

    def test_health_reports_runtime_error_when_torch_is_unavailable(self):
        original_get_torch = api_server.get_torch

        def missing_torch():
            raise ImportError("torch unavailable for test")

        try:
            api_server.get_torch = missing_torch
            with TestClient(api_server.app) as client:
                response = client.get("/health")
        finally:
            api_server.get_torch = original_get_torch

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["device"], "unavailable")
        self.assertEqual(data["dtype"], "unavailable")
        self.assertFalse(data["cuda_available"])
        self.assertIn("torch unavailable for test", data["runtime_error"])

    def test_empty_tts_text_is_rejected(self):
        with TestClient(api_server.app) as client:
            response = client.post("/tts", json={"text": ""})

        self.assertEqual(response.status_code, 422)

    def test_index_lists_health_endpoint(self):
        with TestClient(api_server.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        endpoints = response.json()["endpoints"]
        self.assertIn("GET /health", endpoints)
        self.assertIn("POST /voice-clone", endpoints)

    def test_load_dotenv_does_not_override_existing_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            original_root = api_server.ROOT
            original_existing = os.environ.get("DOTENV_EXISTING")
            original_new = os.environ.get("DOTENV_NEW")
            try:
                api_server.ROOT = tmp
                Path(tmp, ".env").write_text(
                    "DOTENV_EXISTING=from_file\nDOTENV_NEW='new value'\n# ignored\n",
                    encoding="utf-8",
                )
                os.environ["DOTENV_EXISTING"] = "from_env"
                os.environ.pop("DOTENV_NEW", None)

                api_server.load_dotenv()

                self.assertEqual(os.environ["DOTENV_EXISTING"], "from_env")
                self.assertEqual(os.environ["DOTENV_NEW"], "new value")
            finally:
                api_server.ROOT = original_root
                if original_existing is None:
                    os.environ.pop("DOTENV_EXISTING", None)
                else:
                    os.environ["DOTENV_EXISTING"] = original_existing
                if original_new is None:
                    os.environ.pop("DOTENV_NEW", None)
                else:
                    os.environ["DOTENV_NEW"] = original_new


if __name__ == "__main__":
    unittest.main()
