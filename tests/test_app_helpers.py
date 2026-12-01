from pathlib import Path

import numpy as np
import pandas as pd

from app_helpers import (
    TRUNCATION_NOTE, fig_count_vs_yield, fig_field_top10, fig_rank_shift, fig_yield_vs,
    rank_shift_counts, rank_shift_table, yield_value,
)

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"
INST = pd.read_csv(PROCESSED / "institutions.csv")
FIELDS = pd.read_csv(PROCESSED / "fields.csv")


def test_yield_value_prefers_published():
    assert yield_value({"iyr_published": 7.9, "iyr_computed": 7.8}) == (7.9, "published")
    assert yield_value({"iyr_published": np.nan, "iyr_computed": 2.1}) == (2.1, "computed")
    assert yield_value({"iyr_published": np.nan, "iyr_computed": np.nan}) == (None, "none")


def test_count_vs_yield_marker_styles():
    fig = fig_count_vs_yield(INST, "Howard U.")
    symbols = {str(t.marker.symbol) for t in fig.data}
    assert any("open" in s for s in symbols) and any("open" not in s for s in symbols)


def test_count_vs_yield_plots_only_count_table_schools_with_yield():
    fig = fig_count_vs_yield(INST, "Howard U.")
    n_points = sum(len(t.x) for t in fig.data if t.name != "Selected")
    expected = INST[INST.in_table2 | INST.in_table8].pipe(lambda d: d[d.iyr_published.notna() | d.iyr_computed.notna()])
    assert n_points == len(expected)


def test_count_vs_yield_highlights_focus():
    fig = fig_count_vs_yield(INST, "Howard U.")
    sel = [t for t in fig.data if t.name == "Selected"]
    assert len(sel) == 1 and list(sel[0].x) == [403]


def test_rank_shift_counts_from_data():
    assert rank_shift_counts(INST) == {"hbcu_count_top50": 19, "hbcu_yield_top50": 7}


def test_rank_shift_and_other_figures_build():
    assert len(fig_rank_shift(INST).data) > 0
    assert len(fig_yield_vs(INST, "admit_rate").data) > 0
    assert len(fig_field_top10(FIELDS, "Engineering").data) > 0


def test_truncation_note_text():
    assert TRUNCATION_NOTE == ("These schools are here because they appear on NSF's top-50 count or top-50 yield "
                               "lists, not as a random sample. Patterns describe this group only and are not causal.")


from app_helpers import profile_facts  # noqa: E402


def test_profile_howard():
    p = profile_facts(INST, FIELDS, "Howard U.")
    assert p["count"] == 403 and p["count_rank"] == 1 and p["iyr_source"] == "computed"
    assert 3.2 < p["iyr"] < 3.4 and p["iyr_flag"] == ""
    assert len(p["field_appearances"]) >= 6
    assert set(p["measures"]["admit_rate"]) == {"value", "hbcu_median", "other_median"}


def test_profile_table3_only_school():
    listed = set(INST[INST.in_table2 | INST.in_table8].nsf_name)
    name = next(n for n in FIELDS.nsf_name.unique() if n not in listed)
    p = profile_facts(INST, FIELDS, name)
    assert p["count_rank"] is None and p["iyr"] is None and p["count"] is None
    assert p["field_appearances"]


def test_profile_published_yield_school():
    p = profile_facts(INST, FIELDS, "Spelman C.")
    assert p["iyr_source"] == "published" and p["iyr"] == 7.9 and p["iyr_computed"] is not None


from app_helpers import profile_lead, unplotted  # noqa: E402

PSU = "Pennsylvania State U., University Park and Hershey Medical Center"


def inst_with_missing_yield():
    d = INST.copy()
    d.loc[d.nsf_name == PSU, ["iyr_computed", "black_ba_2001_11"]] = np.nan
    d.loc[d.nsf_name == PSU, "iyr_flag"] = "no_ipeds_match"
    return d


def test_rank_shift_table_keeps_school_without_yield():
    t = rank_shift_table(inst_with_missing_yield())
    assert len(t) == INST.in_table2.sum()
    row = t[t.nsf_name == PSU].iloc[0]
    assert pd.isna(row["yield"]) and pd.isna(row["yield_rank"])
    assert t["yield_rank"].max() == len(t) - 1


def test_unplotted_lists_schools_without_yield():
    assert unplotted(inst_with_missing_yield()) == [INST.set_index("nsf_name").loc[PSU, "display_name"]]
    assert unplotted(INST) == []


def test_profile_lead_count_without_yield():
    p = profile_facts(inst_with_missing_yield(), FIELDS, PSU)
    lead = profile_lead(p)
    assert "105 Black research doctorate recipients" in lead and "no IPEDS match" in lead
    assert "only in NSF's top-10 field lists" not in lead


def test_profile_lead_field_only_and_yield_list_only():
    assert "only in NSF's top-10 field lists" in profile_lead(profile_facts(INST, FIELDS, "Alabama A&M U."))
    lead = profile_lead(profile_facts(INST, FIELDS, "Massachusetts Institute of Technology"))
    assert "not in NSF's top 50 by count" in lead and "rank —" not in lead
