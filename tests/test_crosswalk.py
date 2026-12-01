import pandas as pd
import pytest

from pipeline.crosswalk import draft_crosswalk, load_crosswalk

HD = pd.DataFrame({
    "UNITID": [131520, 140553, 163286, 228723, 100654],
    "INSTNM": ["Howard University", "Morehouse College", "University of Maryland-College Park",
               "Texas A & M University-College Station", "Alabama A & M University"],
    "CITY": ["Washington", "Atlanta", "College Park", "College Station", "Normal"],
    "STABBR": ["DC", "GA", "MD", "TX", "AL"],
})


def test_draft_exact_after_expansion_is_high():
    x = draft_crosswalk(["Howard U.", "Morehouse C."], HD).set_index("nsf_name")
    assert x.loc["Howard U.", "unitid"] == 131520 and x.loc["Howard U.", "confidence"] == "high"
    assert x.loc["Morehouse C.", "unitid"] == 140553


def test_draft_location_suffix_matches():
    x = draft_crosswalk(["U. Maryland, College Park"], HD).iloc[0]
    assert x.unitid == 163286


def test_draft_combined_name_flagged_for_check():
    x = draft_crosswalk(["Texas A&M U., College Station and Health Science Center"], HD).iloc[0]
    assert x.confidence == "check"


def test_load_crosswalk_rejects_duplicate_unitid(tmp_path):
    p = tmp_path / "x.csv"
    pd.DataFrame({"nsf_name": ["A", "B"], "unitid": [1, 1], "ipeds_name": ["a", "b"], "city": "", "state": "",
                  "confidence": "high", "combined": False, "note": ""}).to_csv(p, index=False)
    with pytest.raises(ValueError, match="unitid 1"):
        load_crosswalk(p)


def test_load_crosswalk_requires_note_for_blank_unitid(tmp_path):
    p = tmp_path / "x.csv"
    pd.DataFrame({"nsf_name": ["A"], "unitid": [None], "ipeds_name": [""], "city": "", "state": "",
                  "confidence": "check", "combined": False, "note": [""]}).to_csv(p, index=False)
    with pytest.raises(ValueError, match="note"):
        load_crosswalk(p)


def test_load_crosswalk_allows_combined_multi_rows(tmp_path):
    p = tmp_path / "x.csv"
    pd.DataFrame({"nsf_name": ["A", "A"], "unitid": [1, 2], "ipeds_name": ["a", "a2"], "city": "", "state": "",
                  "confidence": "high", "combined": True, "note": "two campuses"}).to_csv(p, index=False)
    x = load_crosswalk(p)
    assert x.unitid.tolist() == [1, 2] and str(x.unitid.dtype) == "Int64"
