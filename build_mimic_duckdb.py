#!/usr/bin/env python3
"""
Build a DuckDB database from the raw MIMIC-IV v3.1 CSV files.

This is a small, self-contained alternative to the official MIT-LCP loader
(mimic-code/mimic-iv/buildmimic/duckdb). It loads every CSV in the `hosp/` and
`icu/` modules into a DuckDB database, putting hospital tables in a
`mimiciv_hosp` schema and ICU tables in a `mimiciv_icu` schema, matching the
table and schema names used by the official build. Either method produces a
database the downstream analysis can use.

It contains and redistributes no data. You must obtain MIMIC-IV v3.1 yourself
under the PhysioNet credentialed data use agreement:
https://physionet.org/content/mimiciv/3.1/

Usage:
    python build_mimic_duckdb.py /path/to/mimiciv/3.1 /path/to/output/mimic4.db

Or with environment variables:
    export MIMIC_ROOT=/path/to/mimiciv/3.1
    python build_mimic_duckdb.py
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import duckdb

MODULES = {"hosp": "mimiciv_hosp", "icu": "mimiciv_icu"}

# Columns that must stay text so leading zeros and alphanumeric codes survive.
# read_csv_auto guesses well, but these are the ones that matter for analysis.
FORCE_VARCHAR = {"icd_code", "hcpcs_cd", "drg_code"}


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("MIMIC_ROOT", ""))
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(os.environ.get("MIMIC_DB", "mimic4.db"))
    if not root or not root.exists():
        sys.exit("Pass the MIMIC-IV v3.1 root as the first argument, or set MIMIC_ROOT.")

    out.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(out))
    total_start = time.time()

    for module, schema in MODULES.items():
        mod_dir = root / module
        if not mod_dir.exists():
            print(f"skip {module}/ (not found)", file=sys.stderr)
            continue
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        files = sorted(p for p in mod_dir.glob("*.csv.gz") if not p.name.startswith("._"))
        for f in files:
            table = f.name.replace(".csv.gz", "")
            start = time.time()
            # types={} forces specific columns to VARCHAR; sample_size=-1 scans the
            # whole file for accurate type inference on the rest.
            forced = ", ".join(f"'{c}': 'VARCHAR'" for c in FORCE_VARCHAR)
            con.execute(
                f"CREATE OR REPLACE TABLE {schema}.{table} AS "
                f"SELECT * FROM read_csv_auto('{f.as_posix()}', "
                f"compression='gzip', sample_size=-1, types={{{forced}}}, "
                f"union_by_name=true, ignore_errors=false)"
            )
            n = con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchone()[0]
            print(f"  {schema}.{table:<22} {n:>12,} rows   ({time.time()-start:.1f}s)")

    con.close()
    print(f"\nDone. Wrote {out} in {time.time()-total_start:.0f}s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
