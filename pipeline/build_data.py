"""
Builds data/processed/ from the NSF tables, the crosswalk and the raw IPEDS/HERD files.

    python pipeline/build_data.py

Inputs:
  data/raw/nsf/nsf22335-tab00{1,2,3,8}.xlsx   (committed)
  data/crosswalk.csv                          (committed, hand-checked)
  data/raw/ipeds/C2001_A … C2011_A, IC2010, EF2010A, SFA0910, F0910_F1A, F0910_F2, EFIA2010, FLAGS2010
  data/raw/herd/herd2010.csv
Outputs: institutions.csv, fields.csv, validation.csv, national.json
"""
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.characteristics import RATE_COLS, build_characteristic_parts, characteristics_for  # noqa: E402
from pipeline.crosswalk import load_crosswalk  # noqa: E402
from pipeline.ipeds import RAW, ROOT, load_black_bachelors  # noqa: E402
from pipeline.nsf_tables import (  # noqa: E402
    STEM_FIELDS, parse_count_table, parse_field_table, parse_national, parse_yield_table,
)
from pipeline.yield_calc import TOLERANCE, compute_iyr, validate  # noqa: E402

NSF = RAW / "nsf"
OUT = ROOT / "data" / "processed"
META = ["hbcu", "control", "carnegie_2018"]


def _display_names(xw: pd.DataFrame) -> pd.Series:
    # IPEDS name for single-campus entries; NSF's label for combined ones (it names both parts)
    first = xw.groupby("nsf_name").agg(ipeds_name=("ipeds_name", "first"), combined=("combined", "any"))
    return first.apply(lambda r: r.name if r.combined or not isinstance(r.ipeds_name, str) else r.ipeds_name, axis=1)


def build() -> dict:
    t2 = parse_count_table(NSF / "nsf22335-tab002.xlsx")
    t3 = parse_field_table(NSF / "nsf22335-tab003.xlsx")
    t8 = parse_yield_table(NSF / "nsf22335-tab008.xlsx")
    national = parse_national(NSF / "nsf22335-tab001.xlsx", t2)
    print(f"  NSF: {len(t2)} count-ranked, {len(t8)} yield-ranked, {t3.nsf_name.nunique()} schools in field lists")

    xw = load_crosswalk(ROOT / "data" / "crosswalk.csv")
    ba = load_black_bachelors()
    print(f"  IPEDS: Black bachelor's for {ba.year.nunique()} years, {ba.unitid.nunique()} institutions")

    counts = pd.concat([t2[["nsf_name", "count"]], t8[["nsf_name", "count"]]]).drop_duplicates("nsf_name")
    iyr = compute_iyr(counts, xw, ba)
    per, summary = validate(iyr, t8, TOLERANCE)
    print(f"  validation: {summary['n_within']}/{summary['n']} within ±{TOLERANCE}, "
          f"median |diff| {summary['median_abs_diff']:.3f}")

    # one row per school in Tables 2, 8 and 3
    meta = pd.concat([t2[["nsf_name"] + META], t8[["nsf_name"] + META], t3[["nsf_name"] + META]]
                     ).drop_duplicates("nsf_name")
    inst = meta.merge(t2[["nsf_name", "count", "rank"]].rename(columns={"rank": "count_rank"}), how="left")
    inst = inst.merge(t8[["nsf_name", "iyr_published", "rank"]].rename(columns={"rank": "iyr_rank_published"}),
                      how="left")
    inst["count"] = inst["count"].fillna(inst["nsf_name"].map(t8.set_index("nsf_name")["count"]))
    inst = inst.merge(iyr[["nsf_name", "black_ba_2001_11", "iyr_computed", "flag"]]
                      .rename(columns={"flag": "iyr_flag"}), how="left")
    inst["in_table2"] = inst["nsf_name"].isin(t2.nsf_name)
    inst["in_table8"] = inst["nsf_name"].isin(t8.nsf_name)
    inst["unitid"] = inst["nsf_name"].map(xw.dropna(subset=["unitid"]).groupby("nsf_name")["unitid"].first())
    inst["display_name"] = inst["nsf_name"].map(_display_names(xw)).fillna(inst["nsf_name"])

    parts = build_characteristic_parts(set(int(u) for u in xw["unitid"].dropna()), RAW)
    inst = inst.merge(characteristics_for(xw, parts), on="nsf_name", how="left")
    cols = ["nsf_name", "display_name", "unitid", "hbcu", "control", "carnegie_2018", "count", "count_rank",
            "iyr_published", "iyr_rank_published", "black_ba_2001_11", "iyr_computed", "iyr_flag",
            "in_table2", "in_table8"] + RATE_COLS
    inst = inst[cols]
    inst["unitid"] = inst["unitid"].astype("Int64")
    for c in ("count", "count_rank", "iyr_rank_published", "black_ba_2001_11"):
        inst[c] = inst[c].astype("Int64")

    fields = t3.assign(is_stem=t3["field"].isin(STEM_FIELDS))

    OUT.mkdir(parents=True, exist_ok=True)
    inst.to_csv(OUT / "institutions.csv", index=False)
    fields.to_csv(OUT / "fields.csv", index=False)
    per.to_csv(OUT / "validation.csv", index=False)
    national = {**national, "totals": t2.attrs["totals"], "validation": summary,
                "build_date": date.today().isoformat()}
    (OUT / "national.json").write_text(json.dumps(national, indent=2))
    print(f"  wrote {len(inst)} institutions, {len(fields)} field rows -> {OUT}")
    return national


if __name__ == "__main__":
    build()
