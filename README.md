# Building a DuckDB database from MIMIC-IV v3.1

This repository documents how to load the raw MIMIC-IV v3.1 release into a single
DuckDB database file, so that downstream analyses can query it with fast local
SQL. It is the data-preparation step behind the epilepsy psychiatric-comorbidity
study, kept here as a standalone, reproducible component.

It contains no patient data. MIMIC-IV is credentialed PhysioNet data, and its
data use agreement does not permit redistribution. You obtain it yourself from
https://physionet.org/content/mimiciv/3.1/ and run this code against your own
copy.

## What you get

A DuckDB file (for example `mimic4.db`) with two schemas matching the official
naming:

- `mimiciv_hosp`: `patients`, `admissions`, `diagnoses_icd`, `procedures_icd`,
  `labevents`, and the rest of the hospital module.
- `mimiciv_icu`: `icustays`, `chartevents`, and the other ICU tables.

## Prerequisites

- MIMIC-IV v3.1 downloaded from PhysioNet, with its `hosp/` and `icu/` folders of
  `.csv.gz` files intact.
- DuckDB. For the Python loader: `pip install -r requirements.txt`. For the
  official loader: the DuckDB CLI (`brew install duckdb` on macOS, or download
  from https://duckdb.org).

## Two ways to build it

### Option A: the official MIT-LCP loader (recommended, what this project used)

The MIMIC maintainers ship a DuckDB loader in the
[mimic-code](https://github.com/MIT-LCP/mimic-code) repository at
`mimic-iv/buildmimic/duckdb`. It copies the schema, adjusts a few constraints for
DuckDB, and issues `COPY` commands for every file in `hosp/` and `icu/`.

```sh
git clone https://github.com/MIT-LCP/mimic-code.git
cd mimic-code/mimic-iv/buildmimic/duckdb
chmod +x import_duckdb.sh
./import_duckdb.sh /path/to/mimiciv/3.1 /path/to/output/mimic4.db
```

Wait for `Successfully finished loading data into ...` before exiting.

### Option B: the self-contained Python loader in this repo

If you prefer a single script with no extra clone, `build_mimic_duckdb.py` loads
every `*.csv.gz` in `hosp/` and `icu/` into the same `mimiciv_hosp` /
`mimiciv_icu` schemas using DuckDB's CSV reader.

```sh
pip install -r requirements.txt
python build_mimic_duckdb.py /path/to/mimiciv/3.1 /path/to/output/mimic4.db
```

It forces a few code columns (`icd_code`, `hcpcs_cd`, `drg_code`) to text so
leading zeros and alphanumeric codes survive, and scans each file fully for
accurate type inference. Large tables such as `labevents` and `chartevents` take
a few minutes.

## Validate the build

```sh
python verify_build.py /path/to/output/mimic4.db
```

This prints the tables and a few expected row counts (for example
`mimiciv_hosp.patients` and `mimiciv_hosp.diagnoses_icd`). You can also poke at it
directly:

```sh
duckdb /path/to/output/mimic4.db
```
```sql
PRAGMA show_tables;
SELECT count(*) FROM mimiciv_hosp.diagnoses_icd;
```

## Using it from Python

```python
import duckdb
con = duckdb.connect("/path/to/output/mimic4.db")
con.sql("SELECT count(*) FROM mimiciv_hosp.patients").df()
```

## How this connects to the study

The epilepsy psychiatric-comorbidity analysis
([epilepsy-psych-comorbidity](https://github.com/nielspac177/epilepsy-psych-comorbidity))
builds its cohort from the `mimiciv_hosp` tables produced here. That repository's
Triple65 verification reads `diagnoses_icd.csv.gz` directly, so it does not strictly
require the database, but the cohort construction and the rest of the pipeline use
the DuckDB built by these steps.

## Author

Niels Pacheco-Barrios. Code released under the [MIT License](LICENSE). The MIMIC
data and the MIT-LCP `mimic-code` loader are the work of their respective authors
and are not redistributed here.
