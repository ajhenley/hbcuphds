"""
IPEDS helpers (copied from hbcu-r1-dashboard) and the Black bachelor's loader.

Black bachelor's = award level 5, first major, CIP 99 (all fields). The race columns changed over 2001–2011:
  - 2001–2007: CRACE03 + CRACE04 (Black non-Hispanic, men + women)
  - 2008–2010: derived DVCBKM + DVCBKW combine old- and new-scheme reporting
  - 2011:      CBKAAT (or CBKAAM + CBKAAW), Black or African American
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
IPEDS_DIR = RAW / "ipeds"

_SCHEMES = [("DVCBKM", "DVCBKW"), ("CBKAAT",), ("CBKAAM", "CBKAAW"), ("CRACE03", "CRACE04")]


def _clean_cols(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [c.replace("﻿", "").replace("ï»¿", "").strip().upper() for c in df.columns]
    return df


def _read_ipeds(path: Path, **kw) -> pd.DataFrame:
    return _clean_cols(pd.read_csv(path, encoding="latin-1", low_memory=False, **kw))


def _files(pattern: str, folder: Path) -> dict[int, Path]:
    # {year: path}; an _RV (revised) file replaces the original
    found: dict[int, Path] = {}
    rx = re.compile(pattern, re.IGNORECASE)
    for p in sorted(folder.iterdir()):
        m = rx.fullmatch(p.name)
        if not m:
            continue
        year = int(m.group(1))
        if year not in found or "_rv" in p.name.lower():
            found[year] = p
    return found


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.strip().replace({".": None, "": None}), errors="coerce")


def black_bachelors(df: pd.DataFrame, year: int) -> pd.DataFrame:
    df = _clean_cols(df.copy())
    scheme = next((cols for cols in _SCHEMES if all(c in df.columns for c in cols)), None)
    if scheme is None:
        raise ValueError(f"no Black column scheme in {year}")
    keep = df[(_num(df["AWLEVEL"]) == 5) & (_num(df["MAJORNUM"]) == 1) & (_num(df["CIPCODE"]) == 99)]
    black = sum(_num(keep[c]).fillna(0) for c in scheme)
    return pd.DataFrame({"unitid": keep["UNITID"].astype(int).values, "year": year,
                         "black_ba": black.astype(int).values})


def load_black_bachelors(raw_dir: Path = IPEDS_DIR, years=range(2001, 2012)) -> pd.DataFrame:
    files = _files(r"c(\d{4})_a(?:_rv)?\.csv", raw_dir)
    missing = [y for y in years if y not in files]
    if missing:
        raise SystemExit(f"Missing IPEDS completions files for {missing} in {raw_dir}")
    frames = [black_bachelors(_read_ipeds(files[y]), y) for y in years]
    return pd.concat(frames, ignore_index=True)
