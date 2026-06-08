# Architecture

The package does one thing: turn the MIMIC-IV CSV release into a queryable
DuckDB database, with a small set of pure functions that can be tested without a
real database.

## Build flow

```mermaid
flowchart TD
    DL["MIMIC-IV v3.1 download<br/>(PhysioNet, credentialed)"] --> TREE["hosp/*.csv.gz<br/>icu/*.csv.gz"]
    TREE --> DISC["discover_csv_files(root, module)<br/>sorted, skips ._ sidecars"]
    DISC --> LOOP{{"for each file"}}
    LOOP --> HEAD["read_header_columns(file)"]
    HEAD --> APP["applicable_varchar(columns)<br/>keep only code columns present"]
    APP --> SQL["build_load_sql(schema, table, file)<br/>safe_identifier guards the names"]
    SQL --> RUN["read_csv_auto -> CREATE TABLE<br/>mimiciv_hosp.* / mimiciv_icu.*"]
    RUN --> LOOP
    LOOP --> DB[("mimic4.db")]
    DB --> VER["summarize(db)<br/>row counts for core tables"]
```

## Modules

- `mimic_duckdb.loader`: discovery, identifier validation, per-file column
  handling, SQL construction, and `load_database`, the one call that runs the
  whole build.
- `mimic_duckdb.verify`: `summarize`, which reports row counts for the core
  tables so you can confirm a build looks right.
- `mimic_duckdb.cli`: argparse entry points behind the `mimic-duckdb-build` and
  `mimic-duckdb-verify` commands (and the thin `build_mimic_duckdb.py` /
  `verify_build.py` shims).

## Why it is shaped this way

The build is split into small pure functions (`table_name`, `safe_identifier`,
`read_header_columns`, `applicable_varchar`, `build_load_sql`) so the parts that
carry the logic can be tested directly on synthetic input, with no credentialed
data. `load_database` accepts an injectable `connect` callable so a test can run
it against a throwaway database. The tests build a tiny synthetic MIMIC tree and
exercise the real path end to end, which is how the continuous-integration job
stays green without any real MIMIC data.
