# HBCU PhD origins dashboard
# streamlit run app.py   (data comes from pipeline/build_data.py)

import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go  # noqa: F401  (figures come from app_helpers)
import streamlit as st

from app_helpers import (
    CHART_CONFIG, MEASURES, TRUNCATION_NOTE, correlations, fig_count_vs_yield, fig_field_top10,
    fig_rank_shift, fig_yield_vs, fmt_iyr, fmt_measure, profile_facts, rank_shift_counts, rank_shift_table,
    with_yield,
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
    st.plotly_chart(fig_count_vs_yield(inst, pick), config=CHART_CONFIG, width="stretch")

    section("The same 50 schools, reordered",
            "NSF's top 50 by count, ranked first by count and then by yield among those same 50.")
    st.plotly_chart(fig_rank_shift(inst), config=CHART_CONFIG, width="stretch")

    with st.expander("Table view"):
        tbl = rank_shift_table(inst)
        st.dataframe(pd.DataFrame({
            "Institution": tbl.display_name, "HBCU": tbl.hbcu.map({True: "Yes", False: "No"}),
            "Black PhD recipients": tbl["count"], "Rank by count": tbl.count_rank,
            "Yield": tbl["yield"].map(fmt_iyr),
            "Yield source": tbl.yield_source.map({"published": "NSF published",
                                                  "computed": "Reconstructed from IPEDS"}),
            "Rank by yield (of these 50)": tbl.yield_rank}), hide_index=True, width="stretch")

# 2. What goes with yield
with tab_why:
    section("What tends to go with high yield",
            "Pick an institutional measure from around 2010, the middle of the bachelor's window. "
            "Each dot is one school.")
    measure = st.selectbox("Measure", list(MEASURES), format_func=lambda m: MEASURES[m][0])
    st.plotly_chart(fig_yield_vs(inst, measure), config=CHART_CONFIG, width="stretch")
    st.caption(TRUNCATION_NOTE)

    section("Rank correlations", "Spearman ρ between yield and each measure across the listed schools. "
            "Descriptive only.")
    st.dataframe(correlations(inst), hide_index=True, width="stretch")

    section("HBCU and other medians")
    pool = ranked[(ranked.in_table2 | ranked.in_table8) & (ranked.yield_source != "none")]
    med = pd.DataFrame({
        "Measure": ["Yield"] + [MEASURES[m][0] for m in MEASURES],
        "HBCUs": [fmt_iyr(pool[pool.hbcu]["yield"].median())]
                 + [fmt_measure(pool[pool.hbcu][m].median(), MEASURES[m][1]) for m in MEASURES],
        "Other institutions": [fmt_iyr(pool[~pool.hbcu]["yield"].median())]
                              + [fmt_measure(pool[~pool.hbcu][m].median(), MEASURES[m][1]) for m in MEASURES],
    })
    st.dataframe(med, hide_index=True, width="stretch")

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
    st.plotly_chart(fig_field_top10(fields, field), config=CHART_CONFIG, width="stretch")
    summary = (fields.groupby("field").agg(HBCUs=("hbcu", "sum"), Listed=("hbcu", "size"), STEM=("is_stem", "first"))
               .reindex(order).reset_index().rename(columns={"field": "Field"}))
    summary["STEM"] = summary["STEM"].map({True: "Yes", False: "No"})
    st.caption("HBCUs in each field's top 10. Ties can make a list longer than 10.")
    st.dataframe(summary, hide_index=True, width="stretch")

# 4. Profile
SOURCE_LABEL = {"published": "NSF published", "computed": "reconstructed from IPEDS", "none": "not available"}
FLAG_LABEL = {"combined_campus": "combined campuses", "incomplete_years": "missing IPEDS years",
              "no_ipeds_match": "no IPEDS match"}

with tab_card:
    p = profile_facts(inst, fields, pick)
    kind = "an HBCU" if p["hbcu"] else "not an HBCU"
    if p["count"] is not None and p["iyr"] is not None:
        lead = (f"{p['display_name']} ({kind}) was the undergraduate school of {p['count']} Black research doctorate "
                f"recipients in 2010–20, rank {p['count_rank'] or '—'} by count. Its yield is {p['iyr']:.1f} PhDs per "
                f"100 Black bachelor's degrees ({SOURCE_LABEL[p['iyr_source']]}).")
    else:
        lead = (f"{p['display_name']} ({kind}) appears only in NSF's top-10 field lists, so it has no overall count "
                "or yield here.")
    section(p["display_name"], lead)
    flag = ", ".join(FLAG_LABEL[f] for f in p["iyr_flag"].split(";") if f)
    yield_note = SOURCE_LABEL[p["iyr_source"]]
    if p["iyr_rank_published"]:
        yield_note += f", NSF rank {p['iyr_rank_published']}"
    if flag:
        yield_note += f" · flag: {flag}"
    st.markdown("<div class='stats'>"
                + stat(f"{p['count']:,}" if p["count"] is not None else "—", "Black PhD recipients, 2010–20")
                + stat(f"#{p['count_rank']}" if p["count_rank"] else "—", "rank by count (NSF top 50)")
                + stat(fmt_iyr(p["iyr"]) if p["iyr"] is not None else "—", f"yield ({yield_note})")
                + stat(f"{p['black_ba']:,}" if p["black_ba"] is not None else "—", "Black bachelor's degrees, 2001–11 (IPEDS)")
                + "</div>", unsafe_allow_html=True)
    if p["iyr_published"] is not None and p["iyr_computed"] is not None:
        st.caption(f"NSF published {p['iyr_published']:.1f}; this dashboard's reconstruction gives "
                   f"{p['iyr_computed']:.2f}.")

    section("Top-10 field appearances")
    if p["field_appearances"]:
        st.dataframe(pd.DataFrame(p["field_appearances"], columns=["Field", "Rank in field", "Black PhD recipients"]),
                     hide_index=True, width="stretch")
    else:
        st.markdown("Not in any field's top 10.")

    section("Compared with the other listed schools", "Medians across the schools on NSF's count or yield lists.")
    st.dataframe(pd.DataFrame({
        "Measure": [MEASURES[m][0] for m in MEASURES],
        p["display_name"]: [fmt_measure(p["measures"][m]["value"], MEASURES[m][1]) for m in MEASURES],
        "HBCU median": [fmt_measure(p["measures"][m]["hbcu_median"], MEASURES[m][1]) for m in MEASURES],
        "Other median": [fmt_measure(p["measures"][m]["other_median"], MEASURES[m][1]) for m in MEASURES],
    }), hide_index=True, width="stretch")

# 5. Data & methods
with tab_about:
    v = national["validation"]
    off = validation[~validation.within_tol]
    xw = pd.read_csv(ROOT / "data" / "crosswalk.csv")
    judged = xw[(xw.confidence != "high") | xw.combined]
    section("Data & methods")
    st.markdown(f"""
**Sources**

- **Numerators:** NSF NCSES, [*Baccalaureate Origins of Underrepresented Minority Research Doctorate Recipients*
  (NSF 22-335)](https://ncses.nsf.gov/pubs/nsf22335), from the Survey of Earned Doctorates. Tables 1, 2, 3 and 8.
  Black or African American research doctorate recipients who were U.S. citizens or permanent residents, pooled 2010–20.
- **Denominators:** IPEDS Completions, award years 2001–2011 (files C2001_A to C2011_A, revised versions where they
  exist). Black bachelor's degrees: award level 5, first major, all fields (CIP 99). IPEDS changed its race
  categories during this period. The loader uses CRACE03+CRACE04 (2001–07), the derived DVCBKM+DVCBKW (2008–10)
  and CBKAAT (2011).
- **Institution measures** (around 2010): IPEDS IC2010, EF2010A, SFA0910, F0910 finance and EFIA2010 FTE; NSF HERD FY2010 R&D.

**Yield (institutional-yield ratio)**

NSF's definition, verbatim: "the number of 2010–20 Black doctorate recipients who received bachelor's degrees from an
institution divided by the number of bachelor's degrees awarded to Blacks 9 years earlier (2001–2011) from that same
institution," per 100. NSF published yield only for its top 50 (all 3.5 or higher, and only schools with 25 or more Black
doctorate recipients). For every other listed school, yield is **reconstructed from IPEDS** with the same formula, using
NSF's count as the numerator.

**Validation**

Running the same method on NSF's 50 published schools reproduces **{v['n_within']} of {v['n']}** within ±{v['tol']} points
(median difference {v['median_abs_diff']:.3f}). MIT's denominator comes out at 691, the number in NSF's footnote.
{"No school falls outside tolerance." if off.empty else f"{len(off)} schools fall outside tolerance and are listed below."}
In every chart, solid marks are NSF-published values and hollow marks are reconstructed.
""")
    with st.expander("Validation table: all 50 NSF-published schools"):
        st.dataframe(validation.rename(columns={"nsf_name": "Institution", "iyr_published": "NSF yield",
                                                "iyr_computed": "Reconstructed", "abs_diff": "Difference",
                                                "within_tol": "Within tolerance"}),
                     hide_index=True, width="stretch")
    st.markdown("**Matching NSF names to IPEDS**\n\nNSF lists abbreviated names with no IPEDS ID. Each of the 86 "
                "schools was matched against the 2011 IPEDS directory: 72 by exact name, plus these, resolved by "
                "hand and spot-checked:")
    st.table(pd.DataFrame({"IPEDS institution": (judged.ipeds_name + " (" + judged.state + ")").values,
                           "Decision": judged.note.values},
                          index=pd.Index(judged.nsf_name.values, name="NSF name")))
    st.markdown("""
**Caveats**

- **Selection.** Only schools on NSF's top-50 count, top-50 yield or top-10 field lists appear. The "what goes with
  yield" patterns describe this group and are not causal.
- **Pooled years.** Everything covers 2010–20 as one period. Public NSF tables don't give these counts by year.
- **Population.** U.S. citizens and permanent residents only. Carnegie classes are 2018 Basic, as in NSF's tables.
- **No field-level yield.** IPEDS bachelor's counts don't map onto doctoral fields, so field views show counts only.
- **Race shares** exclude students of unknown race, which lowers the Black share at some HBCUs.
- **NSF's query tool** (which might allow a by-year view) blocks automated access and wasn't used.

**What public data can't answer**

Why individual students did or didn't go on to a PhD; outcomes for students who started at one school and finished at
another; and year-by-year trends at the school level. Those need restricted SED microdata.

Built by Alton J. Henley.
""")
