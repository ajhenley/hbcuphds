# Source notes

## NSF 22-335 tables (committed here)

*Baccalaureate Origins of Underrepresented Minority Research Doctorate Recipients*, NCSES, Aug 2022.
https://ncses.nsf.gov/pubs/nsf22335. Downloaded 2026-12-01:

- `nsf22335-tab001.xlsx`: baccalaureate origin by race × institution characteristics
- `nsf22335-tab002.xlsx`: top 50 baccalaureate institutions of Black doctorate recipients, 2010–20
- `nsf22335-tab003.xlsx`: top 10 by broad field
- `nsf22335-tab008.xlsx`: top 50 by institutional-yield ratio (IYR)

## IYR definition (Table 8, footnote a, verbatim)

> The institutional-yield ratio is defined as the number of 2010–20 Black doctorate recipients who received
> bachelor's degrees from an institution divided by the number of bachelor's degrees awarded to Blacks 9 years
> earlier (2001–2011) from that same institution. The ratio is expressed as the number of Black doctorates per
> 100 bachelor's degrees awarded to Black students. For example, 82 Black doctorate recipients over the 2010–20
> period reported earning bachelor's degrees from the Massachusetts Institute of Technology (MIT), and a total of
> 691 Black students earned bachelor's degrees from MIT between 2001 and 2011.

Table 8 notes (verbatim):

> Includes only U.S. citizens and permanent residents. The 2010–20 rankings are based on unrounded
> institutional-yield ratios. Includes only baccalaureate-awarding institutions in the United States with 25 or
> more Black graduates later awarded research doctorates and reported bachelor's graduation counts to IPEDS from 2001–11.

Source: SED, plus NCES IPEDS Completions Survey ("downloaded from the IPEDS Data Center").

**Confirmed:** the denominator is Black bachelor's degrees, 2001–2011, from IPEDS Completions. Validation anchor:
MIT = 691.

## Table 1: HBCU breakdown

Table 1 has a row "Historically Black colleges and universities". 25.7% of U.S.-origin Black doctorate
recipients (21,851) have HBCU baccalaureate origins. → `parse_national` basis = `"table1"`.

## Validation of reconstructed IYR (2026-12-01)

The IYR method was rerun on the 50 Table 8 institutions using the IPEDS Completions files C2001_A–C2011_A (revised `_rv`
files where they exist; Black bachelor's = award level 5, first major, CIP 99; race columns per year as in
`pipeline/ipeds.py`). Results: **50 of 50 within ±0.2 IYR points; median absolute difference 0.025.**
MIT's denominator is 691, matching NSF's footnote exactly. The tolerance stayed at its planned 0.2.

## Crosswalk

`data/crosswalk.csv`, matched against IPEDS HD2011 (4-year). 72 exact name matches, plus 15 rows hand-resolved with
notes. Combined NSF entries:
- Penn State "University Park and Hershey Medical Center" → main campus 214777 only. The College of Medicine (214616)
  awards no bachelor's degrees.
- Texas A&M "College Station and Health Science Center" → 228723 + 223214, summed (TAMHSC: 14 Black bachelor's, 2001–11).
Spot-checked and confirmed by Alton J. Henley, 2026-12-01.

## Institution characteristics (around 2010, the middle of the bachelor's window)

| Measure | Source | Definition |
|---|---|---|
| admit_rate | IPEDS IC2010 | ADMSSN ÷ APPLCN (fall 2010 first-time applicants) |
| black_share_ug | IPEDS EF2010A | EFBKAAT ÷ EFTOTLT, EFALEVEL 2 (all undergraduates, fall 2010) |
| pell_share | IPEDS SFA0910 | UPGRNTN ÷ (UPGRNTN × 100 ÷ UPGRNTP): share of undergraduates receiving Pell, 2009–10 |
| instr_spend_per_fte | IPEDS F0910_F1A / F0910_F2 + EFIA2010 | instruction expenses (F1C011 public, F2E011 private) ÷ (FTEUG + FTEGD) |
| endowment_per_fte | same | end-of-year endowment assets (F1H02 / F2H02) ÷ FTE |
| rd_total_k | NSF HERD FY2010 | total R&D expenditures, question 01.g, $ thousands |

For combined campuses, counts and dollars are summed before the ratios are taken. HERD 2010 leaves the IPEDS
UNITID blank for five institutions, which are mapped by HERD inst_id (`HERD_UNITID_FIX` in
`pipeline/characteristics.py`): Texas A&M, Ohio State, Johns Hopkins, William & Mary, Vanderbilt. Oakwood
University has no HERD full-survey record, so its R&D is missing. Students of unknown race count in the
denominator, which lowers the Black share at some HBCUs (for example, Spelman 88%: 188 of 2,177 undergraduates had unknown race in fall 2010).

Raw files: IPEDS from https://nces.ed.gov/ipeds/datacenter/data/{FILE}.zip. HERD 2010 from
https://ncses.nsf.gov/821/assets/0/files/higher_education_r_and_d_2010.zip

**Finance parent/child reporting (FLAGS2010 PRCH_F / IDX_F).** A parent reporter (PRCH_F 1) files finance for every unit
whose IDX_F points to it, so its per-FTE denominator sums those units' FTE: Penn State 214777 (23 units), Rutgers
186380 (3), Southern University 160621 (2). Child reporters (PRCH_F 2 or 3) have finance held wholly or partly by a
parent, so their instruction spending and endowment are set to missing: UC Berkeley 110635 (partial child of the UC system).
Completions, enrollment and SFA have no parent/child reporting for any crosswalk school (PRCH_C/EF/SFA = -2).
