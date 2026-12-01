"""Pure helpers for app.py: formatting, yield selection and Plotly figure builders."""
import math

import pandas as pd
import plotly.graph_objects as go

FOCUS = "#2a78d6"      # selected school
REFERENCE = "#eb6834"  # HBCUs
PEER = "#a9b0ba"       # non-HBCUs (context)
PEER_EDGE = "#7d8794"  # outline that lifts gray marks off white
INK = "#1b2433"
INK_2 = "#4f5b6b"
GRID = "#e6eaef"
SURFACE = "#ffffff"
FONT = "Public Sans, system-ui, -apple-system, Segoe UI, sans-serif"
CHART_CONFIG = {"displayModeBar": False, "responsive": True}
NSF_YIELD_CUTOFF = 3.5  # lowest IYR in NSF's published top 50

TRUNCATION_NOTE = ("These schools are here because they appear on NSF's top-50 count or top-50 yield lists, "
                   "not as a random sample. Patterns describe this group only and are not causal.")

MEASURES = {
    "admit_rate": ("Admit rate, fall 2010", "pct", False),
    "black_share_ug": ("Black share of undergraduates, fall 2010", "pct", False),
    "pell_share": ("Share of undergraduates with Pell grants, 2009–10", "pct", False),
    "instr_spend_per_fte": ("Instruction spending per FTE student, FY2010", "usd", True),
    "endowment_per_fte": ("Endowment per FTE student, FY2010", "usd", True),
    "rd_total_k": ("Total R&D spending, FY2010", "usd_k", True),
}


def _isnum(v) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(v)) and not pd.isna(v)


def yield_value(row) -> tuple[float | None, str]:
    if _isnum(row["iyr_published"]):
        return float(row["iyr_published"]), "published"
    if _isnum(row["iyr_computed"]):
        return float(row["iyr_computed"]), "computed"
    return None, "none"


def fmt_measure(v, kind: str) -> str:
    if not _isnum(v):
        return "—"
    if kind == "pct":
        return f"{v:.0%}"
    if kind == "usd_k":
        v = v * 1000
    if v >= 1e9:
        return f"${v / 1e9:.1f}B"
    if v >= 1e6:
        return f"${v / 1e6:.0f}M"
    return f"${v:,.0f}"


def fmt_iyr(v) -> str:
    return "—" if not _isnum(v) else f"{v:.1f}"


def with_yield(inst: pd.DataFrame) -> pd.DataFrame:
    d = inst.copy()
    vals = d.apply(yield_value, axis=1)
    d["yield"] = [v for v, _ in vals]
    d["yield_source"] = [s for _, s in vals]
    return d


def base_layout(fig: go.Figure, height: int = 460, **kw) -> go.Figure:
    fig.update_layout(
        height=height, plot_bgcolor=SURFACE, paper_bgcolor=SURFACE,
        font=dict(family=FONT, color=INK, size=13),
        margin=dict(l=10, r=20, t=30, b=10),
        hoverlabel=dict(bgcolor="white", font_color=INK, font_family=FONT, bordercolor=GRID),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font_color=INK_2), **kw)
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont_color=INK_2, title_font_color=INK_2)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont_color=INK_2, title_font_color=INK_2)
    return fig


def _hover(d: pd.DataFrame) -> list[str]:
    out = []
    for r in d.itertuples():
        flag = f"<br>Flag: {r.iyr_flag.replace(';', ', ')}" if isinstance(r.iyr_flag, str) and r.iyr_flag else ""
        out.append(f"<b>{r.display_name}</b><br>Black PhD recipients 2010–20: {int(r.count)}"
                   f"<br>Yield, NSF published: {fmt_iyr(r.iyr_published)}"
                   f"<br>Yield, reconstructed from IPEDS: {fmt_iyr(r.iyr_computed)}{flag}")
    return out


def _marker(hbcu: bool, source: str, size: int = 10) -> dict:
    color = REFERENCE if hbcu else PEER
    if source == "computed":
        return dict(symbol="circle-open", size=size, color=color if hbcu else PEER_EDGE, line=dict(width=2))
    return dict(symbol="circle", size=size, color=color,
                line=dict(width=1, color=SURFACE if hbcu else PEER_EDGE))


def _group_traces(fig: go.Figure, d: pd.DataFrame, x: str, y: str = "yield") -> None:
    for hbcu in (False, True):
        for source in ("published", "computed"):
            g = d[(d.hbcu == hbcu) & (d.yield_source == source)]
            if g.empty:
                continue
            label = ("HBCU" if hbcu else "Other institution") + (
                ", NSF published" if source == "published" else ", reconstructed from IPEDS")
            fig.add_trace(go.Scatter(x=g[x], y=g[y], mode="markers", name=label, marker=_marker(hbcu, source),
                                     text=_hover(g), hovertemplate="%{text}<extra></extra>"))


def fig_count_vs_yield(inst: pd.DataFrame, focus: str) -> go.Figure:
    d = with_yield(inst[inst.in_table2 | inst.in_table8])
    d = d[d.yield_source != "none"]
    fig = go.Figure()
    _group_traces(fig, d, "count")
    fig.add_hline(y=NSF_YIELD_CUTOFF, line=dict(color=INK_2, dash="dash", width=1),
                  annotation_text="NSF's published top 50 by yield starts here (3.5)",
                  annotation_position="top left", annotation_font_color=INK_2)
    me = d[d.nsf_name == focus]
    if not me.empty:
        fig.add_trace(go.Scatter(x=me["count"], y=me["yield"], mode="markers+text", name="Selected",
                                 text=me["display_name"], textposition="top center",
                                 textfont=dict(color=INK), hoverinfo="skip",
                                 marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(width=3, color=FOCUS))))
    for name in ("Massachusetts Institute of Technology", "Spelman C."):
        r = d[d.nsf_name == name]
        if not r.empty and name != focus:
            fig.add_annotation(x=r["count"].iloc[0], y=r["yield"].iloc[0], text=r["display_name"].iloc[0],
                               showarrow=False, yshift=14, font=dict(color=INK_2, size=12))
    base_layout(fig, 500)
    fig.update_xaxes(title="Black doctorate recipients, 2010–20 (count)")
    fig.update_yaxes(title="Yield: PhDs per 100 Black bachelor's, 2001–11", rangemode="tozero")
    return fig


def rank_shift_counts(inst: pd.DataFrame) -> dict:
    return {"hbcu_count_top50": int(inst[inst.in_table2].hbcu.sum()),
            "hbcu_yield_top50": int(inst[inst.in_table8].hbcu.sum())}


def rank_shift_table(inst: pd.DataFrame) -> pd.DataFrame:
    """Table 2's 50 schools: rank by count vs. rank by yield among those same 50."""
    d = with_yield(inst[inst.in_table2])
    # schools without a computable yield stay in the table, unranked (never treated as zero)
    d["yield_rank"] = d["yield"].rank(ascending=False, method="min").astype("Int64")
    return d.sort_values("count_rank")


def unplotted(inst: pd.DataFrame) -> list[str]:
    """Listed schools (count or yield table) with no yield, so they can't be placed on a yield axis."""
    d = with_yield(inst[inst.in_table2 | inst.in_table8])
    return d.loc[d.yield_source == "none", "display_name"].tolist()


def fig_rank_shift(inst: pd.DataFrame) -> go.Figure:
    d = rank_shift_table(inst)
    d = d[d.yield_rank.notna()]
    fig = go.Figure()
    for hbcu in (False, True):
        g = d[d.hbcu == hbcu]
        xs, ys = [], []
        for r in g.itertuples():
            xs += [0, 1, None]
            ys += [r.count_rank, r.yield_rank, None]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", name="HBCU" if hbcu else "Other institution",
                                 line=dict(color=REFERENCE if hbcu else PEER, width=2 if hbcu else 1),
                                 opacity=1 if hbcu else 0.55, hoverinfo="skip"))
        fig.add_trace(go.Scatter(
            x=[0] * len(g) + [1] * len(g), y=list(g.count_rank) + list(g.yield_rank), mode="markers",
            marker=dict(size=8, color=REFERENCE if hbcu else PEER, line=dict(width=1, color=SURFACE)),
            showlegend=False,
            text=[f"<b>{n}</b><br>Rank by count: {c}<br>Rank by yield: {y}"
                  for n, c, y in zip(g.display_name, g.count_rank, g.yield_rank)] * 2,
            hovertemplate="%{text}<extra></extra>"))
    base_layout(fig, 620)
    fig.update_xaxes(tickvals=[0, 1], ticktext=["Ranked by count", "Ranked by yield"], range=[-0.15, 1.15],
                     showgrid=False)
    fig.update_yaxes(range=[51.5, 0], title="Rank (1 = highest)", tickvals=[1, 10, 20, 30, 40, 50])
    return fig


def fig_yield_vs(inst: pd.DataFrame, measure: str) -> go.Figure:
    label, kind, log = MEASURES[measure]
    d = with_yield(inst[inst.in_table2 | inst.in_table8])
    d = d[(d.yield_source != "none") & d[measure].notna()]
    if kind == "usd_k":
        d = d.assign(**{measure: d[measure] * 1000})
    fig = go.Figure()
    _group_traces(fig, d, measure)
    base_layout(fig, 460)
    fig.update_xaxes(title=label, type="log" if log else "linear",
                     tickformat=".0%" if kind == "pct" else "$~s")
    fig.update_yaxes(title="Yield: PhDs per 100 Black bachelor's", rangemode="tozero")
    return fig


def fig_field_top10(fields: pd.DataFrame, field: str) -> go.Figure:
    d = fields[fields.field == field].sort_values(["count", "nsf_name"], ascending=[True, False])
    fig = go.Figure(go.Bar(
        x=d["count"], y=d["nsf_name"], orientation="h",
        marker=dict(color=[REFERENCE if h else PEER for h in d.hbcu], cornerradius=4),
        text=d["count"], textposition="outside", textfont=dict(color=INK_2),
        hovertemplate="<b>%{y}</b><br>%{x} Black doctorate recipients<extra></extra>"))
    base_layout(fig, 420, bargap=0.25, showlegend=False)
    fig.update_xaxes(title=f"Black doctorate recipients in {field.lower()}, 2010–20")
    return fig


def correlations(inst: pd.DataFrame) -> pd.DataFrame:
    """Spearman rank correlation of yield with each measure, across the listed schools. Descriptive only."""
    d = with_yield(inst[inst.in_table2 | inst.in_table8])
    d = d[d.yield_source != "none"]
    rows = []
    for m, (label, _, _) in MEASURES.items():
        sub = d[["yield", m]].dropna()
        rho = sub["yield"].rank().corr(sub[m].rank())  # Spearman = Pearson on ranks (no scipy needed)
        rows.append({"Measure": label, "Spearman ρ with yield": round(rho, 2),
                     "Schools": len(sub)})
    return pd.DataFrame(rows)


def _clean(v):
    return float(v) if _isnum(v) else None


def profile_facts(inst: pd.DataFrame, fields: pd.DataFrame, name: str) -> dict:
    r = inst[inst.nsf_name == name].iloc[0]
    iyr, source = yield_value(r)
    pool = with_yield(inst[inst.in_table2 | inst.in_table8])
    measures = {}
    for m in MEASURES:
        measures[m] = {"value": _clean(r[m]),
                       "hbcu_median": _clean(pool[pool.hbcu][m].median()),
                       "other_median": _clean(pool[~pool.hbcu][m].median())}
    fa = fields[fields.nsf_name == name]
    return {
        "display_name": r["display_name"],
        "hbcu": bool(r["hbcu"]),
        "count": int(r["count"]) if _isnum(r["count"]) else None,
        "count_rank": int(r["count_rank"]) if _isnum(r["count_rank"]) else None,
        "iyr": iyr,
        "iyr_source": source,
        "iyr_published": float(r["iyr_published"]) if _isnum(r["iyr_published"]) else None,
        "iyr_rank_published": int(r["iyr_rank_published"]) if _isnum(r["iyr_rank_published"]) else None,
        "iyr_computed": float(r["iyr_computed"]) if _isnum(r["iyr_computed"]) else None,
        "black_ba": int(r["black_ba_2001_11"]) if _isnum(r["black_ba_2001_11"]) else None,
        "iyr_flag": r["iyr_flag"] if isinstance(r["iyr_flag"], str) else "",
        "field_appearances": [(f, int(k), int(c)) for f, k, c in zip(fa.field, fa["rank"], fa["count"])],
        "measures": measures,
    }


SOURCE_LABEL = {"published": "NSF published", "computed": "reconstructed from IPEDS", "none": "not available"}
FLAG_LABEL = {"combined_campus": "combined campuses", "incomplete_years": "missing IPEDS years",
              "no_ipeds_match": "no IPEDS match"}


def flag_text(flag: str) -> str:
    return ", ".join(FLAG_LABEL.get(f, f) for f in (flag or "").split(";") if f)


def profile_lead(p: dict) -> str:
    kind = "an HBCU" if p["hbcu"] else "not an HBCU"
    if p["count"] is None:
        return (f"{p['display_name']} ({kind}) appears only in NSF's top-10 field lists, so it has no overall count "
                "or yield here.")
    rank = (f"rank {p['count_rank']} by count" if p["count_rank"] else "not in NSF's top 50 by count")
    lead = (f"{p['display_name']} ({kind}) was the undergraduate school of {p['count']} Black research doctorate "
            f"recipients in 2010–20 ({rank}). ")
    if p["iyr"] is None:
        why = flag_text(p["iyr_flag"]) or "no Black bachelor's degrees recorded"
        return lead + f"Its yield can't be computed ({why})."
    return lead + (f"Its yield is {p['iyr']:.1f} PhDs per 100 Black bachelor's degrees "
                   f"({SOURCE_LABEL[p['iyr_source']]}).")
