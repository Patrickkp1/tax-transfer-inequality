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
of households).  The tax and private-transfer scripts use the same ranking.

CBO Table 5 is published in 2022 dollars.  Everything else here is in
current dollars, so the CBO columns are converted to current dollars with
the PCE price index before they're added.

Output: output/earned_income_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs can be anywhere under
# <repo>/data/raw/, and the output goes to <repo>/output/.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in


# Walk up from the script's folder until we reach the project folder,
# the one that contains data/raw.

def find_repo_root(start):
    cur = os.path.abspath(start) # The folder we're checking now

    for _ in range(8):  # Check at most 8 folders, starting with this one
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur  # Found data/raw, so this is the project folder

        parent = os.path.dirname(cur)  # One folder up

        if parent == cur:
            break  # Already at the top; there's nowhere higher to look

        cur = parent  # Move up one folder and check again

    return os.path.abspath(start)  # No data/raw found, so fall back to the starting folder


# Project folder: the nearest folder at or above HERE that contains data/raw.
REPO_ROOT  = find_repo_root(HERE)

# Inputs are read from data/raw.
DATA_ROOT  = os.path.join(REPO_ROOT, "data", "raw")

# CSV outputs are written to output/.
OUTPUT_DIR = os.path.join(REPO_ROOT, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't exist yet.


def find_file(pattern):
    # Search DATA_ROOT and every subfolder for files matching the pattern.
    # Sorting keeps the order the same on every run.
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))

    # No match: stop and say what we looked for and where.
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")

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

# CBO Table 5 columns that make up "benefits": income CBO assigns to households
# that workers don't receive as cash wages.  "other_market_inc" is mostly pension
# and retirement-account income.
#
# CBO's employee_contrib_deferred_comp is left out.  CPS wages are measured
# "before deductions are made for taxes, bonds, pensions, union dues, etc."
# (Census ASEC data dictionary), so they already include what workers put into
# deferred compensation plans (401k, 403b, etc.).

CBO_BENEFIT_COLS = [
    "employer_contrib_health_ins",
    "employer_share_payroll_taxes",
    "other_market_inc",
]

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
# INCDRT (dividends + rent + trusts, used by the CPS ASEC for 1976-1987)
# has only 5 digits, so its code is 99999.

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


# This rate is used only for ranking, so workers' benefits count toward
# their rank as they do in CBO's ranking.  The benefit dollars in the
# output come from CBO Table 5, not from this rate.
ECEC_RATE = 0.216

# Correction for wage underreporting in the CPS, by quintile.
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

# Stop if the CPS file is missing any required column.
for c in required:
    if c not in cps.columns:
        missing.append(c)

if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

# The extract can include rows from the regular monthly Current Population
# Survey.  We keep only ASEC rows (the Annual Social and Economic Supplement),
# since that's where the yearly income questions are.

if "ASECFLAG" in cps.columns:              # Filter only if the extract has this column
    cps = cps[cps["ASECFLAG"] == 1].copy()  # Keep the annual ASEC rows

# The 2014 ASEC asked about 2013 income with two different questionnaires.
# Keep only the 3/8 of respondents who got the redesigned income questions
# (HFLAG == 1), so their answers line up with later years.  Each group was
# weighted to represent the full population on its own, so one group is enough.
# Other survey years are unchanged.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")

cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()  # Drop 2014 rows from the old questionnaire (HFLAG != 1)

# Set IPUMS not-in-universe codes and blanks (variable not collected that
# year, for example INCDIVID before 1988) to zero.  Neither is real income.

for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)  # Make the column numeric; blanks and unreadable values (NaN) become 0
    cps.loc[cps[col] >= code, col] = 0  # Values at or above the "not in universe" code become 0

# ASECWTH is the household weight: how many U.S. households each sample
# household represents.  Make it numeric; blanks and unreadable values become 0.
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# ----------------------------------------------------------------------------
# Rebuild retirement income for survey years 2019 and later
# ----------------------------------------------------------------------------
# Before the 2019 survey, INCRETIR held all retirement income: pensions,
# annuities and retirement-account withdrawals.  From the 2019 survey on,
# IPUMS narrowed INCRETIR to retirement-account income of people 58 and
# older, and moved the rest into five separate variables.  Adding those
# five back together keeps "retirement income" the same across all years.
# The total is used only to rank households into quintiles.

# Note: YEAR is the survey year.  Each survey asks about the previous
# year's income, so survey year 2019 = income year 2018.

PENSION_2019_ON = [
    "INCPEN1",   # pension from the 1st pension payer (e.g., a company pension)
    "INCPEN2",   # pension from a 2nd payer, if any
    "INCRANN",   # annuity income
    "INCRET1",   # retirement-account income (e.g., 401k, IRA) from the 1st account, any age
    "INCRET2",   # retirement-account income from a 2nd account, if any
]

# Rebuild only if the IPUMS extract has all five variables.
has_all_pension_vars = True

for c in PENSION_2019_ON:
    if c not in cps.columns:
        has_all_pension_vars = False

if has_all_pension_vars:

    rebuilt = pd.Series(0.0, index=cps.index) # Everyone's retirement total starts at $0

    for col in PENSION_2019_ON:
        # Make it numeric; blanks (not collected before the 2019 survey)
        # become 0.
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)

        # Keep real dollar amounts (below 9,999,999), set the IPUMS
        # "not in universe" code 9,999,999 to 0, and add the result to the
        # person's running total.
        rebuilt += values.where(values < 9999999, 0)

    # Replace INCRETIR with the rebuilt total for survey years 2019 on.
    # Earlier years keep the original INCRETIR, which already included
    # pensions and annuities.
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]

else:
    # At least one of the five variables is missing.  Warn and continue
    # with the narrower INCRETIR, which covers only retirement accounts for
    # ages 58+ and leaves out pensions and annuities.  Retirees' income is
    # undercounted, so they rank too low from income year 2018 on.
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

cbo = cbo[(cbo["household_type"] == "all_households") # All households only (drops subgroups such as "nonelderly_childless_hh")
          & (cbo["income_group"].isin(CBO_QUINTILES))].copy() # The five quintiles only (drops groups such as "top_1_percent")

# Turn CBO's quintile labels ("lowest_quintile" ... "highest_quintile") into
# the numbers 1-5 used for CPS households, so CBO values can be looked up by
# (year, quintile).
cbo["quintile"] = cbo["income_group"].map(CBO_QUINTILES)

pce = pd.read_csv(PCE_FILE)
# FRED dates are text ("1979-01-01"), so convert them to dates and keep the year.
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year

# CBO values are in 2022 dollars; CPS values are in each year's dollars.  CBO
# converts to 2022 dollars with BEA's PCE price index, so we use the same index
# to convert back.  One factor per year (1979 = 0.30, 2022 = 1.00) puts CBO
# values in that year's dollars so they can be added to CPS income.
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])  # The 2022 PCE index value (one number)
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022)) # {year: that year's index / 2022's}, e.g. {1979: 0.30, 2022: 1.00}

# Convert CBO values from 2022 dollars to each year's dollars.
cbo["factor"]   = cbo["year"].map(to_current_dollars)                # That year's factor
cbo["benefits"] = cbo[CBO_BENEFIT_COLS].sum(axis=1) * cbo["factor"]  # Employer benefits + other market income (mostly
                                                                     # pensions), in that year's dollars
cbo["capgains"] = cbo["capital_gains"] * cbo["factor"]               # Realized capital gains, in that year's dollars


# Lookup tables: give (year, quintile), get back dollars.
# Example: cbo_benefits[(1979, 1)] is the bottom quintile's employer benefits in 1979.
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

    # Capital income = interest + dividends + rent.  Surveys before 1988 put
    # dividends, rent and trust income in one variable, INCDRT.  From 1988 on
    # they're separate.
    pre_1988 = survey_year < 1988          # True for surveys before 1988

    if pre_1988:
        # Before 1988: the combined variable plus interest
        people["capital"] = (
            people["INCDRT"]               # dividends + rent + trust income (one variable)
            + people["INCINT"]             # interest income (bank accounts, bonds)
        )
    else:
        # 1988 and later: dividends and rent are separate
        people["capital"] = (
            people["INCDIVID"]             # dividend income (stocks, mutual funds)
            + people["INCINT"]             # interest income (bank accounts, bonds)
            + people["INCRENT"]            # net rental income
        )

    # CPS labor income = wage income + self-employment income (non-farm business) + farm income
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]

    # CBO counts employer benefits (health insurance, retirement, the employer's
    # half of payroll taxes) as income, so they affect who lands in which quintile.
    # The CPS records only wages, and CBO reports benefits only as quintile
    # averages.  That's circular: we'd need the quintiles to look up CBO's
    # benefits, and the benefits to build the quintiles.
    #
    # So there are two steps:
    #   1. Ranking: estimate each worker's benefits from their wages (below),
    #      add them to income, and sort households into quintiles.
    #   2. Reporting: drop the estimate and use CBO's benefit numbers for
    #      each quintile (added later in the quintile loop).
    #
    # Benefits are 21.6% of total compensation and wages are 78.4%, so there's
    # about 28 cents of benefits (21.6 / 78.4) per wage dollar.
    # Example: $50,000 in wages -> ~$13,800.
    people["benefit_proxy"] = (
        people["INCWAGE"].clip(lower=0) # wages (never negative in the CPS; clip is a safeguard)
        * ECEC_RATE / (1 - ECEC_RATE) # x 0.216 / 0.784, about 0.28 per wage dollar
        )

    # Turn person rows into household rows.  SERIAL is the IPUMS household ID,
    # shared by everyone in a household.  We group by SERIAL, and .agg builds
    # one row per household:
    #   "sum"   - add up the members' income
    #   "first" - take the first member's value (ASECWTH is the same for
    #             everyone in a household)
    #   "size"  - count the rows, i.e. the number of people in the household
    hh = people.groupby("SERIAL").agg(
        weight        = ("ASECWTH",       "first"),
        labor         = ("labor",         "sum"), # wages + self-employment + farm income
        capital       = ("capital",       "sum"), # interest + dividends + rent
        benefit_proxy = ("benefit_proxy", "sum"), # estimated employer benefits (ranking only)
        pension       = ("INCRETIR",      "sum"), # retirement income (ranking only)
        n_persons     = ("YEAR",          "size"),
    ).reset_index() # make SERIAL a normal column again
    hh = hh[hh["weight"] > 0].copy()       # Drop zero-weight households; they represent no one


    # The CPS misses some income, like employer benefits and capital gains, so
    # we take those from CBO.  CBO gives only quintile averages, so our quintiles
    # have to be built the way CBO builds its own.  Otherwise CBO's averages would
    # land on the wrong groups.
    #
    # We rank households by market income (including pensions), adjusted for
    # household size the way CBO does it: divide by the square root of the number
    # of people.  A family of 4 needs twice the income of someone living alone to
    # rank the same.
    #
    # Pensions count toward the rank, as they do for CBO, but they aren't added
    # to the totals later.  CBO's "other_market_inc" column already includes them.
    hh["rank_income"] = hh["labor"] + hh["benefit_proxy"] + hh["pension"] + hh["capital"]
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])

    # Sort poorest to richest.  "mergesort" keeps tied households in their
    # original (SERIAL) order, so results are identical on every run.
    hh = hh.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)

    # Split households into 5 quintiles.  As in CBO, each holds 20% of people,
    # not 20% of households.  Each sample household stands in for many U.S.
    # households (its weight, ASECWTH); multiplying by household size gives
    # the people it represents.  Example: weight 1,500 x 4 people = 6,000 people.
    persons  = hh["weight"] * hh["n_persons"]     # U.S. people this household stands for

    # Line everyone up poorest to richest.  midpoint is where this household's
    # middle person stands, as a share of the line (0.40 = 40% of the way up).
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()

    # Midpoints 0-0.2 go to quintile 1, 0.2-0.4 to quintile 2, ..., 0.8-1 to quintile 5.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[1, 2, 3, 4, 5],              # quintile numbers
        right=False,                         # 0.2 goes in quintile 2, not quintile 1
    ).astype(int)

    # For each quintile, compute average household income and save it as one row.
    for q in [1, 2, 3, 4, 5]:
        in_q    = hh[hh["quintile"] == q]     # Households in this quintile
        weights = in_q["weight"]              # Survey weights (U.S. households each one represents)

        # Weighted averages: households that represent more of the country count more.
        wages_raw   = float(np.average(in_q["labor"],   weights=weights))
        cps_capital = float(np.average(in_q["capital"], weights=weights))

        # The CPS underreports wages, so scale them up by this quintile's
        # tax-record adjustment from Bee et al. (2023).
        wages = wages_raw * (1 + WAGE_CORRECTION[q])

        # Add CBO's employer benefits and capital gains (not in the CPS).
        benefits = cbo_benefits[(income_year, q)]
        capital  = cps_capital + cbo_capgains[(income_year, q)]

        panel_rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            QUINTILE_NAMES[q],
            "wages":                    round(wages),                        # Wages after the underreporting correction
            "wages_raw":                round(wages_raw),                    # Wages before the correction
            "labor_correction_pct":     round(WAGE_CORRECTION[q] * 100, 2),  # Underreporting correction, %
            "labor_correction_nominal": round(wages - wages_raw),            # Underreporting correction, dollars
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            # Highest ranking income in the quintile, before the size adjustment
            "max_earned_income":        round(float(in_q["rank_income"].max())),
            "n_households":             len(in_q),                           # Sample households in this quintile (unweighted)
            "weighted_households":      round(float(weights.sum())),         # U.S. households this quintile represents
            "survey_year":              survey_year,                         # Survey year
            "pre_1988_flag":            int(pre_1988),                       # 1 = dividends, rent and trusts were one combined variable
        })

    print(f"  processed {income_year}") # Progress message


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(panel_rows)
output_path = os.path.join(OUTPUT_DIR, "earned_income_panel.csv")
panel.to_csv(output_path, index=False)
print(f"\nWrote {len(panel)} rows to {output_path}")
