# HBCU PhD Origins: Count vs. Yield

**Where did Black PhDs go to college, and why does the answer depend on how you count?**

HBCUs produce the most Black research doctorate recipients: 19 of the top 50 undergraduate origins by count, and 25.7% of all Black PhD recipients with U.S. bachelor's degrees (2010–20). Ranked by *yield* (PhDs per 100 Black bachelor's degrees), only 7 of the top 50 are HBCUs. Selective, well-endowed schools turn a larger share of their much smaller number of Black graduates into PhDs. This dashboard shows both rankings and what goes with high yield, using public federal data.

It's a companion to the [HBCU & R1 Benchmarking Dashboard](https://github.com/ajhenley/hbcu-r1-dashboard).

Live on streamlit [here](https://hbcuphds.streamlit.app/).

## Views

- **Count vs. yield.** Every listed school plotted by count and yield, plus the same 50 schools reranked by yield. Solid marks are NSF-published yields. Hollow marks are yields reconstructed from IPEDS for schools NSF didn't list.
- **What goes with yield.** Yield against admit rate, Black share of undergraduates, Pell share, instruction spending and endowment per student, and R&D (all around 2010), with rank correlations and HBCU vs. other medians.
- **STEM by field.** NSF's top 10 origins in each broad field (counts only).
- **Profile.** Any listed school: count, rank, yield and its source, field appearances, and measures against the HBCU and other medians. Howard by default.
- **Data & methods.** Sources, the yield definition, validation, crosswalk decisions and caveats.

Built by Alton J. Henley.

## Analysis notebook

`notebooks/hbcu_phd_origins_analysis.ipynb` walks through the analysis from raw files to findings. `notebooks/WALKTHROUGH.md` summarizes it. The saved copy includes outputs. To rerun it you need the raw files (see *Refresh the data*):

```bash
pip install -r requirements-notebook.txt
jupyter lab notebooks/hbcu_phd_origins_analysis.ipynb
```

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
pytest            # 58 tests: parsers, IPEDS loader, yield, validation, build outputs, app
```

The processed data in `data/processed/` is committed, so the app runs immediately.

## Deploy

**Streamlit Community Cloud:** push to GitHub, choose New app at share.streamlit.io, and set `app.py` as the entry point. The `Procfile` and `.python-version` (3.12) also support Heroku.

## Refresh the data

1. NSF tables are committed in `data/raw/nsf/`.
2. Download the IPEDS files into `data/raw/ipeds/` from `https://nces.ed.gov/ipeds/datacenter/data/{FILE}.zip` and unzip them:
   - `C2001_A` through `C2011_A` (completions)
   - `HD2011`, `IC2010`, `EF2010A`, `SFA0910`, `F0910_F1A`, `F0910_F2`, `EFIA2010`, `FLAGS2010`
3. Download HERD FY2010 into `data/raw/herd/` from `https://ncses.nsf.gov/821/assets/0/files/higher_education_r_and_d_2010.zip`.
4. Run `python pipeline/build_data.py`. It prints the validation result as it goes.

Revised (`_rv`) IPEDS files are used where they exist. Raw IPEDS and HERD files are git-ignored because they're large.

## Method notes

- **Yield (institutional-yield ratio)** follows NSF's definition: "the number of 2010–20 Black doctorate recipients who received bachelor's degrees from an institution divided by the number of bachelor's degrees awarded to Blacks 9 years earlier (2001–2011) from that same institution," × 100.
- **Black bachelor's** = IPEDS award level 5, first major, CIP 99. Race columns: CRACE03+CRACE04 (2001–07), DVCBKM+DVCBKW (2008–10), CBKAAT (2011).
- **Validation.** The reconstruction reproduces all 50 of NSF's published yields within ±0.2 points (median difference 0.025). MIT's denominator is 691, matching NSF's footnote. Details are in `data/raw/nsf/SOURCES.md`.
- **Reconstructed yields** are shown for listed schools NSF didn't publish (it published only its top 50, all at 3.5 or higher). They're always marked as reconstructed.
- **Crosswalk.** `data/crosswalk.csv`: 72 exact matches against IPEDS HD2011, plus 15 resolved by hand with notes. Two NSF entries combine campuses (Penn State with Hershey; Texas A&M with its Health Science Center) and are flagged.
- **Caveats.** Only schools on NSF's lists appear, so the "what goes with yield" patterns are descriptive, not causal. All counts are pooled 2010–20. The population is U.S. citizens and permanent residents. There's no field-level yield.

## Design notes

Type is Public Sans (bundled under the SIL Open Font License), matching the R1 dashboard. Colors: **orange = HBCU**, **gray = other institutions**, **blue ring = the selected school**. **Solid marks = NSF-published values; hollow marks = reconstructed from IPEDS.** Every chart has hover detail, and the count-vs-yield view includes a table.
