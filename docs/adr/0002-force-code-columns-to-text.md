# 0002. Force code columns to text, per file

Status: accepted

## Context

DuckDB's CSV reader infers column types. For code columns such as `icd_code`,
`hcpcs_cd`, and `drg_code`, inference can turn a value like `0413` into the number
413, dropping the leading zero and breaking later prefix matching. The obvious fix
is to force those columns to text. But DuckDB's `types=` option errors if it names
a column that is not in the file, and most MIMIC tables contain none of these code
columns.

## Decision

Before loading each file, read its header and force to text only the code columns
that actually appear in that file (`applicable_varchar`). Files with none of them
get no `types=` clause at all.

## Consequences

Codes keep their exact text form where it matters, and the loader does not fall
over on the many tables that lack those columns. The cost is reading one header
line per file, which is negligible. A regression test loads a code with a leading
zero and asserts it survives.
