# 0001. Use the official schema names

Status: accepted

## Context

The MIT-LCP `mimic-code` DuckDB loader places hospital tables in a `mimiciv_hosp`
schema and ICU tables in `mimiciv_icu`. Analyses written against MIMIC-IV expect
those schema-qualified names. A loader that invented its own names would force
every downstream query to be rewritten.

## Decision

This loader uses the same schema names: `hosp/` files go into `mimiciv_hosp` and
`icu/` files into `mimiciv_icu`, with table names taken verbatim from the file
names.

## Consequences

A database built here is a drop-in match for one built by the official loader, so
queries and concept definitions written for MIMIC-IV work unchanged. The mapping
from folder to schema lives in one constant (`MODULES`), so adding a module later
is a one-line change.
