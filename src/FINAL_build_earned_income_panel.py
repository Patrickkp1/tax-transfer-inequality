"""
build_earned_income_panel.py
================================

Average earned income per household by quintile, 1979-2022.

    wages          = wages + self-employment + farm income (CPS ASEC), adjusted
                     for underreporting in the survey
                     
    benefits       = employer health insurance + employer payroll taxes +
                     other market income (CBO Table 5)
                     
    capital_income = interest + dividends + rent (CPS ASEC) + realized capital
                     gains (CBO Table 5)
                     
    total          = wages + benefits + capital_income

Households are ranked the way CBO ranks them: income divided by the square
root of household size, with each quintile holding 20% of people (not 20%
of households).  The tax and private-transfer scripts rank the same way.

CBO Table 5 is published in 2022 dollars.  Everything else here is in
current dollars, so the CBO columns are converted to current dollars with
the PCE price index before they are added.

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
# <repo>/data/raw/ and the output goes to <repo>/output/.

HERE = os.path.dirname(os.path.abspath(__file__))  # Lists the directory where this src script is saved


# Function to find the directory root path of the current src script

def find_repo_root(start):
    cur = os.path.abspath(start) # The current folder (directory) I'm checking now

    for _ in range(8):  # Check up to 8 paths to see if the root directory exists
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur  # Found data/raw; return the project folder that contains it

        parent = os.path.dirname(cur)  # The folder one level above the one we're checking
        
        if parent == cur:
            break  # End the function, we're already at the top, so there's nowhere higher to look

        cur = parent  # Move up one folder and check again

    return os.path.abspath(start)  # Didn't find data/raw; return where I started


# Start at HERE (the directory of this script) and look for the project folder that contains data/raw.
REPO_ROOT  = find_repo_root(HERE)

# Setting the project's data/raw folder to read in data inputs.
DATA_ROOT  = os.path.join(REPO_ROOT, "data", "raw")

# Setting the project's output folder to write csv files to.
OUTPUT_DIR = os.path.join(REPO_ROOT, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't already exist.


def find_file(pattern):
    # We search the DATA_ROOT and all its subfolders for paths matching the file pattern we're looking for.
    # We sort the matching paths so they come back in a consistent order.
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))

    # If nothing is matched, stop and say what we looked for and where.
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")

    # Return the last path in sorted order.
    # If more than one file matches, use the last one in A-to-Z order.
    # With years in the names, that's the newest (2023 comes after 2022).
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

# Below are the CBO Table 5 columns that make up employer "benefits" (income CBO
# assigns to households that workers do not see as cash wages). "other_market_inc"
# is classified mostly pension and retirement account income. CBO's employee_contrib_deferred_comp
# is left out, since CPS wages are paid "before deductions are made for taxes, bonds, pensions,
# union dues, etc." (Census ASEC data dictionary), so they already include what workers put into
# these deferred compensation (401k, 403b, etc.) plans.

CBO_BENEFIT_COLS = [
    "employer_contrib_health_ins",
    "employer_share_payroll_taxes",
    "other_market_inc",
]

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
# INCDRT (dividends + rent + trusts, used by CPS ASEC for years 1976-1987)
# is a 5-digit variable: 99999 = not in universe

NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
}

# Employer benefits that CPS wages leave out, as a share of total pay.
# Source: BLS Employer Costs for Employee Compensation, September 2015,
# civilian workers: all benefits 31.4% - paid leave 7.0% - supplemental pay
# (bonuses, overtime) 2.8% = 21.6%.  Paid leave and supplemental pay are
# dropped because CPS wages already include them.  What's left is health
# insurance, retirement and employer payroll taxes.

# https://www.bls.gov/news.release/archives/ecec_12092015.pdf


# We only use this to rank households, so workers' benefits count toward
# their rank like they do in CBO's ranking.  The benefit dollars in the
# output come from CBO Table 5, not from this number.
ECEC_RATE = 0.216

# We adjust for under-reporting of wages in the CPS, by quintile.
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

required = ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES)
missing = []

# We check that the CPS file has all required columns, and stop if any are missing.
for c in required:
    if c not in cps.columns:
        missing.append(c)

if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

# Non-ASEC records are rows from the regular monthly Current Population Survey.
# We only want ASEC rows (the Annual Social and Economic Supplement),
# given that that's where the yearly income questions are.

if "ASECFLAG" in cps.columns:              # Only filter if the extract has this column
    cps = cps[cps["ASECFLAG"] == 1].copy()  # Only keep the annual ASEC rows

# The 2014 ASEC asked about 2013 income using two different questionnaires.
# Keep only the 3/8th of respondents who got the redesigned income questions
# (HFLAG == 1), so their answers are comparable with later years.

# Each group was weighted to represent the full population on its own.
# This filter leaves all other survey years unchanged.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")

cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()  # Drop only 2014 rows from the old questionnaire (HFLAG != 1).

# Recode IPUMS not-in-universe codes and blanks (variable not collected
# that year, for example INCDIVID before 1988) to zero, since neither
# represents actual income.

for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)  # Convert column values to numbers, so it replaces blanks and unreadable (NaN) values with 0.
    cps.loc[cps[col] >= code, col] = 0  # Where the column record equal to or above above its "not in universe" code, we set this column's value to 0.

cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)
# ASECWTH is the household weight: how many U.S. households each sample household represents.
# We convert it to numbers, so blanks or unreadable values become 0.

# ----------------------------------------------------------------------------
# Rebuild retirement income for survey years 2019 and later
# ----------------------------------------------------------------------------
# Before the 2019 survey, INCRETIR held all retirement income: pensions,
# annuities and retirement-account withdrawals.  From the 2019 survey on,
# IPUMS narrowed INCRETIR to retirement-account income of people 58 and
# older, and moved the rest into five separate variables.  Adding those
# five back together keeps "retirement income" the same across all years.
# This total is used only to rank households into quintiles.

# Note: YEAR is the survey year.  Each survey asks about the previous
# year's income, so survey year 2019 = income year 2018.

PENSION_2019_ON = [
    "INCPEN1",   # pension income from the 1st pension payer (e.g., company pension).
    "INCPEN2",   # pension income from a 2nd pension payer, if they have one.
    "INCRANN",   # annuity income
    "INCRET1",   # retirement-account income (e.g., 401k, IRA) from the 1st account, any age
    "INCRET2",   # retirement-account income from a 2nd account, if they have one
]

# Only rebuild if the IPUMS extract includes all five variables.
has_all_pension_vars = True

for c in PENSION_2019_ON:
    if c not in cps.columns:
        has_all_pension_vars = False

if has_all_pension_vars:
  
    rebuilt = pd.Series(0.0, index=cps.index) # Start everyone's retirement total at $0

    for col in PENSION_2019_ON:
        # Convert to numbers, so blanks (variable not collected that year,
        # i.e. before the 2019 survey) are recoded to zero.
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)

        # Keep real dollar amounts (below 9,999,999); replace the IPUMS
        # "not in universe" code 9,999,999 with 0. Then, add the result
        # to the person's running total.
        rebuilt += values.where(values < 9999999, 0)

    # Replace INCRETIR with the rebuilt total for survey years 2019 on.
    # Earlier years keep the original INCRETIR, which already included
    # pensions and annuities.
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]

else:
    # If the CPS data is missing at least one of the five variables,
    # the script warns and continues, using the narrower INCRETIR, which
    # undercounts retirees' income and ranks them too low from income
    # year 2018 on. This is because IPUMS INCRETIR covers only retirement
    # accounts for ages 58+ and leaves out pensions and annuities.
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

cbo = cbo[(cbo["household_type"] == "all_households") # Only include the broadest household measure type (e.g. exclude "nonelderly_childless_hh")
          & (cbo["income_group"].isin(CBO_QUINTILES))].copy() # Only include the broad 5 income groupings (e.g. exclude "top_1_percent")

# Convert CBO's quintile labels ("lowest_quintile" ... "highest_quintile")
# to numbers 1-5, matching the quintile numbers assigned to CPS households,
# so CBO values can be looked up by (year, quintile).
cbo["quintile"] = cbo["income_group"].map(CBO_QUINTILES)

pce = pd.read_csv(PCE_FILE)
# FRED dates are text ("1979-01-01"), so we convert to dates and keep the year record.
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year

# CBO numbers are in 2022 dollars, while CPS numbers are in each year's dollars.
# We need to build a factor per year (1979 = 0.30, 2022 = 1.00) to convert CBO
# numbers into that year's dollars so they can be added to CPS income.

# CBO converts its numbers to 2022 dollars with BEA's PCE price index, so we use the
# same index to convert them back to each year's dollars.
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])  # Takes one number - the 2022 PCE index value. 
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022)) # Output - {year: that year's index / 2022's}, e.g. {1979: 0.30, 2022: 1.00}

# Using conversion factor above, we convert CBO values from 2022 dollars to each year's dollars.
cbo["factor"]   = cbo["year"].map(to_current_dollars)                # Create a column of that year's factor (1979 = 0.30, 2022 = 1.00)
cbo["benefits"] = cbo[CBO_BENEFIT_COLS].sum(axis=1) * cbo["factor"]  # Sum up CBO employer benefit + other market income (mostly pensions) columns,
                                                                     # in that year's dollars 
cbo["capgains"] = cbo["capital_gains"] * cbo["factor"]               # realized capital gains, in that year's dollars.


# We turn the CBO data into lookup tables: give it (year, quintile), get back dollars.
# Example: cbo_benefits[(1979, 1)] = bottom quintile's employer benefits in 1979.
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

    # Capital income = interest + dividends + rent.
    # Surveys before 1988 lump dividends, rent and trust income into one variable, INCDRT. 
    # From 1988 on, the variables are separate.
    
    pre_1988 = survey_year < 1988          # True for surveys before 1988, False otherwise

    if pre_1988:
        # Older surveys: one combined variable plus interest
        people["capital"] = (
            people["INCDRT"]               # dividends + rent + trust income (one variable)
            + people["INCINT"]             # interest income (bank accounts, bonds)
        )
    else:
        # 1988 and later: dividends and rent are separate variables
        people["capital"] = (
            people["INCDIVID"]             # dividend income (stocks, mutual funds)
            + people["INCINT"]             # interest income (bank accounts, bonds)
            + people["INCRENT"]            # net rental income
        )

    # CPS labor income = wage income + self-employment income (non-farm business) + farm income
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]

    # CBO counts employer benefits (health insurance, retirement, the employer's
    # half of payroll taxes) as income, so they affect who lands in which quintile.
    # But the CPS doesn't record these benefits, only wages, and CBO only reports them as
    # quintile averages.  We'd need quintiles to look up CBO's benefits, and benefits
    # to build the quintiles.
    
    # So we do it in two steps:
    #   1. Ranking: estimate each worker's benefits from their wages (below),
    #      add them to income, and sort households into quintiles.
    #   2. Reporting: drop the survey estimate and use CBO's actual benefit numbers
    #      for each quintile (added later in the quintile loop).
    
    # Benefits are 21.6% of TOTAL COMPENSATION and wages are 78.4% of that, so there's
    # about (21.6 / 78.4) 28 cents of benefits per wage dollar. Example: $50,000 in wages -> ~$13,800.
    
    people["benefit_proxy"] = (
        people["INCWAGE"].clip(lower=0) # wages (never negative in the CPS; clip is just a safeguard)
        * ECEC_RATE / (1 - ECEC_RATE) # x 0.216 / 0.784, about 0.28 of benefits per INCWAGE value
        )

    # To turn person rows into household rows, we add up each person's labor, capital, benefit, and pension
    # income contribution to the 1 household. Keep one household weight (ASECWTH is the same for everyone
    # in a household) and count the people.

    # SERIAL is IPUMS's household ID: everyone in the same household shares it, and we group by "SERIAL" to gather
    # each household's people, then ".agg" builds one row per household:
    
    #   "sum"   - add up each person's (household members') income
    #   "first" - take the first person's value (given that the household weight [ASECWTH] is the same for everyone in a household)
    #   "size"  - count the rows, i.e. we count how many people live in the same household
    hh = people.groupby("SERIAL").agg(
        weight        = ("ASECWTH",       "first"),
        labor         = ("labor",         "sum"), # wages + self-employment + farm income
        capital       = ("capital",       "sum"), # interest + dividends + rent
        benefit_proxy = ("benefit_proxy", "sum"), # estimated employer benefits (ranking only)
        pension       = ("INCRETIR",      "sum"), # retirement income (ranking only)
        n_persons     = ("YEAR",          "size"),
    ).reset_index() # turn "SERIAL" back into a normal column
    hh = hh[hh["weight"] > 0].copy()       # We drop zero-weight households (they don't represent anyone).


    # The CPS is missing some income, like employer benefits and capital gains,
    # so we borrow those from CBO.  CBO only gives averages for each quintile,
    # so our quintiles have to be built the same way CBO builds theirs.
    # Otherwise, we'd be adding CBO's aggregated numbers to the wrong groups.
    
    # As a result, we rank households by market income (including pensions), adjusted for
    # household size the same way CBO does: divide by the square root of the number of people,
    # so a family of 4 needs twice the income of someone living alone to rank the same. 
    
    # Pensions count toward the ranking, like they do for CBO.  But we don't
    # add them to the totals later, because CBO's numbers already include them in the
    # "other_market_inc" column. 
    hh["rank_income"] = hh["labor"] + hh["benefit_proxy"] + hh["pension"] + hh["capital"]
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])

    # Sort poorest to richest.  "mergesort" keeps households tied for income in their
    # original (SERIAL) order, so results are identical every run.
    hh = hh.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)

    # Below, we split households into 5 quintiles. Like CBO, each group holds 20% of people,
    # not 20% of households.
    
    # Each sample household stands in for many U.S. households (ASECWTH, its weight).
    # Multiply by household size to get how many people it represents.
    # Example: weight 1,500 x 4 people = 6,000 people.
    persons  = hh["weight"] * hh["n_persons"]     # U.S. people this household stands for

    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # Midpoint lines everyone up poorest to richest and tells us where this household's
    # middle person stands, as a share of the line of people (0.40 = 40% of the way up).

    # We sort midpoint 0-0.2 sorts into quintile 1, 0.2-0.4 into quintile 2, ..., 0.8-1 into quintile 5.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[1, 2, 3, 4, 5],              # quintile group numbers
        right=False,                         # 0.2 goes in quintile group 2, not group 1
    ).astype(int)

    # For each quintile, find the average household's income and save it as one row.
    for q in [1, 2, 3, 4, 5]:
        in_q    = hh[hh["quintile"] == q]     # Filter for each quintile iteration
        weights = in_q["weight"]              # Survey weight: U.S. households in each quintile count for more, so quintile averages are weighted. 

        # Weighted averages, so households that represent more of the country count more.
        wages_raw   = float(np.average(in_q["labor"],   weights=weights))
        cps_capital = float(np.average(in_q["capital"], weights=weights))

        # CPS surveys under-report wages, so we scale up using Bee et al. (2023) Census's tax-record adjustments, per quintile.
        wages = wages_raw * (1 + WAGE_CORRECTION[q])

        # Add CBO's employer benefits and capital gains (not in the CPS).
        benefits = cbo_benefits[(income_year, q)]
        capital  = cps_capital + cbo_capgains[(income_year, q)]

        panel_rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            QUINTILE_NAMES[q],
            "wages":                    round(wages),                        # Wages after accounting for CPS underreporting.
            "wages_raw":                round(wages_raw),                    # Wages before the correction. 
            "labor_correction_pct":     round(WAGE_CORRECTION[q] * 100, 2),  # underreporting correction, %
            "labor_correction_nominal": round(wages - wages_raw),            # underreporting correction amount, dollars
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            # highest ranking income in the quintile, before the size adjustment
            "max_earned_income":        round(float(in_q["rank_income"].max())),
            "n_households":             len(in_q),                           # Households actually surveyed in this quintile
            "weighted_households":      round(float(weights.sum())),         # Total number of U.S. households in the quintile represented
            "survey_year":              survey_year,                         # Year of survey
            "pre_1988_flag":            int(pre_1988),                       # 1 = dividends, rent and trusts were one combined variable
        })

    print(f"  processed {income_year}") # progress message so we can see the script working


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(panel_rows)
output_path = os.path.join(OUTPUT_DIR, "earned_income_panel.csv")
panel.to_csv(output_path, index=False)
print(f"\nWrote {len(panel)} rows to {output_path}")
