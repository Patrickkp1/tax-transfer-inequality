# Pre-doc Writing Sample: Status

Last updated: November 23, 2026 (paper v24 pending rerun)

## Done
- Full pipeline rerun on the real CPS extract for v23 (earned v5, transfers v16, tax v9, income v7, top v9, sensitivity).
- Paper v23: every number, footnote, script path and source checked against the outputs and the original sources; wording proofread.
- README, requirements.txt and the raw-file table match the current scripts. Old script versions moved to `src/archive/`.

## Rerun needed (v24)
- `build_earned_income_panel_v6.py` stops adding CBO's employee retirement contributions to CPS wages, which already include them (CPS asks for pay before deductions). This was double counting; every headline number moves.
- `state_income_tax_taxsim.py` (step 0) replaces the held 1991 state income tax shares for 1979–1990. Needs `data/raw/cps_taxsim_1980_1992.csv` (see README). Tested against NBER's server.
- `cpi_bias_adjusted_v5_dbpi.py`: comments now cite only primary sources; numbers unchanged.
- `appendix_group_tables_v4.py`: top 1% retirement contributions grouped with wages, matching the quintiles.
- Figure scripts (`income_visualizations_v3.py`, `charts_5_6_ultra_top_v4.py`, `per_person_figures_v2.py`) now show 2022 dollars instead of 1979 dollars; growth rates unchanged.
- Run step 0, then steps 1–6 and the figure and table scripts, and send `output/`.

## Left for Patrick
1. Push the current `src/`, `output/`, `data/raw/`, `README.md` and `requirements.txt` to GitHub. The public repo still has the old scripts, and the paper points readers to it.
2. Have one person outside the project read the paper cold.
3. After the rerun, check the paper's numbers against the new `output/` (v24).

## Do not delete
Earlier cleanup notes said these were unused. They are now read by `top1_share_comparison_v4.py`:
- `data/raw/cbo/61911-additional-data-for-researchers.zip` (CBO Table 10)
- `data/raw/psz/PSZ2022AppendixTablesII(Distrib).xlsx`
- `data/raw/auten_splinter/AS2024_TableA1_top1.csv`

## Safe to delete (nothing reads them)
- `data/raw/usac/~$*.xlsx` (Excel lock files)
- `data/raw/omb/BUDGET-2027-TAB-3-1.xlsx`, `data/raw/usda/wisummary.xlsx`, `data/raw/meds/NHE2024.xls`
- `notebooks/` and `docs/research_report.tex` / `.pdf` if they are the old draft

## Nice to have
- Property tax shares for 1979–1990 from a second source (1980 and 1990 Census).
- Sampling range using the Census replicate weights (available from 2005).
- Rerun the corporate tax split at 100% capital, 50/50 and 100% labor (Section 6.2).
