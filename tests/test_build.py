import json
from pathlib import Path

import numpy as np
import pandas as pd

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def inst():
    return pd.read_csv(PROCESSED / "institutions.csv")


def test_institutions_shape():
    i = inst()
    assert i.nsf_name.is_unique
    assert i.in_table2.sum() >= 50 and i.in_table8.sum() == 50
    h = i[i.nsf_name == "Howard U."].iloc[0]
    assert h["count"] == 403 and h.count_rank == 1 and h.hbcu
    assert np.isnan(h.iyr_published) and 0 < h.iyr_computed < 3.5


def test_no_zero_filled_missing():
    i = inst()
    assert not ((i.iyr_computed == 0) & i.iyr_flag.fillna("").str.contains("no_ipeds_match")).any()
    assert not (i.iyr_computed == 0).any()


def test_table3_only_schools_present_without_counts():
    i = inst()
    t3_only = i[~i.in_table2 & ~i.in_table8]
    assert len(t3_only) >= 1
    assert t3_only["count"].isna().all() and t3_only.iyr_computed.isna().all()


def test_characteristics_attached():
    i = inst().set_index("nsf_name")
    assert 0 < i.loc["Howard U.", "admit_rate"] < 1
    assert 0.5 < i.loc["Howard U.", "black_share_ug"] <= 1
    assert i.loc["Massachusetts Institute of Technology", "rd_total_k"] > 500_000


def test_fields_and_validation_files():
    f = pd.read_csv(PROCESSED / "fields.csv")
    assert {"field", "nsf_name", "rank", "count", "hbcu", "is_stem"} <= set(f.columns)
    assert f[f.field == "Engineering"].is_stem.all() and not f[f.field == "Education"].is_stem.any()
    v = pd.read_csv(PROCESSED / "validation.csv")
    assert len(v) == 50 and v.within_tol.all()


def test_national_json():
    n = json.loads((PROCESSED / "national.json").read_text())
    assert n["basis"] == "table1" and n["us_total"] == 21851 and n["hbcu_share"] == 0.257
    assert n["totals"]["all"] == 24689
    assert n["validation"]["n"] == 50 and n["validation"]["n_within"] == 50
    assert "build_date" in n
