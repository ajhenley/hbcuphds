"""
Institution characteristics from around 2010, the middle of the 2001–11 bachelor's window.

Sources (in data/raw/ipeds/ and data/raw/herd/; revised _rv files win):
  IC2010      APPLCN, ADMSSN                  → admit rate
  EF2010A     EFALEVEL 2 (undergrad total): EFTOTLT, EFBKAAT → Black share of undergraduates
  SFA0910     UPGRNTN (undergrads with Pell), UPGRNTP (% of undergrads) → Pell share
  F0910_F1A   F1C011 instruction, F1H02 endowment (public, GASB)
  F0910_F2    F2E011 instruction, F2H02 endowment (private, FASB)
  EFIA2010    FTEUG + FTEGD                   → FTE denominator
  FLAGS2010   PRCH_F, IDX_F                   → finance parent/child reporting
  HERD 2010   questionnaire 01.g              → total R&D, $ thousands

Counts and dollars are gathered per UNITID first and then summed per NSF entry, so combined campuses
get rates computed from summed components.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline.ipeds import _num, _read_ipeds

PART_COLS = ["applicants", "admits", "ug_total", "ug_black", "pell_n", "pell_base",
             "instr_spend", "endowment", "fte", "fte_finance", "rd_total_k"]
RATE_COLS = ["admit_rate", "black_share_ug", "pell_share", "instr_spend_per_fte",
             "endowment_per_fte", "rd_total_k"]

# HERD 2010 rows with a blank ipeds_unitid, keyed by HERD inst_id (leading zeros dropped) → IPEDS UNITID
HERD_UNITID_FIX = {
    3632: 228723,    # Texas A&M University → College Station
    8802: 204796,    # Ohio State University → Main Campus
    29977: 162928,   # Johns Hopkins University
    208828: 231624,  # William & Mary
    353086: 221999,  # Vanderbilt University and Medical Center
}


def _one(folder: Path, stem: str) -> pd.DataFrame:
    by_name = {p.name.lower(): p for p in folder.iterdir()}
    path = by_name.get(f"{stem}_rv.csv") or by_name.get(f"{stem}.csv")  # revised file wins
    if path is None:
        raise SystemExit(f"Missing {stem}.csv in {folder}")
    df = _read_ipeds(path)
    df["UNITID"] = _num(df["UNITID"]).astype("Int64")
    return df


def _cols(df: pd.DataFrame, mapping: dict[str, str]) -> pd.DataFrame:
    out = df[["UNITID"]].rename(columns={"UNITID": "unitid"}).copy()
    for src, dst in mapping.items():
        out[dst] = _num(df[src]) if src in df.columns else np.nan
    return out


def build_characteristic_parts(unitids: set[int], raw: Path) -> pd.DataFrame:
    ip, herd_dir = Path(raw) / "ipeds", Path(raw) / "herd"
    ic = _cols(_one(ip, "ic2010"), {"APPLCN": "applicants", "ADMSSN": "admits"})
    ef = _one(ip, "ef2010a")
    ef = _cols(ef[_num(ef["EFALEVEL"]) == 2], {"EFTOTLT": "ug_total", "EFBKAAT": "ug_black"})
    sfa = _cols(_one(ip, "sfa0910"), {"UPGRNTN": "pell_n", "UPGRNTP": "pell_pct"})
    sfa["pell_base"] = sfa["pell_n"] * 100 / sfa["pell_pct"].replace(0, np.nan)
    sfa = sfa.drop(columns="pell_pct")
    f1 = _cols(_one(ip, "f0910_f1a"), {"F1C011": "instr_spend", "F1H02": "endowment"})
    f2 = _cols(_one(ip, "f0910_f2"), {"F2E011": "instr_spend", "F2H02": "endowment"})
    fin = pd.concat([f1, f2]).groupby("unitid", as_index=False).first()
    efia = _cols(_one(ip, "efia2010"), {"FTEUG": "fteug", "FTEGD": "ftegd"})
    efia["fte"] = efia[["fteug", "ftegd"]].sum(axis=1, min_count=1)
    efia = efia[["unitid", "fte"]]

    # IPEDS finance parent/child reporting (FLAGS2010): a parent (PRCH_F 1) reports finance for every unit whose
    # IDX_F points to it, so its per-FTE denominator is their summed FTE. A child (PRCH_F 2 full, 3 partial) has
    # finance held partly or wholly by its parent, so its own finance figures are dropped rather than understated.
    flags = _cols(_one(ip, "flags2010"), {"PRCH_F": "prch_f", "IDX_F": "idx_f"})
    covered = flags[flags["prch_f"].isin([1, 2, 3])].merge(efia, on="unitid", how="left")
    parent_fte = covered.groupby("idx_f")["fte"].sum(min_count=1)
    parents = set(flags.loc[flags["prch_f"] == 1, "unitid"].dropna().astype(int))
    children = set(flags.loc[flags["prch_f"].isin([2, 3]), "unitid"].dropna().astype(int))
    efia["fte_finance"] = [parent_fte.get(u, np.nan) if int(u) in parents else f
                           for u, f in zip(efia["unitid"], efia["fte"])]
    fin = fin[~fin["unitid"].astype(int).isin(children)]
    herd = pd.read_csv(herd_dir / "herd2010.csv", usecols=["inst_id", "ipeds_unitid", "questionnaire_no", "data"],
                       dtype={"inst_id": str}, low_memory=False)
    fix = pd.to_numeric(herd["inst_id"], errors="coerce").map(HERD_UNITID_FIX)
    herd["ipeds_unitid"] = herd["ipeds_unitid"].fillna(fix)
    herd = (herd[herd["questionnaire_no"] == "01.g"].groupby("ipeds_unitid", as_index=False)["data"].sum()
            .rename(columns={"ipeds_unitid": "unitid", "data": "rd_total_k"}))
    herd["unitid"] = herd["unitid"].astype("Int64")

    out = pd.DataFrame({"unitid": pd.array(sorted(unitids), dtype="Int64")})
    for part in (ic, ef, sfa, fin, efia, herd):
        out = out.merge(part.drop_duplicates("unitid"), on="unitid", how="left")
    return out[["unitid"] + PART_COLS]


def _ratio(num: pd.Series, den: pd.Series) -> pd.Series:
    return num / den.where(den > 0)


def characteristics_for(xwalk: pd.DataFrame, parts: pd.DataFrame) -> pd.DataFrame:
    m = xwalk[["nsf_name", "unitid"]].merge(parts, on="unitid", how="left")
    s = m.groupby("nsf_name", sort=False)[PART_COLS].sum(min_count=1)
    out = pd.DataFrame(index=s.index)
    out["admit_rate"] = _ratio(s["admits"], s["applicants"])
    out["black_share_ug"] = _ratio(s["ug_black"], s["ug_total"])
    out["pell_share"] = _ratio(s["pell_n"], s["pell_base"])
    out["instr_spend_per_fte"] = _ratio(s["instr_spend"], s["fte_finance"])
    out["endowment_per_fte"] = _ratio(s["endowment"], s["fte_finance"])
    out["rd_total_k"] = s["rd_total_k"]
    return out.reset_index()[["nsf_name"] + RATE_COLS]
