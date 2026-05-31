import importlib
import pathlib
import unittest


try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.9 fallback
    import tomli as tomllib


class ProjectConfigTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = tomllib.loads(pathlib.Path("pyproject.toml").read_text(encoding="utf-8"))

    def test_console_script_targets_exist(self):
        scripts = self.config["project"]["scripts"]
        expected = {
            "qwen-tts-demo",
            "qwen-tts-api",
            "qwen-tts-workflow",
            "qwen-tts-check",
            "qwen-tts-api-check",
            "qwen-tts-env-check",
        }
        self.assertTrue(expected.issubset(scripts))

        lightweight_scripts = [
            scripts["qwen-tts-api"],
            scripts["qwen-tts-workflow"],
            scripts["qwen-tts-check"],
            scripts["qwen-tts-api-check"],
            scripts["qwen-tts-env-check"],
        ]
        for target in lightweight_scripts:
            module_name, function_name = target.split(":", 1)
            module = importlib.import_module(module_name)
            self.assertTrue(callable(getattr(module, function_name)))

    def test_root_application_modules_are_packaged(self):
        py_modules = set(self.config["tool"]["setuptools"]["py-modules"])
        for module_name in ["api_server", "workflow_app", "dev_check", "test_api_client", "test_installation"]:
            self.assertIn(module_name, py_modules)


if __name__ == "__main__":
    unittest.main()
