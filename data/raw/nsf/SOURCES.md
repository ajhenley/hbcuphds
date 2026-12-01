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
