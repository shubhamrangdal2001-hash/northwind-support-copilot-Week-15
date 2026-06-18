#!/usr/bin/env python3
"""Compatibility entrypoint for regenerating the spike corpus.

The canonical corpus generator lives at the repository root so it can be run
from either the root or the spike directory.
"""
from __future__ import annotations

import runpy
from pathlib import Path


ROOT_BUILDER = Path(__file__).resolve().parents[1] / "build_corpus.py"


if __name__ == "__main__":
    runpy.run_path(str(ROOT_BUILDER), run_name="__main__")
