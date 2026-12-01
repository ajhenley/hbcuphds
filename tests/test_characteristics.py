import numpy as np
import pandas as pd
import pytest

from pipeline.characteristics import build_characteristic_parts, characteristics_for


def write(folder, name, df):
    folder.mkdir(parents=True, exist_ok=True)
    df.to_csv(folder / name, index=False)


@pytest.fixture
def raw(tmp_path):
    ip, hd = tmp_path / "ipeds", tmp_path / "herd"
    write(ip, "ic2010_rv.csv", pd.DataFrame({"UNITID": [1, 2], "APPLCN": [1000, 400], "ADMSSN": [250, 300]}))
    write(ip, "ef2010a_rv.csv", pd.DataFrame({"UNITID": [1, 1, 2], "EFALEVEL": [2, 12, 2],
                                              "EFTOTLT": [5000, 900, 1000], "EFBKAAT": [500, 50, 900]}))
    write(ip, "sfa0910_rv.csv", pd.DataFrame({"UNITID": [1, 2], "UPGRNTN": [1000, 600], "UPGRNTP": [20, 60]}))
    write(ip, "f0910_f1a_rv.csv", pd.DataFrame({"UNITID": [1, 4], "F1C011": [60_000_000, 9_000_000],
                                                 "F1H02": ["", 4_000_000]}))
    write(ip, "f0910_f2_rv.csv", pd.DataFrame({"UNITID": [2], "F2E011": [10_000_000], "F2H02": [50_000_000]}))
    write(ip, "efia2010_rv.csv", pd.DataFrame({"UNITID": [1, 2, 3, 4], "FTEUG": [5000, 1000, 2000, 800],
                                               "FTEGD": [1000, 0, 0, 0]}))
    # unit 1 is a finance parent covering itself and child 3; unit 4 is a partial child of some other parent
    write(ip, "flags2010.csv", pd.DataFrame({"UNITID": [1, 2, 3, 4], "PRCH_F": [1, -2, 2, 3],
                                             "IDX_F": [1, -2, 1, 99]}))
    write(hd, "herd2010.csv", pd.DataFrame({"inst_id": ["000001", "000001", "000002", "008802"],
                                            "ipeds_unitid": [1, 1, 2, None],
                                            "questionnaire_no": ["01.g", "01.a", "01.g", "01.g"],
                                            "data": [90_000, 50_000, 2_000, 755_194]}))
    return tmp_path


def test_parts_per_unitid(raw):
    p = build_characteristic_parts({1, 2}, raw).set_index("unitid")
    assert p.loc[1, ["applicants", "admits", "ug_total", "ug_black"]].tolist() == [1000, 250, 5000, 500]
    assert p.loc[1, "pell_n"] == 1000 and p.loc[1, "pell_base"] == pytest.approx(5000)
    assert p.loc[1, "instr_spend"] == 60_000_000 and np.isnan(p.loc[1, "endowment"])
    assert p.loc[2, "endowment"] == 50_000_000 and p.loc[1, "fte"] == 6000
    assert p.loc[1, "rd_total_k"] == 90_000


def test_herd_rows_missing_unitid_use_fix_map(raw):
    # HERD 2010 lists Ohio State (inst_id 8802) with no IPEDS unitid; the fix map assigns 204796
    p = build_characteristic_parts({1, 204796}, raw).set_index("unitid")
    assert p.loc[204796, "rd_total_k"] == 755_194


def test_finance_parent_uses_fte_of_all_covered_units(raw):
    parts = build_characteristic_parts({1, 2}, raw).set_index("unitid")
    assert parts.loc[1, "fte_finance"] == 6000 + 2000
    assert parts.loc[2, "fte_finance"] == 1000


def test_finance_child_has_no_finance(raw):
    p = build_characteristic_parts({3, 4}, raw).set_index("unitid")
    assert p[["instr_spend", "endowment"]].isna().all().all()


def test_rates_single_campus(raw):
    parts = build_characteristic_parts({1, 2}, raw)
    xw = pd.DataFrame({"nsf_name": ["A", "B"], "unitid": pd.array([1, 2], dtype="Int64"), "combined": False})
    c = characteristics_for(xw, parts).set_index("nsf_name")
    assert c.loc["A", "admit_rate"] == pytest.approx(0.25)
    assert c.loc["A", "black_share_ug"] == pytest.approx(0.10)
    assert c.loc["A", "pell_share"] == pytest.approx(0.20)
    assert c.loc["A", "instr_spend_per_fte"] == pytest.approx(60_000_000 / 8000)
    assert np.isnan(c.loc["A", "endowment_per_fte"])
    assert c.loc["B", "endowment_per_fte"] == pytest.approx(50_000)


def test_combined_campus_sums_before_rates(raw):
    parts = build_characteristic_parts({1, 2}, raw)
    xw = pd.DataFrame({"nsf_name": ["AB", "AB"], "unitid": pd.array([1, 2], dtype="Int64"), "combined": True})
    c = characteristics_for(xw, parts).iloc[0]
    assert c.admit_rate == pytest.approx(550 / 1400)
    assert c.black_share_ug == pytest.approx(1400 / 6000)
    assert c.rd_total_k == 92_000


def test_unmatched_school_all_nan(raw):
    parts = build_characteristic_parts({1, 2}, raw)
    xw = pd.DataFrame({"nsf_name": ["Z"], "unitid": pd.array([None], dtype="Int64"), "combined": False})
    c = characteristics_for(xw, parts).iloc[0]
    assert c.nsf_name == "Z" and np.isnan(c.admit_rate) and np.isnan(c.rd_total_k)
