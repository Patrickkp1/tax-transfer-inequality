"""
build_earned_income_panel_v6.py
===============================

Average earned income per household by quintile, 1979-2022.

    wages          = wages + self-employment + farm income (CPS), raised by
                     a correction for under-reporting in the survey
    benefits       = employer health insurance + employer payroll taxes +
                     other market income (CBO Table 5)
    capital_income = interest + dividends + rent (CPS) + realized capital
                     gains (CBO Table 5)
    total          = wages + benefits + capital_income

Households are ranked the way CBO ranks them: income divided by the square
root of household size, with each quintile holding 20% of people (not 20%
of households).  The tax and private-transfer scripts rank the same way.

CBO Table 5 is published in 2022 dollars.  Everything else here is in
current dollars, so the CBO columns are converted to current dollars with
the PCE price index before they are added.

v6 changes (vs v5)
------------------
1. Employee contributions to 401(k)-type plans are no longer added to
   benefits.  CPS wages are pay "before deductions are made for taxes,
   bonds, pensions, union dues, etc." (Census ASEC data dictionary), so
   they already include what workers put into these plans.  CBO lists the
   contributions separately only because its wages come from tax records,
   which leave them out.  Adding CBO's column on top of CPS wages counted
   the same dollars twice (about $10,900 per top-quintile household in
   2022, in 2022 dollars, and nothing in 1979).

v5 changes (vs v4)
------------------
1. Ranking, income years 2018-2022: pension and retirement income is rebuilt
   from INCPEN1, INCPEN2, INCRANN, INCRET1 and INCRET2.  From the 2019 ASEC
   on, IPUMS INCRETIR covers only retirement accounts for ages 58+ and
   leaves out pensions and annuities.  If the extract lacks the five
   variables the script warns and ranks as v4 did.

v4 changes (vs v3)
------------------
1. 2014 ASEC: keep only the 3/8 redesigned sample (HFLAG == 1).

v3 changes (vs v2)
------------------
1. CBO benefits and capital gains were added in 2022 dollars.  They are now
   converted to current dollars.  This lowers every year before 2022.
2. INCDRT "not in universe" code is 99999, not 99999999 (IPUMS).  With the
   old code every person without dividend/rent/trust income was given
   $99,999 of it in income years 1979-1986.
3. The script stops if a needed CPS column or CBO year is missing instead
   of filling in zeros or borrowing another year.

Output: output/earned_income_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs are searched for anywhere under
# <repo>/data/raw/ and the output goes to <repo>/output/.  Set DATA_ROOT or
# OUTPUT_DIR to override.

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start):
    cur = os.path.abspath(start)
    for _ in range(8):
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(start)


REPO_ROOT  = find_repo_root(HERE)
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    return matches[-1]


CPS_FILE     = find_file("cps_00015.csv")
CBO_T05_FILE = find_file("households_ranked_by_market_inc_table_05_*_1979_*.csv")
PCE_FILE     = find_file("PCEPI_annual*.csv")

print(f"CPS file:    {CPS_FILE}")
print(f"CBO Table 5: {CBO_T05_FILE}")
print(f"PCE index:   {PCE_FILE}")


# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

INCOME_YEARS = range(1979, 2023)

QUINTILE_NAMES = {1: "Bottom", 2: "Second", 3: "Middle", 4: "Fourth", 5: "Top"}

CBO_QUINTILES = {
    "lowest_quintile":  1,
    "second_quintile":  2,
    "middle_quintile":  3,
    "fourth_quintile":  4,
    "highest_quintile": 5,
}

# CBO Table 5 columns that make up "benefits": income CBO assigns to
# households that workers do not see as cash wages.  other_market_inc is
# mostly pension and retirement account income.  CBO's
# employee_contrib_deferred_comp is left out: CPS wages are measured before
# deductions, so they already include it (see v6 changes above).
CBO_BENEFIT_COLS = [
    "employer_contrib_health_ins",
    "employer_share_payroll_taxes",
    "other_market_inc",
]

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
# INCDRT (dividends + rent + trusts, ASEC 1976-1987) is a 5-digit variable:
# 99999 = not in universe; 99997 is a real top-coded amount and is kept.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
}

# BLS Employer Costs for Employee Compensation: benefits are about 21.6% of
# compensation.  Used only to rank households, so that wage earners'
# employer benefits count toward their rank as they do in CBO's ranking.
# The benefit dollars in the output come from CBO Table 5.
ECEC_RATE = 0.216

# Wage under-reporting correction by quintile.
# Source: Bee, Mitchell, Mittag, Rothbaum et al. (2023), "National
# Experimental Wellbeing Statistics, Version 1", Census SEHSD WP 2023-02,
# section 5.3.  Linking the 2019 ASEC (income year 2018) to tax and
# administrative records raised household income by 17.1% at the 10th
# percentile, 10.3% at the 25th, 6.8% at the 50th and 3.6% at the 75th.
# Quintile midpoints are read off those four points by straight-line
# interpolation; the top quintile is held at the 75th-percentile value.
# The 2018 values are used for every year.
WAGE_CORRECTION = {1: 0.171, 2: 0.096, 3: 0.068, 4: 0.042, 5: 0.036}


# ----------------------------------------------------------------------------
# Step 1: Load the CPS extract
# ----------------------------------------------------------------------------

print("\nLoading CPS ASEC extract...")
cps = pd.read_csv(CPS_FILE, low_memory=False)
print(f"  {len(cps):,} person records")

missing = [c for c in ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES) if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()
# 2014 ASEC has two split samples, each weighted to the full population.
# Keep the 3/8 redesigned file (HFLAG == 1) so income year 2013 matches 2014+.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# A blank means the variable was not collected that year (for example
# INCDIVID before 1988), so it is treated as 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# Pension and retirement income, used only to rank households.  From the 2019
# ASEC on, IPUMS INCRETIR covers only retirement-account income of people 58
# and older; pensions (INCPEN1, INCPEN2), annuities (INCRANN) and retirement
# accounts at every age (INCRET1, INCRET2) are separate variables.  Rebuild
# the pre-2019 total from them so the ranking means the same thing each year.
PENSION_2019_ON = ["INCPEN1", "INCPEN2", "INCRANN", "INCRET1", "INCRET2"]
if all(c in cps.columns for c in PENSION_2019_ON):
    rebuilt = pd.Series(0.0, index=cps.index)
    for col in PENSION_2019_ON:
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)
        rebuilt += values.where(values < 9999999, 0)          # 9999999 = not in universe
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]
else:
    print("\n" + "!" * 78)
    print("WARNING: the CPS extract has no INCPEN1, INCPEN2, INCRANN, INCRET1, INCRET2.")
    print("  From the 2019 ASEC on, INCRETIR leaves out pensions and annuities, so")
    print("  retirees are ranked too low in income years 2018-2022.")
    print("  Add those five variables to the IPUMS extract and rerun.")
    print("!" * 78 + "\n")


# ----------------------------------------------------------------------------
# Step 2: Load CBO Table 5 and convert it to current dollars
# ----------------------------------------------------------------------------

print("\nLoading CBO Table 5...")
cbo = pd.read_csv(CBO_T05_FILE)
cbo = cbo[(cbo["household_type"] == "all_households")
          & (cbo["income_group"].isin(CBO_QUINTILES))].copy()
cbo["quintile"] = cbo["income_group"].map(CBO_QUINTILES)

pce = pd.read_csv(PCE_FILE)
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))

cbo_benefits = {}   # (year, quintile) -> current dollars per household
cbo_capgains = {}
for _, row in cbo.iterrows():
    key = (int(row["year"]), int(row["quintile"]))
    factor = to_current_dollars[key[0]]
    cbo_benefits[key] = float(row[CBO_BENEFIT_COLS].sum()) * factor
    cbo_capgains[key] = float(row["capital_gains"]) * factor


# ----------------------------------------------------------------------------
# Step 3: Build the panel year by year
# ----------------------------------------------------------------------------
# The ASEC asks about the previous calendar year, so income year Y comes
# from survey year Y + 1.

panel_rows = []

for income_year in INCOME_YEARS:
    survey_year = income_year + 1
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")

    # Before the 1988 survey, dividends, rent and trust income are one
    # variable (INCDRT).
    pre_1988 = survey_year < 1988
    if pre_1988:
        people["capital"] = people["INCDRT"] + people["INCINT"]
    else:
        people["capital"] = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]

    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
    people["benefit_proxy"] = people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)

    # Add people up to households.  ASECWTH is the same for everyone in a
    # household.
    hh = people.groupby("SERIAL").agg(
        weight        = ("ASECWTH",       "first"),
        labor         = ("labor",         "sum"),
        capital       = ("capital",       "sum"),
        benefit_proxy = ("benefit_proxy", "sum"),
        pension       = ("INCRETIR",      "sum"),
        n_persons     = ("YEAR",          "size"),
    ).reset_index()
    hh = hh[hh["weight"] > 0].copy()

    # Ranking income.  Pensions (INCRETIR) count toward the rank, as in
    # CBO's market income, but are not added to the CPS totals below:
    # pension income comes in through CBO's other_market_inc.
    hh["rank_income"] = hh["labor"] + hh["benefit_proxy"] + hh["pension"] + hh["capital"]
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)

    # A household goes in the quintile that holds the middle of its people.
    persons  = hh["weight"] * hh["n_persons"]
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    hh["quintile"] = np.minimum((midpoint * 5).astype(int), 4) + 1

    for q in [1, 2, 3, 4, 5]:
        in_q    = hh[hh["quintile"] == q]
        weights = in_q["weight"]

        wages_raw   = float(np.average(in_q["labor"],   weights=weights))
        cps_capital = float(np.average(in_q["capital"], weights=weights))
        wages       = wages_raw * (1 + WAGE_CORRECTION[q])
        benefits    = cbo_benefits[(income_year, q)]
        capital     = cps_capital + cbo_capgains[(income_year, q)]

        panel_rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            QUINTILE_NAMES[q],
            "wages":                    round(wages),
            "wages_raw":                round(wages_raw),
            "labor_correction_pct":     round(WAGE_CORRECTION[q] * 100, 2),
            "labor_correction_nominal": round(wages - wages_raw),
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            # highest ranking income in the quintile, before the size adjustment
            "max_earned_income":        round(float(in_q["rank_income"].max())),
            "n_households":             len(in_q),                       # CPS sample households
            "weighted_households":      round(float(weights.sum())),
            "survey_year":              survey_year,
            "pre_1988_flag":            int(pre_1988),
        })

    print(f"  processed {income_year}")


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(panel_rows)
output_path = os.path.join(OUTPUT_DIR, "earned_income_panel.csv")
panel.to_csv(output_path, index=False)
print(f"\nWrote {len(panel)} rows to {output_path}")
