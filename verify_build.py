#!/usr/bin/env python3
"""
Sanity-check a DuckDB database built from MIMIC-IV v3.1.

Lists the tables in each schema and prints row counts for a few core tables, so
you can confirm the build looks right before relying on it.

Usage:
    python verify_build.py /path/to/output/mimic4.db
"""
import sys

import duckdb

EXPECTED = [
    "mimiciv_hosp.patients",
    "mimiciv_hosp.admissions",
    "mimiciv_hosp.diagnoses_icd",
    "mimiciv_hosp.procedures_icd",
    "mimiciv_icu.icustays",
]


def main() -> int:
    if len(sys.argv) < 2:
        sys.exit("Usage: python verify_build.py /path/to/mimic4.db")
    con = duckdb.connect(sys.argv[1], read_only=True)

    tables = con.execute(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_schema IN ('mimiciv_hosp','mimiciv_icu') ORDER BY 1, 2"
    ).fetchall()
    print(f"{len(tables)} tables across mimiciv_hosp / mimiciv_icu\n")

    for qualified in EXPECTED:
        try:
            n = con.execute(f"SELECT count(*) FROM {qualified}").fetchone()[0]
            print(f"  {qualified:<32} {n:>14,} rows")
        except duckdb.Error:
            print(f"  {qualified:<32} MISSING")

    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
