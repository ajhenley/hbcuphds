# HBCU PhD Origins Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Streamlit dashboard and walkthrough notebook showing where Black research-doctorate recipients (2010–20) got their bachelor's degrees. It contrasts count (where HBCUs lead) with institutional yield (where selective PWIs lead), using yield values recomputed from IPEDS and validated against NSF.

**Architecture:** A Python pipeline in focused modules (NSF table parsing, IPEDS loading, crosswalk, yield computation, institution characteristics) writes processed CSVs. `app.py` reads only those CSVs and renders five tabs. The layout copies the sibling repo `hbcu-r1-dashboard`.

**Tech Stack:** Python 3.12, pandas ≥2.0, openpyxl, plotly ≥5.20, streamlit ≥1.51, pytest, jupyterlab.

**Spec:** `docs/superpowers/specs/2026-12-01-hbcu-phd-origins-design.md`. Read it before starting any task.

**Reference repo:** clone `https://github.com/ajhenley/hbcu-r1-dashboard` into a scratch directory. Copy files from it where a task says so.

## Global Constraints

- Repo root is `/Volumes/Nevvie/Library/Dropbox/hbcuphds` (GitHub name `hbcu-phd-origins`). Run `git init` in Task 1.
- Scope: Black or African American doctorate recipients, U.S. citizens and permanent residents, pooled 2010–20.
- Numerators come from NSF 22-335 Tables 1, 2, 3 and 8. Excel URL pattern: `https://ncses.nsf.gov/pubs/nsf22335/assets/baccalaureate-origins-of-underrepresented-minority-research-doctorate-recipients/tables/nsf22335-tabNNN.xlsx`.
- IYR = 2010–20 Black doctorate recipients ÷ the institution's Black bachelor's degrees, award years 2001–2011 (IPEDS files `C2001_A` … `C2011_A`), × 100.
- A missing value is never zero. Suppressed, unpublished or uncomputable values stay `NaN` and render as "—", with the reason stated.
- NSF-published values are always shown as solid markers. Computed values are hollow markers labeled "reconstructed from IPEDS". Where both exist, the NSF value is the primary figure.
- Palette (from the R1 app): `FOCUS="#2a78d6"` marks the selected school, `REFERENCE="#eb6834"` marks HBCUs, `PEER="#a9b0ba"` marks non-HBCUs, `INK="#1b2433"`, `GRID="#e6eaef"`. Typeface: Public Sans, bundled in `static/fonts/` (copied from the reference).
- Field views are count-only. There is no field-level yield.
- Any analysis across characteristics is labeled descriptive and carries the truncation note (Task 6).
- Commit message trailer: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`

## Review Focus

1. **A listed school with no crosswalk match, or no IPEDS rows:** it still appears with its count, its computed IYR shows "—" with reason `no_ipeds_match`, and nothing crashes. *Owner: Task 4 (`test_unmatched_school_has_nan_iyr_and_reason`).*
2. **A school missing one or more IPEDS years in 2001–2011** (non-reporting, merger, opened later): the denominator is not silently undercounted. Its IYR is computed from the years present and flagged `incomplete_years`. *Owner: Task 4 (`test_missing_year_flags_incomplete`).*
3. **NSF strings with stray whitespace or footnote letters** ("Life sciencesa", "Psychology and social sciences ", "Baccalaureate institution "): names and fields normalize, so the same school joins across Tables 2, 3 and 8. *Owner: Task 2 (`test_field_names_strip_footnote_letters`, `test_names_join_across_tables`).*
4. **Combined-campus NSF entries** ("Texas A&M U., College Station and Health Science Center"): the denominator sums every mapped UNITID, and the value is flagged `combined_campus`. *Owner: Task 4 (`test_combined_campus_sums_unitids`).*
5. **A profile for a school that appears only in Table 3** (no overall rank, no IYR): the profile renders its field appearances with "—" for rank and yield. *Owner: Task 7 (`test_profile_table3_only_school`).*

---

### Task 1: Repo scaffold and NSF source data

**Files:**
- Create: `.gitignore`, `.python-version`, `requirements.txt`, `requirements-notebook.txt`, `Procfile`, `.streamlit/config.toml`, `static/fonts/*`, `static/style.css` (all copied from the reference repo, then edited as noted)
- Create: `data/raw/nsf/nsf22335-tab001.xlsx`, `-tab002.xlsx`, `-tab003.xlsx`, `-tab008.xlsx` (committed)
- Create: `data/raw/nsf/SOURCES.md`
- Create: `tests/__init__.py`, `pipeline/__init__.py`, `pytest.ini` (`testpaths = tests`, `pythonpath = .`)

- [ ] **Step 1:** Run `git init`. Copy the files listed above from the reference repo. Add `openpyxl` and `pytest` to `requirements.txt`. In `.gitignore`, keep ignoring `data/raw/*.csv` and `*.zip`, but **not** `data/raw/nsf/*.xlsx`.
- [ ] **Step 2:** Download the four NSF xlsx files into `data/raw/nsf/`.
- [ ] **Step 3: Confirm the IYR denominator.** Read the NSF 22-335 report text and technical notes at https://ncses.nsf.gov/pubs/nsf22335 (also the Table 8 footnote "a" in the PDF or HTML). Record in `SOURCES.md` the exact denominator definition, quoted verbatim: Black bachelor's or all bachelor's, and which award years. **If it is not Black bachelor's for 2001–2011, stop and report back before Task 3.** Every downstream number depends on it.
- [ ] **Step 4:** Open Table 1 and record in `SOURCES.md` whether it breaks out HBCU vs. non-HBCU baccalaureate origin for Black recipients. Task 2 branches on this.
- [ ] **Step 5:** Verify: `pip install -r requirements.txt && pytest` runs and collects 0 tests without error.
- [ ] **Step 6:** Commit: `chore: scaffold repo and add NSF 22-335 source tables`.

### Task 2: Parse NSF tables

**Files:**
- Create: `pipeline/nsf_tables.py`
- Test: `tests/test_nsf_tables.py`

**Interfaces:**
- Produces:
  - `normalize_name(s: str) -> str`: strips whitespace and NBSP, collapses internal spaces.
  - `parse_count_table(path) -> pd.DataFrame` (Table 2). Columns `nsf_name, rank, count, control, carnegie_2018, hbcu(bool)`. The summary rows go to `.attrs["totals"] = {"all": int, "us": int, "foreign": int, "unreported": int}`.
  - `parse_field_table(path) -> pd.DataFrame` (Table 3). Columns `field, nsf_name, rank, count, control, carnegie_2018, hbcu`.
  - `parse_yield_table(path) -> pd.DataFrame` (Table 8). Columns `nsf_name, rank, count, iyr_published, control, carnegie_2018, hbcu`.
  - `parse_national(path_tab1, counts: pd.DataFrame) -> dict`: keys `us_total, hbcu_total, hbcu_share, basis`. `basis` is `"table1"` when Table 1 has an HBCU breakdown, else `"top50_lower_bound"` (the sum of HBCU counts in Table 2 ÷ U.S. total).
  - `STEM_FIELDS: list[str]`: life sciences; physical sciences and earth sciences; mathematics and computer sciences; engineering. Spell these exactly as normalized from Table 3.

- [ ] **Step 1: Write the failing tests** (they run against the committed real files):

```python
def test_count_table_totals_and_top():
    t = parse_count_table(TAB2)
    assert t.attrs["totals"] == {"all": 24689, "us": 21851, "foreign": 2220, "unreported": 618}
    howard = t[t.nsf_name == "Howard U."].iloc[0]
    assert (howard["rank"], howard["count"], howard["hbcu"]) == (1, 403, True)
    assert len(t) >= 50 and t.hbcu.sum() == 19

def test_yield_table():
    y = parse_yield_table(TAB8)
    assert len(y) == 50 and y.hbcu.sum() == 7
    assert y.iloc[0][["nsf_name", "iyr_published"]].tolist() == ["Massachusetts Institute of Technology", 11.9]

def test_field_names_strip_footnote_letters():
    f = parse_field_table(TAB3)
    assert "Life sciences" in set(f.field)
    assert not any(x.endswith(("sciencesa", "sciencesb")) or x != x.strip() for x in f.field)
    assert set(STEM_FIELDS) <= set(f.field)

def test_engineering_only_field_non_hbcu_majority():
    f = parse_field_table(TAB3)
    majority_non_hbcu = {fld for fld, g in f.groupby("field") if (~g.hbcu).sum() > g.hbcu.sum()}
    assert majority_non_hbcu == {"Engineering"}

def test_names_join_across_tables():
    assert {"Spelman C.", "Howard U.", "Xavier U. Louisiana"} <= set(parse_count_table(TAB2).nsf_name) & set(parse_field_table(TAB3).nsf_name)
```

Add `test_parse_national` asserting `0 < hbcu_share < 1` and that `basis` matches what Task 1 Step 4 recorded.

- [ ] **Step 2:** Run `pytest tests/test_nsf_tables.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement with `openpyxl` (read-only) or `pd.read_excel(header=None)`. Locate the header row by the cell `"Rank"`. Rows whose rank is `"na"` are section or summary rows. Strip a trailing single footnote letter from section labels only when the label minus that letter matches a known field name.
- [ ] **Step 4:** Run the tests. Expected: PASS. If `test_engineering_only_field_non_hbcu_majority` fails, check whether the data or the spec claim is wrong, and report it instead of editing the test.
- [ ] **Step 5:** Commit: `feat: parse NSF 22-335 tables`.

### Task 3: IPEDS Black bachelor's loader

**Files:**
- Create: `pipeline/ipeds.py` (copy `_clean_cols`, `_read_ipeds`, `_files`, `_num` from the reference `pipeline/build_data.py`)
- Test: `tests/test_ipeds.py`

**Interfaces:**
- Produces:
  - `black_bachelors(df: pd.DataFrame, year: int) -> pd.DataFrame`: columns `unitid, year, black_ba`. Takes one cleaned completions frame.
  - `load_black_bachelors(raw_dir: Path, years=range(2001, 2012)) -> pd.DataFrame`: same columns, all years.
  - `RAW = ROOT / "data" / "raw"`

Filter: `AWLEVEL == 5` (bachelor's), `MAJORNUM == 1`, `CIPCODE == 99` (all-fields total). The Black column scheme changed across 2001–2011. Pick the first scheme present, in this order:
1. Derived transitional `DVCBKM + DVCBKW` (2008–2010, combines old and new reporting)
2. New `CBKAAT`, or `CBKAAM + CBKAAW`
3. Old `CRACE03 + CRACE04` (Black non-Hispanic men and women)

- [ ] **Step 1: Write failing tests** with synthetic frames, one for each scheme:

```python
def test_old_scheme():
    df = frame(UNITID=[1], AWLEVEL=[5], MAJORNUM=[1], CIPCODE=["99"], CRACE03=[4], CRACE04=[6])
    assert black_bachelors(df, 2003).black_ba.tolist() == [10]

def test_transitional_prefers_derived():
    df = frame(UNITID=[1], AWLEVEL=[5], MAJORNUM=[1], CIPCODE=["99"], DVCBKM=[3], DVCBKW=[5], CBKAAM=[1], CBKAAW=[1], CRACE03=[2], CRACE04=[2])
    assert black_bachelors(df, 2009).black_ba.tolist() == [8]

def test_new_scheme_total():
    df = frame(UNITID=[1], AWLEVEL=[5], MAJORNUM=[1], CIPCODE=["99.0000"], CBKAAT=[12])
    assert black_bachelors(df, 2011).black_ba.tolist() == [12]

def test_filters_level_and_major():
    df = frame(UNITID=[1, 1, 1], AWLEVEL=[5, 7, 5], MAJORNUM=[1, 1, 2], CIPCODE=["99"]*3, CBKAAT=[12, 99, 99])
    assert black_bachelors(df, 2011).black_ba.tolist() == [12]
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Raise `ValueError(f"no Black column scheme in {year}")` when none of the three schemes is present.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5: Real-data check.** Download `C2001_A` … `C2011_A` (zips from `https://nces.ed.gov/ipeds/datacenter/data/C{YYYY}_A.zip`) into `data/raw/`. Prefer `_rv` files. Run `python -c "from pipeline.ipeds import *; d=load_black_bachelors(RAW); print(d.groupby('year').black_ba.sum())"`. Expected: 11 years, national totals rising over the decade, roughly 110k–165k per year. A year far off means the wrong scheme was picked. Compare against the IPEDS data dictionary for that year and fix it.
- [ ] **Step 6:** Commit: `feat: load IPEDS Black bachelor's 2001-2011`.

### Task 4: Crosswalk and computed yield, with validation

**Files:**
- Create: `pipeline/crosswalk.py`, `pipeline/yield_calc.py`, `data/crosswalk.csv` (committed)
- Test: `tests/test_crosswalk.py`, `tests/test_yield_calc.py`

**Interfaces:**
- Consumes: Task 2 parsers, Task 3 `load_black_bachelors`.
- Produces:
  - `draft_crosswalk(nsf_names: list[str], hd: pd.DataFrame) -> pd.DataFrame`. Columns `nsf_name, unitid, ipeds_name, city, state, confidence ("high"|"check"), combined(bool), note`. There can be several rows per `nsf_name` when it is combined. Matching uses expanded abbreviations ("U." → University, "C." → College) plus the location after the comma, with fuzzy matching via `difflib`. `confidence="check"` unless the name match is exact after expansion and the result is unique.
  - `load_crosswalk(path) -> pd.DataFrame`. Validates: every row has an int unitid or is explicitly `unitid=""` with a note. No unitid maps to two different `nsf_name`s.
  - `compute_iyr(counts: pd.DataFrame, xwalk: pd.DataFrame, ba: pd.DataFrame, years=range(2001, 2012)) -> pd.DataFrame`. Columns `nsf_name, count, black_ba_2001_11, years_present, iyr_computed, flag`. `flag` is a `;`-joined subset of `no_ipeds_match, incomplete_years, combined_campus`, or `""`.
  - `validate(computed: pd.DataFrame, published: pd.DataFrame, tol: float) -> tuple[pd.DataFrame, dict]`. Per-school columns `nsf_name, iyr_published, iyr_computed, abs_diff, within_tol`. The summary dict has `n, n_within, tol, median_abs_diff`.
  - `TOLERANCE = 0.2`: IYR points, about rounding plus small IPEDS revisions. Adjust only with a written reason in `SOURCES.md`.

- [ ] **Step 1: Write failing tests** (synthetic):

```python
def test_iyr_formula():
    out = compute_iyr(counts(("A", 50)), xw(("A", 1)), ba({1: [100]*11}))
    assert out.iyr_computed.iloc[0] == pytest.approx(50 / 1100 * 100)

def test_unmatched_school_has_nan_iyr_and_reason():
    out = compute_iyr(counts(("A", 50)), xw(("A", None)), ba({}))
    assert np.isnan(out.iyr_computed.iloc[0]) and "no_ipeds_match" in out.flag.iloc[0]

def test_missing_year_flags_incomplete():
    out = compute_iyr(counts(("A", 50)), xw(("A", 1)), ba({1: [100]*10}))
    assert out.years_present.iloc[0] == 10 and "incomplete_years" in out.flag.iloc[0]

def test_combined_campus_sums_unitids():
    out = compute_iyr(counts(("A", 60)), xw(("A", 1), ("A", 2), combined=True), ba({1: [50]*11, 2: [50]*11}))
    assert out.black_ba_2001_11.iloc[0] == 1100 and "combined_campus" in out.flag.iloc[0]

def test_validate_flags_outside_tolerance():
    _, s = validate(df(nsf_name=["A","B"], iyr_computed=[5.0, 6.0]), df(nsf_name=["A","B"], iyr_published=[5.1, 7.0]), tol=0.2)
    assert (s["n"], s["n_within"]) == (2, 1)
```

Add `test_load_crosswalk_rejects_duplicate_unitid`.

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement both modules.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Build the draft crosswalk for the union of `nsf_name`s from Tables 2, 3 and 8 against the newest `HD` file, plus `HD2011` for schools that later merged or renamed. Write `data/crosswalk.csv`. Hand-resolve every `check` row you can, with a `note`.
- [ ] **Step 6: CHECKPOINT. Stop and ask Alton** to spot-check the rows still marked `check` and every `combined=True` row. Show them as a short table. Do not run Step 7 until Alton confirms.
- [ ] **Step 7: Real validation.** Run `compute_iyr` on Table 8 schools and `validate` against `iyr_published`. Expected: `n == 50`, and `n_within / n ≥ 0.9`. If it's lower, examine the misses: wrong year window (try 2000–2010, record which matches better), denominator definition, or crosswalk. Don't widen the tolerance to pass. Record the final summary in `SOURCES.md`.
- [ ] **Step 8:** Commit: `feat: crosswalk, computed IYR, validation against NSF Table 8`.

### Task 5: Institution characteristics and build orchestration

**Files:**
- Create: `pipeline/characteristics.py`, `pipeline/build_data.py`
- Create: `data/processed/institutions.csv`, `fields.csv`, `validation.csv`, `national.json` (committed)
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: everything above.
- Produces:
  - `build_characteristics(unitids: set[int], raw: Path) -> pd.DataFrame`. Columns `unitid, admit_rate, black_share_ug, pell_share, instr_spend_per_fte, endowment_per_fte, rd_total_k`, each from around 2010 (the builder picks exact IPEDS/HERD files and variables and documents them in `SOURCES.md`). A measure that's unavailable for a school is NaN. For a combined-campus entry, sum the counts and dollars first, then compute the rates and per-FTE values.
  - `institutions.csv`, one row per `nsf_name` in the union of Tables 2 and 8 (plus Table-3-only schools with count fields NaN). Columns: `nsf_name, display_name, unitid, hbcu, control, carnegie_2018, count, count_rank, iyr_published, iyr_rank_published, iyr_computed, iyr_flag, in_table2, in_table8`, plus the characteristic columns.
  - `fields.csv`: Table 3 rows plus `is_stem`.
  - `validation.csv`: the output of `validate`.
  - `national.json`: the output of `parse_national`, plus Table 2 totals, the validation summary, and the build date.
  - `python pipeline/build_data.py` runs end to end and prints a short per-step summary, like the reference.

- [ ] **Step 1: Write failing tests** against the built outputs:

```python
def test_institutions_shape():
    i = pd.read_csv(PROCESSED / "institutions.csv")
    assert i.nsf_name.is_unique
    assert i.in_table2.sum() >= 50 and i.in_table8.sum() == 50
    h = i[i.nsf_name == "Howard U."].iloc[0]
    assert h.count == 403 and np.isnan(h.iyr_published) and 0 < h.iyr_computed < 3.5

def test_no_zero_filled_missing():
    i = pd.read_csv(PROCESSED / "institutions.csv")
    assert not ((i.iyr_computed == 0) & i.iyr_flag.fillna("").str.contains("no_ipeds_match")).any()
```

Note: if Howard's computed IYR is ≥ 3.5, NSF's list cutoff and our reconstruction disagree. Stop and report. Do not edit the test.

- [ ] **Step 2:** Run. Expected: FAIL (no outputs yet).
- [ ] **Step 3:** Implement `characteristics.py` and `build_data.py`. Run `python pipeline/build_data.py`.
- [ ] **Step 4:** Run `pytest`. Expected: all PASS.
- [ ] **Step 5:** Commit: `feat: build processed data`.

### Task 6: App views 1–3 (count vs. yield, what goes with yield, STEM)

**Files:**
- Create: `app.py`, `app_helpers.py` (pure functions: formatting, figure builders, `base_layout` copied from the reference)
- Test: `tests/test_app.py` (uses `streamlit.testing.v1.AppTest`), `tests/test_app_helpers.py`

**Interfaces:**
- Consumes: the processed files from Task 5 only.
- Produces (in `app_helpers.py`):
  - `yield_value(row) -> tuple[float|None, str]`: returns `(value, "published"|"computed"|"none")`. Prefers published.
  - `fig_count_vs_yield(inst, focus: str) -> go.Figure`: scatter, x = count, y = yield. Solid markers for published, hollow for computed. Color by HBCU via the palette. The focus school is in FOCUS. Hover shows name, count, both IYRs and the flag.
  - `fig_rank_shift(inst) -> go.Figure`: paired count-rank vs. yield-rank slope chart for schools in both rankings, with the headline counts "19 HBCUs in count top 50 → 7 in yield top 50" computed from the data, not hardcoded.
  - `fig_yield_vs(inst, measure: str) -> go.Figure`: scatter of IYR against one characteristic.
  - `fig_field_top10(fields, field: str) -> go.Figure`
  - `TRUNCATION_NOTE: str`, verbatim: "These schools are here because they appear on NSF's top-50 count or top-50 yield lists, not as a random sample. Patterns describe this group only and are not causal."

Tabs, in order: "Count vs. yield", "What goes with yield", "STEM by field", "Profile: {school}", "Data & methods". A sidebar school picker defaults to "Howard U.". The national HBCU share shows as a fact tile on tab 1. If `basis == "top50_lower_bound"`, the tile is labeled "at least".

- [ ] **Step 1: Write failing tests:**

```python
def test_yield_value_prefers_published():
    assert yield_value({"iyr_published": 7.9, "iyr_computed": 7.8}) == (7.9, "published")
    assert yield_value({"iyr_published": np.nan, "iyr_computed": 2.1}) == (2.1, "computed")
    assert yield_value({"iyr_published": np.nan, "iyr_computed": np.nan}) == (None, "none")

def test_count_vs_yield_marker_styles():
    fig = fig_count_vs_yield(INST, "Howard U.")
    # traces for computed values use open markers
    assert any("open" in str(t.marker.symbol) for t in fig.data)

def test_app_tabs_render():
    at = AppTest.from_file("app.py").run(timeout=30)
    assert not at.exception
    assert [t.label for t in at.tabs][:3] == ["Count vs. yield", "What goes with yield", "STEM by field"]
    assert any(TRUNCATION_NOTE in m.value for m in at.markdown + at.caption)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Pull CSS and fonts in the same way as the reference app.
- [ ] **Step 4:** Run `pytest`. Expected: PASS. Then run `streamlit run app.py` and look at each tab. Check that the hover detail is right and the hollow and solid markers are distinguishable.
- [ ] **Step 5:** Commit: `feat: count-vs-yield, yield correlates, STEM views`.

### Task 7: App views 4–5 (profile, data & methods)

**Files:**
- Modify: `app.py`, `app_helpers.py`
- Test: `tests/test_app.py`

**Interfaces:**
- Produces: `profile_facts(inst, fields, name) -> dict`. Keys: `count, count_rank, iyr, iyr_source, iyr_flag, field_appearances: list[tuple[field, rank, count]]`, plus each characteristic with its HBCU median and non-HBCU median. Missing values are `None`.

The methods tab covers: sources with links (NSF 22-335 tables, IPEDS files and years, characteristic sources from `SOURCES.md`); the IYR formula and the verbatim NSF denominator definition from Task 1; the validation summary and a table of every school outside tolerance; crosswalk decisions for combined and `check` rows; caveats (truncation, pooled years, U.S. citizens/PR only, 2018 Carnegie, no field-level yield, NSF query tool not used); and "What public data can't answer".

- [ ] **Step 1: Write failing tests:**

```python
def test_profile_howard():
    p = profile_facts(INST, FIELDS, "Howard U.")
    assert p["count"] == 403 and p["count_rank"] == 1 and p["iyr_source"] == "computed"
    assert len(p["field_appearances"]) >= 6

def test_profile_table3_only_school():
    name = next(n for n in FIELDS.nsf_name.unique() if n not in set(INST[INST.in_table2 | INST.in_table8].nsf_name))
    p = profile_facts(INST, FIELDS, name)
    assert p["count_rank"] is None and p["iyr"] is None and p["field_appearances"]

def test_methods_tab_shows_validation():
    at = AppTest.from_file("app.py").run(timeout=30)
    assert "Data & methods" in [t.label for t in at.tabs]
    assert any("reconstructed from IPEDS" in m.value for m in at.markdown)
```

- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `pytest`. Expected: PASS. Check visually in `streamlit run app.py`, including picking a Table-3-only school.
- [ ] **Step 5:** Commit: `feat: profile and data & methods views`.

### Task 8: Notebook, README, deploy readiness

**Files:**
- Create: `notebooks/hbcu_phd_origins_analysis.ipynb`, `notebooks/WALKTHROUGH.md`, `README.md`

- [ ] **Step 1:** The notebook follows the reference notebook's arc:
  1. Load the NSF tables and IPEDS data.
  2. Build the crosswalk and compute IYR.
  3. Validate against Table 8 (the rigor anchor, shown prominently).
  4. Findings: count vs. yield, rank shift, characteristics (with the truncation note), STEM by field.
  5. End with a `profile(name)` function.

  Save it with outputs. It imports from `pipeline/` rather than duplicating the logic.
- [ ] **Step 2:** The README mirrors the reference sections: the question, the views, the notebook, run locally, deploy (Streamlit Community Cloud), refresh data, method notes (including the validation result and the IYR definition), and design notes (palette meaning: orange = HBCU; solid = NSF-published, hollow = reconstructed). End with "Built by Alton J. Henley."
- [ ] **Step 3:** Verify: start from a fresh venv and run `pip install -r requirements.txt && pytest && streamlit run app.py`. The app starts using only committed files. Run the notebook top to bottom (`jupyter nbconvert --execute --to notebook --inplace`) without errors.
- [ ] **Step 4:** Commit: `docs: notebook, walkthrough, README`.
