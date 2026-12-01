"""
Institutional-yield ratio (IYR), reconstructed from IPEDS, and its validation against NSF Table 8.

IYR = 2010–20 Black doctorate recipients ÷ Black bachelor's degrees 2001–2011 × 100 (NSF 22-335, Table 8 note a).
"""
import numpy as np
import pandas as pd

TOLERANCE = 0.2  # IYR points; NSF publishes one decimal, so this allows rounding plus small IPEDS revisions


def compute_iyr(counts: pd.DataFrame, xwalk: pd.DataFrame, ba: pd.DataFrame,
                years=range(2001, 2012)) -> pd.DataFrame:
    years = list(years)
    ba = ba[ba["year"].isin(years)]
    by_unit = ba.groupby("unitid").agg(black_ba=("black_ba", "sum"), years_present=("year", "nunique"))
    out = []
    for name, count in counts[["nsf_name", "count"]].itertuples(index=False):
        rows = xwalk[xwalk["nsf_name"] == name]
        units = [int(u) for u in rows["unitid"].dropna()]
        found = [u for u in units if u in by_unit.index]
        flags = []
        if not found:
            out.append({"nsf_name": name, "count": count, "black_ba_2001_11": np.nan,
                        "years_present": 0, "iyr_computed": np.nan, "flag": "no_ipeds_match"})
            continue
        denom = int(by_unit.loc[found, "black_ba"].sum())
        present = int(by_unit.loc[found, "years_present"].min())
        if present < len(years) or len(found) < len(units):
            flags.append("incomplete_years")
        if len(units) > 1 or bool(rows["combined"].fillna(False).any()):
            flags.append("combined_campus")
        iyr = count / denom * 100 if denom > 0 else np.nan
        out.append({"nsf_name": name, "count": count, "black_ba_2001_11": denom,
                    "years_present": present, "iyr_computed": iyr, "flag": ";".join(flags)})
    return pd.DataFrame(out)


def validate(computed: pd.DataFrame, published: pd.DataFrame, tol: float = TOLERANCE) -> tuple[pd.DataFrame, dict]:
    per = published[["nsf_name", "iyr_published"]].merge(
        computed[["nsf_name", "iyr_computed"]], on="nsf_name", how="left")
    per["abs_diff"] = (per["iyr_computed"] - per["iyr_published"]).abs()
    per["within_tol"] = per["abs_diff"] <= tol + 1e-9
    summary = {"n": int(len(per)), "n_within": int(per["within_tol"].sum()), "tol": tol,
               "median_abs_diff": float(per["abs_diff"].median())}
    return per, summary
