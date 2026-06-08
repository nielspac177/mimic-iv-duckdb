#!/usr/bin/env python3
"""Thin entry point: build a DuckDB database from MIMIC-IV v3.1.

The implementation lives in the ``mimic_duckdb`` package; this shim lets you run
the build without installing the package:

    python build_mimic_duckdb.py /path/to/mimiciv/3.1 /path/to/output/mimic4.db

It redistributes no data. Obtain MIMIC-IV v3.1 from PhysioNet under its
credentialed data use agreement: https://physionet.org/content/mimiciv/3.1/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from mimic_duckdb.cli import build_main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(build_main())
