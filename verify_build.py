#!/usr/bin/env python3
"""Thin entry point: verify a DuckDB database built from MIMIC-IV.

    python verify_build.py /path/to/output/mimic4.db
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from mimic_duckdb.cli import verify_main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(verify_main())
