# HBCU PhD origins dashboard
# streamlit run app.py   (data comes from pipeline/build_data.py)

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go  # noqa: F401  (figures come from app_helpers)
import streamlit as st

from app_helpers import (
    CHART_CONFIG, MEASURES, TRUNCATION_NOTE, correlations, fig_count_vs_yield, fig_field_top10,
    fig_rank_shift, fig_yield_vs, fmt_iyr, fmt_measure, rank_shift_counts, rank_shift_table, with_yield,
)

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "processed"

st.set_page_config(page_title="HBCU PhD Origins", page_icon="🎓", layout="wide")
st.markdown(f"<style>{(ROOT / 'static' / 'style.css').read_text()}</style>", unsafe_allow_html=True)


@st.cache_data
def load():
    inst = pd.read_csv(DATA / "institutions.csv")
    fields = pd.read_csv(DATA / "fields.csv")
    validation = pd.read_csv(DATA / "validation.csv")
    national = json.loads((DATA / "national.json").read_text())
    return inst, fields, validation, national


inst, fields, validation, national = load()
ranked = with_yield(inst)


def section(title, text=None):
    st.markdown(f"<div class='sec'><h3>{title}</h3>" + (f"<p>{text}</p>" if text else "") + "</div>",
                unsafe_allow_html=True)


def stat(value, label):
    return f"<div class='stat'><div class='stat-v'>{value}</div><div class='stat-l'>{label}</div></div>"


# Sidebar: school picker (display names; Howard by default)
names = inst.sort_values("display_name")[["nsf_name", "display_name"]]
labels = dict(zip(names.nsf_name, names.display_name))
options = list(names.nsf_name)
with st.sidebar:
    st.markdown("### Choose a school")
    pick = st.selectbox("School", options, index=options.index("Howard U."), format_func=labels.get,
                        label_visibility="collapsed")
    st.caption("Any school on NSF's top-50 count list, top-50 yield list, or a top-10 field list.")
me = ranked[ranked.nsf_name == pick].iloc[0]

shift = rank_shift_counts(inst)
st.markdown(
    "<div class='hero'><div class='hero-kicker'>Where Black PhDs went to college · 2010–20</div>"
    "<h1>HBCUs produce the most Black PhDs. Selective schools convert a larger share of their Black graduates.</h1>"
    f"<p>Ranked by count, {shift['hbcu_count_top50']} of the top 50 undergraduate origins of Black doctorate "
    f"recipients are HBCUs. Ranked by yield (PhDs per 100 Black bachelor's degrees), {shift['hbcu_yield_top50']} are. "
    "This dashboard shows both rankings, and what tends to go with high yield.</p></div>",
    unsafe_allow_html=True)

TAB_LABELS = ["Count vs. yield", "What goes with yield", "STEM by field", f"Profile: {me.display_name}",
              "Data & methods"]
tab_cy, tab_why, tab_stem, tab_card, tab_about = st.tabs(TAB_LABELS)

# 1. Count vs. yield
with tab_cy:
    t = national["totals"]
    top10_hbcu = int(inst[inst.count_rank.le(10) & inst.in_table2].hbcu.sum())
    share_label = ("Black PhD recipients with U.S. bachelor's degrees from an HBCU" if national["basis"] == "table1"
                   else "at least this share from an HBCU (top-50 schools only)")
    st.markdown("<div class='stats'>"
                + stat(f"{t['all']:,}", "Black research doctorate recipients, 2010–20 (U.S. citizens and permanent residents)")
                + stat(f"{national['hbcu_share']:.1%}", share_label)
                + stat(f"{top10_hbcu} of 10", "HBCUs among the top 10 origins by count")
                + stat(f"{shift['hbcu_yield_top50']} of 50", "HBCUs among NSF's top 50 by yield")
                + "</div>", unsafe_allow_html=True)

    section("Count and yield are different questions",
            "Each dot is an undergraduate institution. Moving right means more Black PhD recipients. Moving up "
            "means a higher share of its Black graduates went on to a PhD. Solid dots are NSF's published yield. "
            "Hollow dots are schools NSF didn't list (their yield is under 3.5), recomputed here from IPEDS with "
            "NSF's method.")
    st.plotly_chart(fig_count_vs_yield(inst, pick), config=CHART_CONFIG, use_container_width=True)

    section("The same 50 schools, reordered",
            "NSF's top 50 by count, ranked first by count and then by yield among those same 50.")
    st.plotly_chart(fig_rank_shift(inst), config=CHART_CONFIG, use_container_width=True)

    with st.expander("Table view"):
        tbl = rank_shift_table(inst)
        st.dataframe(pd.DataFrame({
            "Institution": tbl.display_name, "HBCU": tbl.hbcu.map({True: "Yes", False: "No"}),
            "Black PhD recipients": tbl["count"], "Rank by count": tbl.count_rank,
            "Yield": tbl["yield"].map(fmt_iyr),
            "Yield source": tbl.yield_source.map({"published": "NSF published",
                                                  "computed": "Reconstructed from IPEDS"}),
            "Rank by yield (of these 50)": tbl.yield_rank}), hide_index=True, use_container_width=True)

# 2. What goes with yield
with tab_why:
    section("What tends to go with high yield",
            "Pick an institutional measure from around 2010, the middle of the bachelor's window. "
            "Each dot is one school.")
    measure = st.selectbox("Measure", list(MEASURES), format_func=lambda m: MEASURES[m][0])
    st.plotly_chart(fig_yield_vs(inst, measure), config=CHART_CONFIG, use_container_width=True)
    st.caption(TRUNCATION_NOTE)

    section("Rank correlations", "Spearman ρ between yield and each measure across the listed schools. "
            "Descriptive only.")
    st.dataframe(correlations(inst), hide_index=True, use_container_width=True)

    section("HBCU and other medians")
    pool = ranked[(ranked.in_table2 | ranked.in_table8) & (ranked.yield_source != "none")]
    med = pd.DataFrame({
        "Measure": ["Yield"] + [MEASURES[m][0] for m in MEASURES],
        "HBCUs": [fmt_iyr(pool[pool.hbcu]["yield"].median())]
                 + [fmt_measure(pool[pool.hbcu][m].median(), MEASURES[m][1]) for m in MEASURES],
        "Other institutions": [fmt_iyr(pool[~pool.hbcu]["yield"].median())]
                              + [fmt_measure(pool[~pool.hbcu][m].median(), MEASURES[m][1]) for m in MEASURES],
    })
    st.dataframe(med, hide_index=True, use_container_width=True)

# 3. STEM by field
with tab_stem:
    section("Top 10 origins by field",
            "NSF's top 10 undergraduate institutions of Black doctorate recipients in each broad field, 2010–20. "
            "Orange bars are HBCUs; gray bars are other institutions. Counts only: there's no field-level yield, because "
            "IPEDS bachelor's counts don't map onto doctoral fields.")
    order = ["Life sciences", "Physical sciences and earth sciences", "Mathematics and computer sciences",
             "Engineering", "Psychology and social sciences", "Education", "Humanities and arts", "Other"]
    field = st.radio("Field", order, horizontal=True,
                     format_func=lambda f: f + (" (STEM)" if fields[fields.field == f].is_stem.any() else ""))
    st.plotly_chart(fig_field_top10(fields, field), config=CHART_CONFIG, use_container_width=True)
    summary = (fields.groupby("field").agg(HBCUs=("hbcu", "sum"), Listed=("hbcu", "size"), STEM=("is_stem", "first"))
               .reindex(order).reset_index().rename(columns={"field": "Field"}))
    summary["STEM"] = summary["STEM"].map({True: "Yes", False: "No"})
    st.caption("HBCUs in each field's top 10. Ties can make a list longer than 10.")
    st.dataframe(summary, hide_index=True, use_container_width=True)

# 4. Profile (Task 7)
with tab_card:
    section(me.display_name)

# 5. Data & methods (Task 7)
with tab_about:
    section("Data & methods")
