from pathlib import Path

from pipeline.nsf_tables import (
    STEM_FIELDS, normalize_name, parse_count_table, parse_field_table,
    parse_national, parse_yield_table,
)

NSF = Path(__file__).resolve().parents[1] / "data" / "raw" / "nsf"
TAB1, TAB2, TAB3, TAB8 = (NSF / f"nsf22335-tab{n}.xlsx" for n in ("001", "002", "003", "008"))


def test_normalize_name():
    assert normalize_name("  Baccalaureate\xa0institution  ") == "Baccalaureate institution"
    assert normalize_name("U.  Maryland,\xa0College Park") == "U. Maryland, College Park"


def test_count_table_totals_and_top():
    t = parse_count_table(TAB2)
    assert t.attrs["totals"] == {"all": 24689, "us": 21851, "foreign": 2220, "unreported": 618}
    howard = t[t.nsf_name == "Howard U."].iloc[0]
    assert (howard["rank"], howard["count"], howard["hbcu"]) == (1, 403, True)
    assert len(t) >= 50 and t.hbcu.sum() == 19


def test_yield_table():
    y = parse_yield_table(TAB8)
    assert len(y) == 50 and y.hbcu.sum() == 7
    assert y.iloc[0][["nsf_name", "iyr_published"]].tolist() == ["Massachusetts Institute of Technology", 11.9]


def test_field_names_strip_footnote_letters():
    f = parse_field_table(TAB3)
    assert "Life sciences" in set(f.field) and "Other" in set(f.field)
    assert not any(x.endswith(("sciencesa", "sciencesb", "Otherb")) or x != x.strip() for x in f.field)
    assert set(STEM_FIELDS) <= set(f.field)


def test_engineering_only_field_non_hbcu_majority():
    f = parse_field_table(TAB3)
    majority_non_hbcu = {fld for fld, g in f.groupby("field") if (~g.hbcu).sum() > g.hbcu.sum()}
    assert majority_non_hbcu == {"Engineering"}


def test_names_join_across_tables():
    common = set(parse_count_table(TAB2).nsf_name) & set(parse_field_table(TAB3).nsf_name)
    assert {"Spelman C.", "Howard U.", "Xavier U. Louisiana"} <= common


def test_parse_national():
    n = parse_national(TAB1, parse_count_table(TAB2))
    assert n["basis"] == "table1"
    assert n["us_total"] == 21851
    assert n["hbcu_share"] == 0.257
    assert n["hbcu_total"] == round(21851 * 0.257)
