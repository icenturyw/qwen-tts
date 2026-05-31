"""Compatibility wrapper for the model smoke test.

Prefer running:

    python test_installation.py --with-model
"""

from __future__ import annotations

from test_installation import run_model_smoke_test


if __name__ == "__main__":
    raise SystemExit(0 if run_model_smoke_test() else 1)
