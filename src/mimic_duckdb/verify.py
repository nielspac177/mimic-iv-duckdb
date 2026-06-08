"""Sanity-check a DuckDB database built from MIMIC-IV."""
from __future__ import annotations

from pathlib import Path

import duckdb

__all__ = ["DEFAULT_EXPECTED", "list_tables", "summarize"]

DEFAULT_EXPECTED: tuple[str, ...] = (
    "mimiciv_hosp.patients",
    "mimiciv_hosp.admissions",
    "mimiciv_hosp.diagnoses_icd",
    "mimiciv_hosp.procedures_icd",
    "mimiciv_icu.icustays",
)


def list_tables(con: "duckdb.DuckDBPyConnection") -> list[str]:
    """Return ``schema.table`` for every table in the mimiciv schemas, sorted."""
    rows = con.execute(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_schema IN ('mimiciv_hosp','mimiciv_icu') ORDER BY 1, 2"
    ).fetchall()
    return [f"{s}.{t}" for s, t in rows]


def summarize(db_path: Path, expected: tuple[str, ...] = DEFAULT_EXPECTED) -> dict[str, int | None]:
    """Return row counts for the expected core tables (``None`` if a table is missing)."""
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        present = set(list_tables(con))
        out: dict[str, int | None] = {}
        for qualified in expected:
            if qualified in present:
                out[qualified] = con.execute(f"SELECT count(*) FROM {qualified}").fetchone()[0]
            else:
                out[qualified] = None
        return out
    finally:
        con.close()
