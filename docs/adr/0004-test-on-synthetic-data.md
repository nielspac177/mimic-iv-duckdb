# 0004. Test the build on synthetic data, not real MIMIC

Status: accepted

## Context

MIMIC-IV is credentialed and cannot be redistributed, so the test suite and the
continuous-integration job cannot ship any real data. But a loader that is only
tested on data nobody else can see is not really tested in the open.

## Decision

The tests build a tiny synthetic MIMIC-shaped tree on the fly (a few rows of
`diagnoses_icd`, `patients`, and `icustays`, including a leading-zero code and an
AppleDouble sidecar to ignore) and run the real build against it. Pure functions
are tested directly, and `load_database` runs end to end into a throwaway
database.

## Consequences

CI runs the genuine code path with no credentialed data, so the build is verified
on every push. The synthetic fixture also documents, in executable form, the file
shape the loader expects. The trade-off is that the tests cannot catch issues
specific to the real data's scale or quirks; `summarize` on a real build is the
check for those.
