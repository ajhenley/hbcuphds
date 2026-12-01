# HBCU PhD Origins — Design

Date: 2026-12-01
Author: Alton J. Henley (with Claude)
Status: draft for approval

## Intent

A public, interactive dashboard plus analysis notebook on where Black research-doctorate
recipients did their undergraduate degrees, and how HBCUs fit in that pipeline.

**Why:** a portfolio piece that shows serious data and analytics work. The main audience is
academics, so the piece succeeds or fails on its method (definitions, denominators, validation,
how it handles suppressed data), not on how it looks.

**The question it answers:** *HBCUs produce the most Black PhDs by count, yet selective,
predominantly white institutions turn a larger share of their Black graduates into PhDs.
Why does the ranking change when you switch from count to yield?* The gap between
count and yield is the finding. Howard's #1 count ranking carries the mission point. The
analysis does not hide or explain away the yield results.

It is a companion to the existing HBCU & R1 Benchmarking Dashboard
(https://github.com/ajhenley/hbcu-r1-dashboard) and should feel like a second piece in the same series.

## Goals

1. Show the count-vs-yield gap clearly and accurately for Black doctorate recipients, 2010–20.
2. Explore which institutional characteristics go along with high yield, using the institutions
   available in the public tables.
3. Show the STEM picture by broad field, where the public data allows it.
4. Give a profile for any listed institution (Howard by default).
5. Reproduce NSF's published yield figures independently from IPEDS, and report how closely they match.
6. Include a Data & methods view and a walkthrough notebook that let an academic reader check every number.

## Non-goals

- A causal analysis of what *makes* a school high-yield. The sample is truncated (only top-listed
  schools), so the analysis is descriptive.
- Covering Hispanic and AIAN recipients, even though NSF 22-335 includes them. These can come later.
- Getting restricted-use SED data (RDAS, licensed DRF). It takes too long for this project.
- Picking an official winner or "best HBCU."

## Anti-goals (would be a failure even if it works)

- **Reading as advocacy.** Showing only the count ranking, or framing the yield results as an attack to rebut.
- **Hiding the selection problem.** Fitting a regression on the top-50 lists without saying the sample is truncated.
- **Numbers that don't reconcile** with NSF's published tables, with no explanation.
- **Treating suppressed or missing values as zero.**

## Data

### Confirmed available (checked 2026-12-01)

NSF 22-335, *Baccalaureate Origins of Underrepresented Minority Research Doctorate Recipients*
(Aug 2022), https://ncses.nsf.gov/pubs/nsf22335. Each table has an Excel download at
`https://ncses.nsf.gov/pubs/nsf22335/assets/baccalaureate-origins-of-underrepresented-minority-research-doctorate-recipients/tables/nsf22335-tabNNN.xlsx`.
All tables cover U.S. citizens and permanent residents, pooled over 2010–20.

| Table | Content | Use |
|---|---|---|
| 1 | Baccalaureate origin by race × institution characteristics (no names) | National totals, HBCU share of all Black PhDs (confirm it has an HBCU breakdown) |
| 2 | Top 50 baccalaureate institutions of Black doctorate recipients: count, control, 2018 Carnegie, HBCU flag | Count ranking |
| 3 | Top 10 per broad field (life sci; phys & earth sci; math & CS; psych & soc sci; engineering; education; + others) | STEM by field |
| 8 | Top 50 by institutional-yield ratio (IYR), with count and IYR | Yield ranking, validation target |

Known totals (Table 2): 24,689 Black doctorate recipients. 21,851 had U.S. baccalaureate origins,
2,220 foreign, and 618 unreported. Howard is #1 with 403.

IYR (Table 8) = 2010–20 doctorate recipients ÷ the institution's bachelor's degrees conferred in 2001–11, × 100.
The values (MIT 11.9, Spelman 7.9) suggest the denominator is *Black* bachelor's degrees. **The builder
must confirm this from the report's technical notes before building on it.**

### Joined from other public sources

- **IPEDS completions**, 2001–2011 (`CYYYY_A`): Black bachelor's degrees (award level 5) per
  institution. These are the yield denominators and the validation inputs.
  *Watch out:* IPEDS changed its race/ethnicity categories between 2008 and 2011, so the column
  names and definitions for "Black" differ across these years. The pipeline has to map both schemes.
- **Institution characteristics**: IPEDS (HD, admissions, finance, enrollment by race), College
  Scorecard where it helps, and NSF HERD R&D. Candidate measures: admit rate, instructional
  spending per FTE, endowment per FTE, Black share of undergraduates, Pell share, total R&D,
  Carnegie class, control, HBCU flag. Use values from around the 2001–11 period where possible.
  The builder chooses the exact measures and years, and documents the choice.

### Computed yield (decided by Alton)

Table 8 is a cut-off list: it publishes IYR only for 50 schools, all at 3.5 or above. About 33 of the
Table 2 count top 50 are missing from it, including Howard, FAMU, NC A&T, Hampton, Jackson State,
UMD College Park and Florida. **The project computes IYR for every institution in the union of Tables 2
and 8** (numerator from the NSF count, denominator from IPEDS Black bachelor's degrees, 2001–11).

- **Validation justifies the computed values.** The same method is run on the 50 Table 8 schools, and
  the match against NSF's published IYR is reported in Data & methods.
- **Published vs. computed are always visibly different.** Every chart and table marks the two
  differently (for example, solid vs. hollow markers, and a "reconstructed from IPEDS" label). Where
  NSF published a value, it is the one shown, and the computed value appears beside it.
- **A computed value is flagged** if the validation shows it is unreliable for that school, or if
  the school's crosswalk case is a combined campus. Flagged values are shown with the flag, not dropped.
- **Howard's yield will be below 3.5, and it is shown openly.** This is consistent with the framing.
- Table 3 field-level schools that aren't in Table 2 or 8 do not get a computed IYR (no
  field-specific denominator). Field views are count-only.

### Name-to-UNITID crosswalk

NSF tables list abbreviated names ("U. Maryland, College Park") and no IPEDS UNITID. The project
needs a crosswalk (about 80 institutions in the union of Tables 2, 3 and 8), stored as a CSV in the
repo with a `confidence` and `note` column. **Process (Claude's call):** the builder matches each
school by name plus city/state against IPEDS HD and flags uncertain or combined-campus cases
("Texas A&M U., College Station and Health Science Center"). **Checkpoint:** Alton spot-checks the
flagged rows before validation and yield computation run. Every combined-campus decision is
documented in Data & methods.

### Pending check (Alton to do by hand)

Can the NSF SED interactive data tool (https://ncsesdata.nsf.gov/builder/sed, which blocks
automated access) select individual baccalaureate institutions and cross them with race and field?
- **If no (default assumption):** the project is a 2010–20 snapshot, as described here.
- **If yes:** add an HBCU-share-over-time trend and per-school time series as a later phase. That
  phase also needs its own suppression handling ("D" cells), since the tool suppresses small counts.

## Approaches considered

**How it's built**
1. **A sibling of the R1 dashboard (chosen).** Same stack (Python pipeline → processed CSVs →
   Streamlit + Plotly app → Jupyter walkthrough), same typeface (Public Sans, bundled), same
   three-color palette, same layout. It reuses the IPEDS loading helpers and makes a coherent pair of portfolio pieces.
2. *Quarto site:* academics know the format well, but it breaks the visual match with the first piece and adds a second toolchain.
3. *New tabs in the R1 dashboard:* the least work, but it buries a separate question inside a different piece.

**How deep the analysis goes**
1. *Descriptive shares only:* already done by others.
2. **Normalized by Black bachelor's degrees (chosen):** answers whether the pipeline is large because the schools are large.
3. *Causal / explanatory models:* not feasible with truncated, pooled public data.

**Framing**
- *Defend the HBCU pipeline:* rejected, because it reads as advocacy to an academic audience.
- **Explain the gap between count and yield (chosen).**

## Views

1. **Count vs. yield.** The headline. Each listed institution is plotted with count on one axis and
   IYR on the other, HBCUs highlighted. A companion slope chart or paired ranking shows the reordering
   (19 HBCUs in the count top 50 vs. 7 in the yield top 50). The national HBCU share is shown as context.
2. **What goes with yield.** Scatter plots of IYR against each institutional measure, HBCU vs. non-HBCU
   marked, with a visible note on the sample truncation. Any summary statistic is labeled descriptive.
3. **STEM by field.** Top 10 by field from Table 3, showing where HBCUs dominate and where they don't
   (engineering is the only field where non-HBCUs outnumber HBCUs in the top 10).
4. **Institution profile.** For any listed school: count, rank, IYR (NSF-published and/or computed, labeled), field appearances,
   characteristics vs. HBCU and non-HBCU medians. Howard by default.
5. **Data & methods.** Sources with links, definitions, the IYR formula, crosswalk decisions, the
   validation result, the truncation and suppression caveats, and what public data can't answer.

## Validation

- Recompute IYR from IPEDS Black bachelor's degrees (2001–11) for every Table 8 institution and
  compare with NSF's figures. Report the match rate and every institution off by more than a set
  tolerance (builder proposes the tolerance), with likely reasons (campus combining, race-category change).
- Check that the pipeline's counts match Tables 2 and 3 exactly. They come straight from the
  source, so any mismatch is a parsing bug.

## Repo and deliverables

- New repo `hbcu-phd-origins`, laid out like `hbcu-r1-dashboard`: `pipeline/build_data.py`,
  `data/raw/` (git-ignored, except the small NSF xlsx files and the crosswalk, which are committed),
  `data/processed/`, `app.py`, `static/` (fonts, CSS), `.streamlit/config.toml`,
  `notebooks/` (analysis notebook + WALKTHROUGH.md), README with method and design notes.
- Deploys to Streamlit Community Cloud, like the R1 dashboard.
- Local project folder: `/Volumes/Nevvie/Library/Dropbox/hbcuphds`.

## Decided by Alton

- Approach 1 (sibling Streamlit dashboard), analysis depth 2 (normalized yield), and the
  count-vs-yield framing.
- Audience: academics. Purpose: show serious analytics capability.
- Compute IYR from IPEDS for all listed schools (including Howard), validated against Table 8 and visibly distinguished from NSF-published values.

## Claude's calls (open to correction)

- Black recipients only. Pooled 2010–20 snapshot unless the query-tool check says otherwise.
- The five views above and their order.
- Validation against NSF Table 8 as the rigor anchor, mirroring the ACE check in the R1 project.
- Repo name.
- Crosswalk process: builder matches by name + city/state and flags uncertain rows; Alton spot-checks the flagged rows.
- Field views (Table 3) are count-only; no field-level yield.

## Left to the builder

- Exact institutional measures and their years. Chart types within each view.
- How to handle combined-campus crosswalk cases (documented in methods).
- Validation tolerance.
- Whether to reuse code from the R1 repo by copying or by a shared module (copying is fine).
