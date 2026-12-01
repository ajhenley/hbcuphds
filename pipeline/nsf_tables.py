"""
Parsers for the NSF 22-335 Excel tables (Black doctorate recipients, 2010–20 pooled).

Each table has a few title lines, a header row starting with "Rank", then data rows.
Rows whose rank cell is "na" are summary rows (Table 2) or field section labels (Table 3).
"""
import re
from pathlib import Path

import pandas as pd

KNOWN_FIELDS = [
    "Life sciences",
    "Physical sciences and earth sciences",
    "Mathematics and computer sciences",
    "Psychology and social sciences",
    "Engineering",
    "Education",
    "Humanities and arts",
    "Other",
]
STEM_FIELDS = KNOWN_FIELDS[:3] + ["Engineering"]

_TOTAL_LABELS = {
    "All black doctorate recipients": "all",
    "U.S. institutions": "us",
    "Foreign institutions": "foreign",
    "Unreported": "unreported",
}


def normalize_name(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).replace("\xa0", " ")).strip()


def _rows(path: Path) -> list[list]:
    raw = pd.read_excel(path, header=None, dtype=object)
    rows = []
    for vals in raw.itertuples(index=False):
        cells = [v for v in vals if not (v is None or (isinstance(v, float) and pd.isna(v)))]
        if cells:
            rows.append(cells)
    return rows


def _data_rows(path: Path) -> tuple[list[str], list[list]]:
    rows = _rows(path)
    start = next(i for i, r in enumerate(rows) if normalize_name(r[0]) == "Rank")
    header = [normalize_name(c) for c in rows[start]]
    return header, rows[start + 1:]


def _field_label(s: str) -> str:
    s = normalize_name(s)
    if s in KNOWN_FIELDS:
        return s
    if s[:-1] in KNOWN_FIELDS:  # trailing footnote letter, e.g. "Life sciencesa"
        return s[:-1]
    raise ValueError(f"unknown field section label: {s!r}")


def _inst(r: list) -> dict:
    return {"nsf_name": normalize_name(r[1]), "rank": int(r[0]), "count": int(r[2])}


def _meta(r: list, offset: int) -> dict:
    return {"control": normalize_name(r[offset]),
            "carnegie_2018": normalize_name(r[offset + 1]),
            "hbcu": normalize_name(r[offset + 2]) == "Yes"}


def parse_count_table(path: Path) -> pd.DataFrame:
    _, rows = _data_rows(path)
    out, totals = [], {}
    for r in rows:
        if r[0] == "na":
            label = normalize_name(r[1])
            if label in _TOTAL_LABELS:
                totals[_TOTAL_LABELS[label]] = int(r[2])
            continue
        if isinstance(r[0], (int, float)) and len(r) >= 6:
            out.append({**_inst(r), **_meta(r, 3)})
    df = pd.DataFrame(out)
    df.attrs["totals"] = totals
    return df


def parse_field_table(path: Path) -> pd.DataFrame:
    _, rows = _data_rows(path)
    out, field = [], None
    for r in rows:
        if r[0] == "na":
            field = _field_label(r[1])
            continue
        if isinstance(r[0], (int, float)) and len(r) >= 6 and field:
            out.append({"field": field, **_inst(r), **_meta(r, 3)})
    return pd.DataFrame(out)


def parse_yield_table(path: Path) -> pd.DataFrame:
    _, rows = _data_rows(path)
    out = []
    for r in rows:
        if isinstance(r[0], (int, float)) and len(r) >= 7:
            out.append({**_inst(r), "iyr_published": float(r[3]), **_meta(r, 4)})
    return pd.DataFrame(out)


def parse_national(path_tab1: Path, counts: pd.DataFrame) -> dict:
    """Share of U.S.-origin Black doctorate recipients with HBCU bachelor's degrees.

    Table 1 gives the Black column as a count of U.S.-origin recipients ("U.S. institutions (number)")
    and percentages for characteristic rows. Falls back to a top-50 lower bound if no HBCU row exists.
    """
    rows = _rows(path_tab1)
    race_header = next(r for r in rows if "Black or African American" in [normalize_name(c) for c in r])
    # Data rows: [label, all recipients, citizens/PR total, Hispanic, <6 non-Hispanic races>, ...].
    # The race sub-header lists those 6 races, so Black sits at offset 4 + its index there.
    races = [normalize_name(c) for c in race_header]
    black_col = 4 + races.index("Black or African American")
    us_row = next(r for r in rows if normalize_name(r[0]) == "U.S. institutions (number)")
    us_total = int(us_row[black_col])
    hbcu_row = next((r for r in rows if normalize_name(r[0]) == "Historically Black colleges and universities"), None)
    if hbcu_row is not None:
        share = float(hbcu_row[black_col]) / 100
        return {"us_total": us_total, "hbcu_total": round(us_total * share),
                "hbcu_share": round(share, 4), "basis": "table1"}
    hbcu_total = int(counts.loc[counts.hbcu, "count"].sum())
    return {"us_total": us_total, "hbcu_total": hbcu_total,
            "hbcu_share": round(hbcu_total / us_total, 4), "basis": "top50_lower_bound"}
