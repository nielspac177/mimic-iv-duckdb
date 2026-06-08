# Security

## Data

This repository contains code only. It redistributes no MIMIC-IV data. MIMIC-IV
is credentialed PhysioNet data; obtain it yourself under the data use agreement
at https://physionet.org/content/mimiciv/3.1/. The `.gitignore` blocks `*.db`,
`*.csv`, `*.csv.gz`, and the `data/` folder so a built database or source file is
never committed, and the continuous-integration job fails if a data file is ever
tracked.

## SQL identifier handling

Table and schema names are validated with `safe_identifier` before any name is
interpolated into SQL (see `docs/adr/0003-validate-identifiers.md`). Table names
are derived from file names on disk, so this closes the injection path that
string-built SQL would otherwise open. File paths are interpolated as quoted
string literals; they come from your local MIMIC download and are not supplied by
an untrusted party at runtime.

## Reporting

If you find a security issue in this loader, open an issue or contact the author.
There is no patient data here to expose, so the realistic surface is the loader
code itself.
