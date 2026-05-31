"""Run lightweight project checks for local development."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent

PYTHON_FILES = [
    "api_server.py",
    "workflow_app.py",
    "webui_v2.py",
    "check_workflow_app.py",
    "test_api_client.py",
    "test_api_server_light.py",
    "test_workflow_utils.py",
    "test_project_config.py",
    "test_installation.py",
    "example_custom_voice.py",
    "example_voice_design.py",
    "example_voice_clone.py",
    "quick_test.py",
    "test_simple.py",
]

PEP604_PATTERN = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?:\[[^\n#]*\])?\s*\|\s*(?:None|[A-Za-z_][A-Za-z0-9_]*)")


def run_step(name: str, command: list[str], *, env: dict[str, str] | None = None) -> bool:
    print("\n" + "=" * 72)
    print(name)
    print("=" * 72)
    print(" ".join(command))
    result = subprocess.run(command, cwd=ROOT, env=env)
    if result.returncode == 0:
        print(f"[OK] {name}")
        return True
    print(f"[FAIL] {name} exited with {result.returncode}")
    return False


def check_annotation_compatibility() -> bool:
    print("\n" + "=" * 72)
    print("Python 3.9 annotation compatibility")
    print("=" * 72)
    failures: list[str] = []
    for filename in PYTHON_FILES:
        path = ROOT / filename
        if not path.exists():
            failures.append(f"{filename}: file is missing")
            continue
        text = path.read_text(encoding="utf-8-sig")
        if PEP604_PATTERN.search(text) and "from __future__ import annotations" not in text.splitlines()[:5]:
            failures.append(f"{filename}: uses PEP 604 annotations without future annotations")
    if failures:
        for failure in failures:
            print(f"[FAIL] {failure}")
        return False
    print("[OK] annotation compatibility")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-env", action="store_true", help="skip test_installation.py")
    parser.add_argument("--with-api", action="store_true", help="also check a running local API with test_api_client.py")
    parser.add_argument("--with-workflow", action="store_true", help="also run check_workflow_app.py")
    args = parser.parse_args()

    env = os.environ.copy()
    env.setdefault("QWEN_TTS_SKIP_STARTUP_LOAD", "1")
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")

    checks = [
        check_annotation_compatibility(),
        run_step("Python compile", [sys.executable, "-m", "py_compile", *PYTHON_FILES], env=env),
        run_step("API light unit tests", [sys.executable, "-m", "unittest", "test_api_server_light.py"], env=env),
        run_step("Workflow utility unit tests", [sys.executable, "-m", "unittest", "test_workflow_utils.py"], env=env),
        run_step("Project config unit tests", [sys.executable, "-m", "unittest", "test_project_config.py"], env=env),
    ]

    if not args.skip_env:
        checks.append(run_step("Environment check", [sys.executable, "test_installation.py"], env=env))

    if args.with_api:
        checks.append(run_step("Running API check", [sys.executable, "test_api_client.py"], env=env))

    if args.with_workflow:
        checks.append(run_step("Workflow dependency check", [sys.executable, "check_workflow_app.py"], env=env))

    if all(checks):
        print("\nAll selected checks passed.")
        return 0

    print("\nOne or more checks failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
