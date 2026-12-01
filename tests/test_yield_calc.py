import numpy as np
import pandas as pd
import pytest

from pipeline.yield_calc import compute_iyr, validate

YEARS = range(2001, 2012)


def counts(*pairs):
    return pd.DataFrame(pairs, columns=["nsf_name", "count"])


def xw(*pairs, combined=False):
    return pd.DataFrame({"nsf_name": [p[0] for p in pairs],
                         "unitid": pd.array([p[1] for p in pairs], dtype="Int64"),
                         "combined": combined})


def ba(spec: dict):
    rows = [(u, 2001 + i, v) for u, vals in spec.items() for i, v in enumerate(vals)]
    return pd.DataFrame(rows, columns=["unitid", "year", "black_ba"])


def test_iyr_formula():
    out = compute_iyr(counts(("A", 50)), xw(("A", 1)), ba({1: [100] * 11}))
    r = out.iloc[0]
    assert r.iyr_computed == pytest.approx(50 / 1100 * 100)
    assert (r.black_ba_2001_11, r.years_present, r.flag) == (1100, 11, "")


def test_unmatched_school_has_nan_iyr_and_reason():
    out = compute_iyr(counts(("A", 50)), xw(("A", None)), ba({}))
    assert np.isnan(out.iyr_computed.iloc[0]) and "no_ipeds_match" in out.flag.iloc[0]


def test_matched_unitid_without_ipeds_rows_is_no_match():
    out = compute_iyr(counts(("A", 50)), xw(("A", 7)), ba({1: [100] * 11}))
    assert np.isnan(out.iyr_computed.iloc[0]) and "no_ipeds_match" in out.flag.iloc[0]


def test_school_missing_from_crosswalk_is_no_match():
    out = compute_iyr(counts(("A", 50), ("B", 30)), xw(("A", 1)), ba({1: [100] * 11}))
    assert len(out) == 2 and "no_ipeds_match" in out.set_index("nsf_name").flag["B"]


def test_missing_year_flags_incomplete():
    out = compute_iyr(counts(("A", 50)), xw(("A", 1)), ba({1: [100] * 10}))
    assert out.years_present.iloc[0] == 10 and "incomplete_years" in out.flag.iloc[0]


def test_combined_campus_sums_unitids():
    out = compute_iyr(counts(("A", 60)), xw(("A", 1), ("A", 2), combined=True),
                      ba({1: [50] * 11, 2: [50] * 11}))
    assert out.black_ba_2001_11.iloc[0] == 1100 and "combined_campus" in out.flag.iloc[0]


def test_validate_flags_outside_tolerance():
    per, s = validate(pd.DataFrame({"nsf_name": ["A", "B"], "iyr_computed": [5.0, 6.0]}),
                      pd.DataFrame({"nsf_name": ["A", "B"], "iyr_published": [5.1, 7.0]}), tol=0.2)
    assert (s["n"], s["n_within"], s["tol"]) == (2, 1, 0.2)
    assert per.set_index("nsf_name").within_tol.to_dict() == {"A": True, "B": False}
