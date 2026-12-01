import pandas as pd
import pytest

from pipeline.ipeds import black_bachelors


def frame(**cols) -> pd.DataFrame:
    return pd.DataFrame(cols)


BASE = dict(UNITID=[1], AWLEVEL=[5], MAJORNUM=[1], CIPCODE=["99"])


def test_old_scheme():
    df = frame(**BASE, CRACE03=[4], CRACE04=[6])
    assert black_bachelors(df, 2003).black_ba.tolist() == [10]


def test_transitional_prefers_derived():
    df = frame(**BASE, DVCBKM=[3], DVCBKW=[5], CBKAAM=[1], CBKAAW=[1], CRACE03=[2], CRACE04=[2])
    assert black_bachelors(df, 2009).black_ba.tolist() == [8]


def test_new_scheme_total():
    df = frame(UNITID=[1], AWLEVEL=[5], MAJORNUM=[1], CIPCODE=["99.0000"], CBKAAT=[12])
    assert black_bachelors(df, 2011).black_ba.tolist() == [12]


def test_new_scheme_men_women():
    df = frame(**BASE, CBKAAM=[5], CBKAAW=[7])
    assert black_bachelors(df, 2011).black_ba.tolist() == [12]


def test_filters_level_and_major():
    df = frame(UNITID=[1, 1, 1], AWLEVEL=[5, 7, 5], MAJORNUM=[1, 1, 2], CIPCODE=["99"] * 3, CBKAAT=[12, 99, 99])
    assert black_bachelors(df, 2011).black_ba.tolist() == [12]


def test_output_columns_and_year():
    out = black_bachelors(frame(**BASE, CBKAAT=[3]), 2011)
    assert list(out.columns) == ["unitid", "year", "black_ba"] and out.year.tolist() == [2011]


def test_no_scheme_raises():
    with pytest.raises(ValueError, match="no Black column scheme in 2005"):
        black_bachelors(frame(**BASE, CTOTALT=[9]), 2005)
