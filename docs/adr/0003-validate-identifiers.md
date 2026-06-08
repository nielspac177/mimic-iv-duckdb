# 0003. Validate every SQL identifier before use

Status: accepted

## Context

The loader builds SQL by string interpolation, and the table name comes from a
file name on disk. If a file were named with embedded SQL, that text would land
inside a `CREATE TABLE` statement. The risk is small for a folder of MIMIC files
you downloaded yourself, but string-built SQL with externally-derived names is
exactly the shape of an injection bug.

## Decision

Every schema and table name passes through `safe_identifier`, which accepts only
plain identifiers (`^[A-Za-z_][A-Za-z0-9_]*$`) and raises
`InvalidIdentifierError` otherwise. `build_load_sql` validates both names before
producing any SQL.

## Consequences

A maliciously or accidentally misnamed file fails fast with a clear error instead
of executing unexpected SQL. The check is cheap and central, so there is no way to
build a load statement that skips it. File paths are still interpolated as quoted
string literals; they come from the local download and are not user-supplied at
runtime, which is noted in `SECURITY.md`.
