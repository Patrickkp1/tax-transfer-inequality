"""
build_earned_income_panel_v10.py
================================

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

v10 changes (vs v9)
-------------------
1. The two column checks are written as plain for loops instead of
   one-line list comprehensions.  Same checks, same output.

v9 changes (vs v8)
------------------
1. Line-by-line comments on find_repo_root and find_file.  No code changes.

v8 changes (vs v7)
------------------
1. Comments rewritten in plainer, first-person language.  No code changes.

v7 changes (vs v6)
------------------
1. Plain comments added throughout.  Two blocks are rewritten to be easier
   to read, with identical output: CBO values are converted to each year's
   dollars column by column instead of in a row-by-row loop, and quintiles
   are assigned with pd.cut instead of np.minimum.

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


# Finds the main project folder by walking up from where this script is,
# one folder at a time, until it finds a folder that has data/raw inside it.
def find_repo_root(start):
    cur = os.path.abspath(start)                            # start in this script's folder (full path)
    for _ in range(8):                                      # check at most 8 folders up, so it can't loop forever
        if os.path.isdir(os.path.join(cur, "data", "raw")): # does this folder have data/raw in it?
            return cur                                      # yes: this is the project folder, we're done
        parent = os.path.dirname(cur)                       # no: move up to the folder above
        if parent == cur:                                   # if moving up didn't change anything, we hit the top of the drive
            break                                           # so stop looking
        cur = parent                                        # otherwise check the folder above next time around
    return os.path.abspath(start)                           # never found data/raw: just use the script's own folder


REPO_ROOT  = find_repo_root(HERE)
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# Finds a data file by name anywhere inside data/raw, including subfolders.
# The pattern can use * as a wildcard, e.g. "PCEPI_annual*.csv".
def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))  # list every matching file ("**" = search all subfolders), sorted A to Z
    if not matches:                                                                     # nothing found?
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")      # stop the script and say which file is missing
    return matches[-1]                                                                  # if there are several, take the last one alphabetically (usually the newest version)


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

# Make sure the CPS file has every column we need before going any further.
needed_columns = ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES)
missing = []                              # start with an empty list of missing columns
for col in needed_columns:
    if col not in cps.columns:            # column isn't in the file?
        missing.append(col)               # add it to the missing list
if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()
# 2014 ASEC has two split samples, each weighted to the full population.
# Keep the 3/8 redesigned file (HFLAG == 1) so income year 2013 matches 2014+.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# IPUMS fills in a "not in universe" code (like 99999999) when a question
# didn't apply to someone, and leaves blanks when a variable wasn't asked
# that year (for example INCDIVID before 1988).  Neither is real income,
# so we set both to 0.
for col, code in NIU_CODES.items():
    # Convert values to numbers, so it replaces blanks and unreadable values with 0.
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    # Anything at or above the not-in-universe code becomes 0.
    cps.loc[cps[col] >= code, col] = 0
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# ----------------------------------------------------------------------------
# Rebuild retirement income for survey years 2019 and later
# ----------------------------------------------------------------------------
# Up to the 2018 survey, INCRETIR has all of a person's retirement income:
# pensions, annuities and money taken out of retirement accounts.  Starting
# with the 2019 survey, IPUMS cut INCRETIR down to retirement-account income
# for people 58 and older, and split everything else into five new variables.
# We add those five back up so "retirement income" means the same thing in
# every year.  We only use this total to rank households into quintiles.
#
# Heads up: YEAR is the survey year, and each survey asks about last year's
# income.  So survey year 2019 = income year 2018.

PENSION_2019_ON = [
    "INCPEN1",   # pension income, first source
    "INCPEN2",   # pension income, second source
    "INCRANN",   # annuity income
    "INCRET1",   # retirement-account income, first source (any age)
    "INCRET2",   # retirement-account income, second source (any age)
]

# We can only do this if all five variables are in the IPUMS extract.
has_all_pension_vars = True
for col in PENSION_2019_ON:
    if col not in cps.columns:            # one of the five is missing
        has_all_pension_vars = False

if has_all_pension_vars:

    # Start everyone's rebuilt total at $0 (one row per person).
    rebuilt = pd.Series(0.0, index=cps.index)

    for col in PENSION_2019_ON:
        # Convert to numbers.  Before 2019 these variables don't exist, so
        # they're blank, and blanks become 0.
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)

        # .where keeps the value if it's under 9,999,999 (a real dollar
        # amount) and swaps in 0 if it's the not-in-universe code.  Then we
        # add it to the person's running total.
        rebuilt += values.where(values < 9999999, 0)

    # Swap in the rebuilt total for 2019 and later.  Earlier years keep the
    # original INCRETIR, since it already had pensions and annuities in it.
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]

else:
    # At least one of the five is missing.  We keep going with the narrow
    # INCRETIR, but that undercounts retirees' income and ranks them too
    # low from income year 2018 on, so we print a warning.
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
# CBO labels its quintiles with words ("lowest_quintile" ... "highest_quintile").
# We turn them into 1-5 so they line up with the CPS quintile numbers and we
# can look up CBO values by (year, quintile).
cbo["quintile"] = cbo["income_group"].map(CBO_QUINTILES)

pce = pd.read_csv(PCE_FILE)
# FRED stores dates as text ("1979-01-01"), so we convert them and keep just the year.
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year

# CBO reports everything in 2022 dollars, but CPS income is in each year's
# own dollars.  To add them together, we need CBO in each year's dollars too.
# So we build a factor for each year (1979 = 0.30, 2022 = 1.00).
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])  # 2022 PCE price level (2017 = 100), our base year since CBO uses 2022 dollars
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))

# Multiply CBO's 2022-dollar values by each year's factor.
cbo["factor"]   = cbo["year"].map(to_current_dollars)                # 1979 = 0.30, 2022 = 1.00
cbo["benefits"] = cbo[CBO_BENEFIT_COLS].sum(axis=1) * cbo["factor"]  # employer benefits + pension income
cbo["capgains"] = cbo["capital_gains"] * cbo["factor"]               # realized capital gains

# Make lookup tables so later we can just ask for (year, quintile) and get dollars.
# Example: cbo_benefits[(1979, 1)] = bottom quintile's benefits in 1979.
cbo_benefits = cbo.set_index(["year", "quintile"])["benefits"].to_dict()
cbo_capgains = cbo.set_index(["year", "quintile"])["capgains"].to_dict()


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

    # Before the 1988 survey, the CPS lumps dividends, rent and trust income
    # into one variable (INCDRT).  After that they're separate.
    pre_1988 = survey_year < 1988          # True for surveys before 1988, False otherwise

    if pre_1988:
        # Older surveys: the lumped variable plus interest
        people["capital"] = (
            people["INCDRT"]               # dividends + rent + trust income (one variable)
            + people["INCINT"]             # interest income (bank accounts, bonds)
        )
    else:
        # 1988 and later: add the separate pieces
        people["capital"] = (
            people["INCDIVID"]             # dividend income (stocks, mutual funds)
            + people["INCINT"]             # interest income (bank accounts, bonds)
            + people["INCRENT"]            # net rental income
        )

    # Labor income = wages + self-employment + farm income.
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
    # Rough guess at each worker's employer benefits, only used for ranking
    # (benefits are ~21.6% of total pay, so benefits = wages x 0.216 / 0.784).
    people["benefit_proxy"] = people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)

    # We add up each person's labor, capital, benefit, and pension income
    # contribution to the 1 household.  Everyone in a household has the same
    # weight (ASECWTH), so we just take the first one, and we count heads.
    hh = people.groupby("SERIAL").agg(
        weight        = ("ASECWTH",       "first"),
        labor         = ("labor",         "sum"),
        capital       = ("capital",       "sum"),
        benefit_proxy = ("benefit_proxy", "sum"),
        pension       = ("INCRETIR",      "sum"),
        n_persons     = ("YEAR",          "size"),
    ).reset_index()
    hh = hh[hh["weight"] > 0].copy()       # drop zero-weight households (they don't represent anyone)

    # Now we rank households the way CBO does.  Add up market income
    # (pensions included), then divide by the square root of household size,
    # so a family of 4 needs twice the income of a single person to rank the same.
    # Pensions only count toward the rank here; the pension dollars in the
    # output come from CBO's other_market_inc.
    # Sort poorest to richest (mergesort keeps ties in the same order every run).
    hh["rank_income"] = hh["labor"] + hh["benefit_proxy"] + hh["pension"] + hh["capital"]
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)

    # Split households into 5 groups with the same number of people in each
    # (like CBO, which counts people, not households).  Each household goes in
    # the group where its middle person lands.
    persons  = hh["weight"] * hh["n_persons"]     # how many U.S. people this household stands for
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # Midpoint lines everyone up poorest to richest and tells us where this household's
    # middle person stands, as a share of the line of people (0.40 = 40% of the way up).

    # Midpoint 0-0.2 sorts into quintile 1, 0.2-0.4 -> 2, ..., 0.8-1 -> 5.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[1, 2, 3, 4, 5],              # group numbers
        right=False,                         # 0.2 goes in group 2, not group 1
    ).astype(int)

    # Go through each quintile, get the average household's income, and save it as a row.
    for q in [1, 2, 3, 4, 5]:
        in_q    = hh[hh["quintile"] == q]     # households in this quintile
        weights = in_q["weight"]              # survey weight: U.S. households each one represents

        # Weighted averages, so a household that stands for more of the country counts more.
        wages_raw   = float(np.average(in_q["labor"],   weights=weights))
        cps_capital = float(np.average(in_q["capital"], weights=weights))

        # People under-report their wages on surveys.  Census matched the survey
        # to tax records and found how much was missing, so we scale wages up by that.
        wages = wages_raw * (1 + WAGE_CORRECTION[q])

        # The CPS doesn't ask about employer benefits or capital gains, so we add CBO's.
        benefits = cbo_benefits[(income_year, q)]
        capital  = cps_capital + cbo_capgains[(income_year, q)]

        panel_rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            QUINTILE_NAMES[q],
            "wages":                    round(wages),                        # after correction
            "wages_raw":                round(wages_raw),                    # before correction
            "labor_correction_pct":     round(WAGE_CORRECTION[q] * 100, 2),  # correction, %
            "labor_correction_nominal": round(wages - wages_raw),            # correction, dollars
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            # highest ranking income in the quintile, before the size adjustment
            "max_earned_income":        round(float(in_q["rank_income"].max())),
            "n_households":             len(in_q),                           # CPS sample households
            "weighted_households":      round(float(weights.sum())),         # U.S. households represented
            "survey_year":              survey_year,                         # survey covers last year's income
            "pre_1988_flag":            int(pre_1988),                       # 1 = old combined dividend/rent variable
        })

    print(f"  processed {income_year}")


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(panel_rows)
output_path = os.path.join(OUTPUT_DIR, "earned_income_panel.csv")
panel.to_csv(output_path, index=False)
print(f"\nWrote {len(panel)} rows to {output_path}")
