"""
build_earned_income_panel_v13.py
================================

Average earned income per household by quintile, 1979-2022, in current dollars.

    wages          = wages + nonfarm self-employment income + farm income
                     (CPS ASEC)

    benefits       = employer health insurance + employer payroll taxes +
                     other market income (CBO Table 5)

    capital_income = interest + dividends + net rent (CPS ASEC)
                     + realized capital gains (CBO Table 5)

    total          = wages + benefits + capital_income

We rank households by income divided by the square root of household
size.  As in CBO's tables, each quintile contains about a fifth of the
people.  A quintile with smaller households therefore contains more
households.  The tax and private transfer scripts use the same rule.

The income we use to rank a household differs from what we report for
its quintile.  To rank households, we use CPS retirement income and
estimate employer benefits from wages.  We keep negative incomes.
Unlike CBO, we leave realized gains out of the ranking because the CPS
does not ask about them.  Once we know each household's quintile, we
use CBO's averages for benefits and realized gains.  Adding CPS retirement
income again would count it twice: CBO includes it in other market income.

    https://www.cbo.gov/system/files/2026-01/61911-Household-Income-2022.pdf

We take wages as reported.  For 2007-2012, Rothbaum found that CPS wages
and salaries came to 96-99% of the national accounts total after adjusting
the benchmark to make the two comparable (Census SEHSD WP 2015-01,
section 4.1).  That tells us how the totals compare, not whether wages
are accurate for any one household.  For benefits and realized gains we
turn to CBO.  The transfer script scales payments to program totals.

    https://www.census.gov/content/dam/Census/library/working-papers/2015/demo/SEHSD-WP2015-01.pdf

We use the PCE price index to convert CBO Table 5 from 2022 dollars to
each income year's dollars before combining it with CPS income.

Output: output/earned_income_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# We search <repo>/data/raw/ for inputs and write the panel to <repo>/output/.

HERE = os.path.dirname(os.path.abspath(__file__))  # <repo>/src/


# We check the starting folder and up to seven parents for data/raw/.
# If none contains it, we use the starting folder.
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

DATA_ROOT  = os.path.join(REPO_ROOT, "data", "raw")

OUTPUT_DIR = os.path.join(REPO_ROOT, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)


def find_file(pattern):
    # We select the last matching path in alphabetical order, not by file date.
    # Example: in otherwise identical paths, 2023 follows 2022.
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

# We include CBO's other_market_inc in "benefits".  Most of it comes from
# pensions and retirement accounts.
#
# We exclude employee_contrib_deferred_comp because CPS wages already
# include employee contributions to plans such as 401(k)s and 403(b)s.
# The Census ASEC data dictionary measures wages
# "before deductions are made for taxes, bonds, pensions, union dues, etc."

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

# BLS Employer Costs for Employee Compensation, September 2015: benefits
# accounted for 31.4% of civilian compensation.  CPS wages already include
# paid leave (7.0%) and supplemental pay such as bonuses and overtime (2.8%).
# That leaves 21.6% for health insurance, retirement and employer payroll taxes.

# https://www.bls.gov/news.release/archives/ecec_12092015.pdf


# We use this rate only for ranking.  Reported benefits come from CBO Table 5.
ECEC_RATE = 0.216


# ----------------------------------------------------------------------------
# Step 1: Load the CPS extract
# ----------------------------------------------------------------------------

print("\nLoading CPS ASEC extract...")
cps = pd.read_csv(CPS_FILE, low_memory=False)
print(f"  {len(cps):,} person records")

required = ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES)
missing = []

for c in required:
    if c not in cps.columns:
        missing.append(c)

if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

# When ASECFLAG is available, we exclude regular monthly Current Population
# Survey records.  The Annual Social and Economic Supplement (ASEC) asks
# about annual income.

if "ASECFLAG" in cps.columns:
    cps = cps[cps["ASECFLAG"] == 1].copy()

# The 2014 ASEC used two questionnaires for 2013 income.  Each sample
# represented the full population.  For comparability with later years,
# we keep the 3/8 sample that received the redesigned questions (HFLAG == 1).
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")

cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# We set blank and nonnumeric entries to zero, as well as values at or
# above each variable's "not in universe" code.  A blank can indicate that
# the survey did not collect a variable, as with INCDIVID before 1988.

for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0

# ASECWTH counts the U.S. households each sample household represents.
# Blank or nonnumeric weights become zero.  We exclude nonpositive weights below.
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# ----------------------------------------------------------------------------
# Rebuild retirement income for survey years 2019 and later
# ----------------------------------------------------------------------------
# Before the 2019 ASEC, INCRETIR included pensions, annuities and
# retirement-account withdrawals.  Since then, it has covered only
# retirement-account income for people aged 58 or older.  For ranking,
# we replace it with the sum of five variables covering all three sources
# at all ages.  The 2019 survey reports income for 2018.

PENSION_2019_ON = [
    "INCPEN1",   # first pension payer, such as a company pension plan
    "INCPEN2",   # second pension payer, if any
    "INCRANN",   # annuity income
    "INCRET1",   # first retirement account, such as a 401(k) or IRA
    "INCRET2",   # second retirement account, if any
]

# Rebuild only if the IPUMS extract has all five variables.
has_all_pension_vars = True

for c in PENSION_2019_ON:
    if c not in cps.columns:
        has_all_pension_vars = False

if has_all_pension_vars:

    rebuilt = pd.Series(0.0, index=cps.index)

    for col in PENSION_2019_ON:
        # As above, we count blanks, nonnumeric entries and values at or
        # above the "not in universe" code (9,999,999) as zero.
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)
        rebuilt += values.where(values < 9999999, 0)

    # We keep the original INCRETIR for earlier surveys.
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]

else:
    # If any of the five columns is missing, we retain INCRETIR.  The narrower
    # measure can lower retirees' ranks from income year 2018 onward.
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

# We exclude household subgroups such as "nonelderly_childless_hh" and
# income groups outside the five quintiles, such as "top_1_percent".
cbo = cbo[(cbo["household_type"] == "all_households")
          & (cbo["income_group"].isin(CBO_QUINTILES))].copy()

# We number CBO groups from 1 ("lowest_quintile") to 5 ("highest_quintile")
# to match the CPS groups.
cbo["quintile"] = cbo["income_group"].map(CBO_QUINTILES)

pce = pd.read_csv(PCE_FILE)
# We use the year from each FRED date, such as 1979-01-01.
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year

# We reverse CBO's inflation adjustment using BEA's PCE price index.
# Each year's conversion factor is its index divided by the 2022 index.
# Example: the factor is about 0.30 for 1979 and 1.00 for 2022.
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))

cbo["factor"]   = cbo["year"].map(to_current_dollars)
cbo["benefits"] = cbo[CBO_BENEFIT_COLS].sum(axis=1) * cbo["factor"]
cbo["capgains"] = cbo["capital_gains"] * cbo["factor"]


# Example: cbo_benefits[(1979, 1)] gives average employer benefits plus
# other market income per household in the bottom quintile in 1979.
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

    # Before 1988, INCDRT combined dividends, rent and trust income.
    # From the 1988 survey on, we use separate dividend and rental income
    # fields.  We include interest in both periods.
    pre_1988 = survey_year < 1988

    if pre_1988:
        people["capital"] = (
            people["INCDRT"]
            + people["INCINT"]             # interest income (bank accounts, bonds)
        )
    else:
        people["capital"] = (
            people["INCDIVID"]             # dividend income (stocks, mutual funds)
            + people["INCINT"]             # interest income (bank accounts, bonds)
            + people["INCRENT"]            # net rental income
        )

    # The output column "wages" includes nonfarm business and farm income.
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]

    # CBO reports benefits by quintile, so we need a separate estimate
    # to rank households.  We use only positive wages, not business or
    # farm income.  Benefits account for 21.6% of compensation and wages
    # for 78.4%, so benefits per wage dollar are 0.216 / 0.784, about 0.28.
    # Example: $50,000 x 0.216 / 0.784 gives about $13,800 in benefits.
    people["benefit_proxy"] = (
        people["INCWAGE"].clip(lower=0)
        * ECEC_RATE / (1 - ECEC_RATE)
        )

    # Members of a household share a SERIAL and a weight.  We sum their
    # incomes, count each member and use the household weight once.
    hh = people.groupby("SERIAL").agg(
        weight        = ("ASECWTH",       "first"),
        labor         = ("labor",         "sum"),
        capital       = ("capital",       "sum"),
        benefit_proxy = ("benefit_proxy", "sum"), # estimated employer benefits (ranking only)
        pension       = ("INCRETIR",      "sum"), # retirement income (ranking only)
        n_persons     = ("YEAR",          "size"),
    ).reset_index()
    hh = hh[hh["weight"] > 0].copy()


    # We divide ranking income by the square root of household size, even
    # when income is negative.  A household of four needs twice the income
    # of a person living alone to have the same adjusted income.
    hh["rank_income"] = hh["labor"] + hh["benefit_proxy"] + hh["pension"] + hh["capital"]
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])

    # The stable sort ("mergesort") preserves SERIAL order for ties.
    hh = hh.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)

    # For quintile boundaries, we weight households by the number of people
    # they represent.  Example: a weight of 1,500 x 4 members = 6,000 people.
    persons  = hh["weight"] * hh["n_persons"]

    # A household can straddle a cutoff.  We use its midpoint so everyone
    # in the household ends up in the same quintile.
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()

    # Example: a midpoint of 0.40 (40% of the way up) starts the third
    # quintile.  The top quintile starts at 0.8.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=[1, 2, 3, 4, 5],
        right=False,                         # 0.2 goes in quintile 2, not quintile 1
    ).astype(int)

    # People determine the cutoffs.  For the average per household, we
    # go back to the household weight alone.
    for q in [1, 2, 3, 4, 5]:
        in_q    = hh[hh["quintile"] == q]
        weights = in_q["weight"]

        wages       = float(np.average(in_q["labor"],   weights=weights))
        cps_capital = float(np.average(in_q["capital"], weights=weights))

        # CBO's benefits replace both inputs used for ranking: our estimate
        # of employer benefits and CPS retirement income.  Realized gains
        # go with the interest, dividends and rent reported in the CPS.
        benefits = cbo_benefits[(income_year, q)]
        capital  = cps_capital + cbo_capgains[(income_year, q)]

        panel_rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            QUINTILE_NAMES[q],
            "wages":                    round(wages),                        # Wages + self-employment + farm income
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            # Maximum unadjusted ranking income, not the quintile cutoff.
            "max_earned_income":        round(float(in_q["rank_income"].max())),
            "n_households":             len(in_q),                           # Sample households in this quintile (unweighted)
            "weighted_households":      round(float(weights.sum())),         # U.S. households this quintile represents
            "survey_year":              survey_year,
            "pre_1988_flag":            int(pre_1988),                       # 1 = dividends, rent and trusts were one combined variable
        })

    print(f"  processed {income_year}")


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(panel_rows)
output_path = os.path.join(OUTPUT_DIR, "earned_income_panel.csv")
panel.to_csv(output_path, index=False)
print(f"\nWrote {len(panel)} rows to {output_path}")
