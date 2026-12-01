# Notebook walkthrough

`hbcu_phd_origins_analysis.ipynb` reproduces every number in the dashboard. The saved copy includes its outputs, so you can read it without running anything.

1. **Load the sources.** NSF 22-335 Tables 1, 2, 3 and 8 give Black research doctorate recipients (U.S. citizens and permanent residents, 2010–20) by undergraduate institution. IPEDS Completions 2001–2011 gives each institution's Black bachelor's degrees. IPEDS changed its race categories in 2008–2011, and the loader handles all three column schemes.
2. **Crosswalk and yield.** NSF lists abbreviated names with no IPEDS ID. `data/crosswalk.csv` matches all 86 schools: 72 by exact name, 15 by hand, each with a note. Yield = NSF count ÷ Black bachelor's 2001–2011 × 100, NSF's own definition.
3. **Validation.** The same method run on NSF's 50 published yields reproduces all 50 within ±0.2 points (median difference 0.025), and MIT's denominator is exactly 691, the number in NSF's footnote. This is what makes the reconstructed yields for unlisted schools, including Howard, credible.
4. **Findings.**
   - HBCUs are 19 of the top 50 by count but 7 of the top 50 by yield.
   - Howard is #1 by count (403) with a yield of 3.3.
   - Within the listed schools, yield rises with endowment and instruction spending per student and falls with admit rate and Pell share. Total R&D barely matters.
   - Engineering is the only field where non-HBCUs outnumber HBCUs in the top 10.
5. **`profile(name)`** prints any listed school's count, rank, yield (with source and flags) and field appearances.

All the "what goes with yield" results describe schools that made NSF's lists, not a random sample. They are descriptive, not causal.
