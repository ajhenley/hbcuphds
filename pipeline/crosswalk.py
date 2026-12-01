"""
Crosswalk from NSF's abbreviated institution names to IPEDS UNITIDs.

draft_crosswalk() proposes matches; data/crosswalk.csv holds the hand-checked result, which load_crosswalk() validates.
A combined NSF entry (several campuses) has one row per UNITID, all with combined=True.
"""
import difflib
import re
from pathlib import Path

import pandas as pd

_STOP = {"of", "the", "at", "in"}
COLUMNS = ["nsf_name", "unitid", "ipeds_name", "city", "state", "confidence", "combined", "note"]


def _key(name: str) -> str:
    s = f" {name} "
    s = re.sub(r"(?<=\s)U\.(?=\s|,)", "University", s)
    s = re.sub(r"(?<=\s)C\.(?=\s|,)", "College", s)
    s = s.replace("&", " and ").lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if w not in _STOP)


def draft_crosswalk(nsf_names: list[str], hd: pd.DataFrame) -> pd.DataFrame:
    hd = hd.assign(_key=hd["INSTNM"].map(_key))
    keys = hd["_key"].tolist()
    out = []
    for name in nsf_names:
        k = _key(name)
        exact = hd[hd["_key"] == k]
        if len(exact) == 1:
            hit, conf, note = exact.iloc[0], "high", ""
        else:
            close = difflib.get_close_matches(k, keys, n=1, cutoff=0.5)
            hit = hd[hd["_key"] == close[0]].iloc[0] if close else None
            conf, note = "check", ("fuzzy match" if close else "no candidate")
        out.append({"nsf_name": name,
                    "unitid": int(hit["UNITID"]) if hit is not None else None,
                    "ipeds_name": hit["INSTNM"] if hit is not None else "",
                    "city": hit["CITY"] if hit is not None else "",
                    "state": hit["STABBR"] if hit is not None else "",
                    "confidence": conf, "combined": False, "note": note})
    df = pd.DataFrame(out, columns=COLUMNS)
    df["unitid"] = df["unitid"].astype("Int64")
    return df


def load_crosswalk(path: Path) -> pd.DataFrame:
    x = pd.read_csv(path, dtype={"note": str, "ipeds_name": str, "city": str, "state": str})
    x["unitid"] = pd.to_numeric(x["unitid"], errors="coerce").astype("Int64")
    x["note"] = x["note"].fillna("")
    x["combined"] = x["combined"].astype(str).str.lower().isin(["true", "1"])
    blank = x["unitid"].isna() & x["note"].str.strip().eq("")
    if blank.any():
        raise ValueError(f"rows without a unitid need a note: {x.loc[blank, 'nsf_name'].tolist()}")
    owners = x.dropna(subset=["unitid"]).groupby("unitid")["nsf_name"].nunique()
    dup = owners[owners > 1]
    if len(dup):
        u = int(dup.index[0])
        raise ValueError(f"unitid {u} maps to more than one NSF name")
    return x
