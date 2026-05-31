"""Minimal CustomVoice smoke test.

This script loads a model and writes one wav file. For a broader environment
check, use `python test_installation.py --with-model`.
"""

from __future__ import annotations

from example_custom_voice import main


if __name__ == "__main__":
    raise SystemExit(main())
