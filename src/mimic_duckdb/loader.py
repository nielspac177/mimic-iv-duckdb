"""Load MIMIC-IV CSV files into a DuckDB database.

The public surface is small: :func:`load_database` does the whole build, and the
helper functions it is built from (:func:`discover_csv_files`,
:func:`table_name`, :func:`safe_identifier`, :func:`build_load_sql`) are exposed
so they can be tested directly without a real database.
"""
from __future__ import annotations

import gzip
import re
import time
from pathlib import Path
from typing import Callable, Iterable

import duckdb

__all__ = [
    "MODULES",
    "FORCE_VARCHAR",
    "InvalidIdentifierError",
    "safe_identifier",
    "table_name",
    "discover_csv_files",
    "read_header_columns",
    "applicable_varchar",
    "build_load_sql",
    "load_database",
]

# MIMIC-IV module folder -> DuckDB schema, matching the official build's names.
MODULES: dict[str, str] = {"hosp": "mimiciv_hosp", "icu": "mimiciv_icu"}

# Columns kept as text so leading zeros and alphanumeric codes survive.
FORCE_VARCHAR: tuple[str, ...] = ("icd_code", "hcpcs_cd", "drg_code")

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class InvalidIdentifierError(ValueError):
    """Raised when a schema or table name is not a safe SQL identifier."""


def safe_identifier(name: str) -> str:
    """Return *name* if it is a plain SQL identifier, else raise.

    Table names are derived from file names on disk, so validating them closes
    an injection path before any name is interpolated into a SQL statement.
    """
    if not _IDENTIFIER.match(name):
        raise InvalidIdentifierError(f"unsafe SQL identifier: {name!r}")
    return name


def table_name(path: Path) -> str:
    """Map a CSV file path to its table name (``diagnoses_icd.csv.gz`` -> ``diagnoses_icd``)."""
    return path.name[: -len(".csv.gz")] if path.name.endswith(".csv.gz") else path.stem


def discover_csv_files(root: Path, module: str) -> list[Path]:
    """Return the ``*.csv.gz`` files in ``root/module``, sorted, skipping AppleDouble files."""
    mod_dir = Path(root) / module
    if not mod_dir.is_dir():
        return []
    return sorted(p for p in mod_dir.glob("*.csv.gz") if not p.name.startswith("._"))


def read_header_columns(path: Path) -> list[str]:
    """Return the column names from the first line of a gzipped CSV."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        header = f.readline().strip()
    return [c.strip() for c in header.split(",")]


def applicable_varchar(columns: Iterable[str],
                       force_varchar: Iterable[str] = FORCE_VARCHAR) -> list[str]:
    """The forced-VARCHAR columns that actually exist in this file.

    DuckDB's ``types=`` errors on a named column that is absent, so each file is
    only told about the code columns it really has.
    """
    cols = set(columns)
    return [c for c in force_varchar if c in cols]


def build_load_sql(schema: str, table: str, path: Path,
                   force_varchar: Iterable[str] = FORCE_VARCHAR) -> str:
    """Build the ``CREATE TABLE ... AS SELECT ... read_csv_auto`` statement for one file.

    ``force_varchar`` should already be the columns present in the file (see
    :func:`applicable_varchar`); pass an empty iterable to force nothing.
    """
    safe_identifier(schema)
    safe_identifier(table)
    forced = list(force_varchar)
    types_clause = ""
    if forced:
        pairs = ", ".join("'%s': 'VARCHAR'" % c for c in forced)
        types_clause = "types={%s}, " % pairs
    return (
        f"CREATE OR REPLACE TABLE {schema}.{table} AS "
        f"SELECT * FROM read_csv_auto('{Path(path).as_posix()}', "
        f"compression='gzip', sample_size=-1, {types_clause}"
        f"union_by_name=true, ignore_errors=false)"
    )


def load_database(root: Path, out_db: Path, modules: dict[str, str] = MODULES,
                  connect: Callable[[str], "duckdb.DuckDBPyConnection"] = duckdb.connect,
                  log: Callable[[str], None] = print) -> dict[str, int]:
    """Build a DuckDB database from a MIMIC-IV tree and return ``{schema.table: rows}``.

    ``connect`` is injectable so tests can pass an in-memory connection.
    """
    root, out_db = Path(root), Path(out_db)
    out_db.parent.mkdir(parents=True, exist_ok=True)
    con = connect(str(out_db))
    counts: dict[str, int] = {}
    try:
        for module, schema in modules.items():
            files = discover_csv_files(root, module)
            if not files:
                continue
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {safe_identifier(schema)}")
            for f in files:
                table = table_name(f)
                start = time.time()
                forced = applicable_varchar(read_header_columns(f))
                con.execute(build_load_sql(schema, table, f, force_varchar=forced))
                n = con.execute(f"SELECT count(*) FROM {schema}.{table}").fetchone()[0]
                counts[f"{schema}.{table}"] = n
                log(f"  {schema}.{table:<22} {n:>12,} rows   ({time.time() - start:.1f}s)")
    finally:
        con.close()
    return counts
