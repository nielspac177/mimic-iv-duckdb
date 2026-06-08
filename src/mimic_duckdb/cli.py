"""Command-line entry points for building and verifying the database."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .loader import load_database
from .verify import summarize

__all__ = ["build_main", "verify_main"]


def build_main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Build a DuckDB database from MIMIC-IV v3.1 CSVs.")
    p.add_argument("root", nargs="?", default=os.environ.get("MIMIC_ROOT"),
                   help="MIMIC-IV v3.1 root (the folder containing hosp/ and icu/).")
    p.add_argument("out", nargs="?", default=os.environ.get("MIMIC_DB", "mimic4.db"),
                   help="Output DuckDB file path (default: mimic4.db).")
    args = p.parse_args(argv)
    if not args.root or not Path(args.root).exists():
        p.error("pass the MIMIC-IV root as the first argument, or set MIMIC_ROOT")
    counts = load_database(Path(args.root), Path(args.out))
    print(f"\nDone. Wrote {args.out} with {len(counts)} tables.")
    return 0


def verify_main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Verify a DuckDB database built from MIMIC-IV.")
    p.add_argument("db", help="Path to the built DuckDB file.")
    args = p.parse_args(argv)
    summary = summarize(Path(args.db))
    n_tables = sum(1 for v in summary.values() if v is not None)
    print(f"{n_tables}/{len(summary)} expected core tables present\n")
    for table, n in summary.items():
        print(f"  {table:<32} {'MISSING' if n is None else f'{n:>14,} rows'}")
    return 0 if all(v is not None for v in summary.values()) else 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(build_main())
