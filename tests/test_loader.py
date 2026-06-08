from pathlib import Path

import duckdb
import pytest

from mimic_duckdb import (
    InvalidIdentifierError,
    applicable_varchar,
    build_load_sql,
    discover_csv_files,
    load_database,
    read_header_columns,
    safe_identifier,
    table_name,
)


def test_applicable_varchar_keeps_only_present_columns():
    # diagnoses_icd has icd_code but not hcpcs_cd / drg_code
    assert applicable_varchar(["subject_id", "icd_code", "icd_version"]) == ["icd_code"]
    assert applicable_varchar(["subject_id", "gender"]) == []


def test_build_load_sql_omits_types_when_no_forced_columns():
    sql = build_load_sql("mimiciv_hosp", "patients", Path("/x/patients.csv.gz"), force_varchar=[])
    assert "types=" not in sql
    assert "read_csv_auto" in sql


def test_read_header_columns(mini_mimic):
    cols = read_header_columns(mini_mimic / "hosp" / "diagnoses_icd.csv.gz")
    assert cols == ["subject_id", "hadm_id", "seq_num", "icd_code", "icd_version"]


def test_safe_identifier_accepts_plain_names():
    assert safe_identifier("diagnoses_icd") == "diagnoses_icd"
    assert safe_identifier("mimiciv_hosp") == "mimiciv_hosp"


def test_safe_identifier_rejects_injection():
    for bad in ("diagnoses; DROP TABLE patients", "a-b", "1table", "", "x y"):
        with pytest.raises(InvalidIdentifierError):
            safe_identifier(bad)


def test_table_name_strips_csv_gz():
    assert table_name(Path("/data/hosp/diagnoses_icd.csv.gz")) == "diagnoses_icd"


def test_discover_csv_files_sorted_and_skips_appledouble(mini_mimic):
    files = discover_csv_files(mini_mimic, "hosp")
    names = [f.name for f in files]
    assert names == ["diagnoses_icd.csv.gz", "patients.csv.gz"]  # sorted, no ._ sidecar
    assert discover_csv_files(mini_mimic, "no_such_module") == []


def test_build_load_sql_forces_code_columns_to_varchar():
    sql = build_load_sql("mimiciv_hosp", "diagnoses_icd", Path("/x/diagnoses_icd.csv.gz"))
    assert "mimiciv_hosp.diagnoses_icd" in sql
    assert "'icd_code': 'VARCHAR'" in sql
    assert "compression='gzip'" in sql


def test_build_load_sql_rejects_bad_table_name():
    with pytest.raises(InvalidIdentifierError):
        build_load_sql("mimiciv_hosp", "bad; DROP TABLE x", Path("/x/y.csv.gz"))


def test_load_database_builds_queryable_db(mini_mimic, tmp_path):
    counts = load_database(mini_mimic, tmp_path / "out" / "mimic.db", log=lambda _m: None)
    assert counts["mimiciv_hosp.diagnoses_icd"] == 3
    assert counts["mimiciv_hosp.patients"] == 2
    assert counts["mimiciv_icu.icustays"] == 1

    con = duckdb.connect(str(tmp_path / "out" / "mimic.db"), read_only=True)
    try:
        n = con.execute("SELECT count(*) FROM mimiciv_hosp.patients").fetchone()[0]
        assert n == 2
    finally:
        con.close()


def test_load_database_preserves_leading_zero_icd_code(mini_mimic, tmp_path):
    load_database(mini_mimic, tmp_path / "m.db", log=lambda _m: None)
    con = duckdb.connect(str(tmp_path / "m.db"), read_only=True)
    try:
        codes = {r[0] for r in con.execute(
            "SELECT icd_code FROM mimiciv_hosp.diagnoses_icd").fetchall()}
        assert "0413" in codes  # kept as text, leading zero intact
    finally:
        con.close()
