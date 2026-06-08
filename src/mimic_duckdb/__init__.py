"""Build and verify a DuckDB database from the MIMIC-IV v3.1 release.

Code only. This package redistributes no patient data; MIMIC-IV is obtained from
PhysioNet under its credentialed data use agreement.
"""
from __future__ import annotations

from .loader import (
    FORCE_VARCHAR,
    MODULES,
    InvalidIdentifierError,
    applicable_varchar,
    build_load_sql,
    discover_csv_files,
    load_database,
    read_header_columns,
    safe_identifier,
    table_name,
)
from .verify import DEFAULT_EXPECTED, list_tables, summarize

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
    "DEFAULT_EXPECTED",
    "list_tables",
    "summarize",
]

__version__ = "0.1.0"
