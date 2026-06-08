"""Shared fixtures: a tiny synthetic MIMIC-IV tree so tests need no real data."""
from __future__ import annotations

import gzip
from pathlib import Path

import pytest


def _write_gz(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write(text)


@pytest.fixture
def mini_mimic(tmp_path: Path) -> Path:
    """A minimal MIMIC-IV-shaped tree with a few rows per table. Returns the root."""
    root = tmp_path / "mimiciv" / "3.1"
    # icd_code includes a leading zero to test that it is preserved as text.
    _write_gz(root / "hosp" / "diagnoses_icd.csv.gz",
              "subject_id,hadm_id,seq_num,icd_code,icd_version\n"
              "1,10,1,G40909,10\n"
              "1,10,2,0413,9\n"
              "2,20,1,F329,10\n")
    _write_gz(root / "hosp" / "patients.csv.gz",
              "subject_id,gender,anchor_age\n1,F,40\n2,M,55\n")
    _write_gz(root / "icu" / "icustays.csv.gz",
              "subject_id,stay_id,los\n1,100,2.5\n")
    # an AppleDouble sidecar that must be ignored
    (root / "hosp" / "._diagnoses_icd.csv.gz").write_bytes(b"junk")
    return root
