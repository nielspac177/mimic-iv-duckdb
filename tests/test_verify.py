from mimic_duckdb import load_database, summarize


def test_summarize_counts_present_and_flags_missing(mini_mimic, tmp_path):
    db = tmp_path / "mimic.db"
    load_database(mini_mimic, db, log=lambda _m: None)

    summary = summarize(db)
    # present tables report counts
    assert summary["mimiciv_hosp.diagnoses_icd"] == 3
    assert summary["mimiciv_hosp.patients"] == 2
    assert summary["mimiciv_icu.icustays"] == 1
    # the synthetic tree has no admissions or procedures_icd: reported as missing
    assert summary["mimiciv_hosp.admissions"] is None
    assert summary["mimiciv_hosp.procedures_icd"] is None
