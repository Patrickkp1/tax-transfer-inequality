"""
income_after_taxes_transfers_panel_v11.py
=========================================

How much income does the average household in each quintile have after
taxes and transfers?  For each year from 1979 to 2022, we take earnings,
government benefits and taxes from the three earlier panels.  We estimate
private transfers here.

    income after taxes and transfers = earned income
                                     + government transfers
                                     + private transfers
                                     - taxes

Example: households in one quintile earn $50,000 on average and pay
$12,000 in taxes.  They receive $10,000 from government and $1,000 in
private support.  That leaves $49,000 per household:
$50,000 + $10,000 + $1,000 - $12,000 = $49,000.

The same group pays $2,000 net to government.  Private support explains
why income falls by only $1,000 even though net taxes are $2,000.

For the program and tax definitions, see transfer_distribution_panel_v30.py
and tax_distribution_panel_v16.py.


Output columns
--------------
We report income, transfers and taxes in current dollars per household
unless the column specifies another unit.

    earned               earned income from the earlier panel plus
                         corporate income and business property taxes
                         assigned to households in the tax panel

    govt_transfers       government transfers (transfer panel)

    priv_transfers       private transfers (estimated here, see below)

    ibt                  income before taxes = earned + govt_transfers
                         + priv_transfers

    taxes                federal + state and local taxes (tax panel)

    iat                  income after taxes and transfers = ibt - taxes

    iat_pct_earned       iat as a percentage of earned income.  A value
                         above 100 means government and private transfers
                         together exceed taxes.

    net_tax_pct_earned   (taxes - govt_transfers) as a percentage of
                         earned income.  A negative value means government
                         transfers alone exceed taxes.  Private receipts
                         do not affect this measure.

    people_per_household average household size in the quintile (CBO
                         Table 1: people / households)

    earned_per_person    earned / people_per_household (dollars per person)

    iat_per_person       iat / people_per_household (dollars per person)

    earned_size_adjusted earned / square root of people_per_household

    iat_size_adjusted    iat / square root of people_per_household

Each year has five quintile rows and an "Average" row.  For that row, we
weight earned income, transfers and taxes by each quintile's household
count (CBO Table 1).  We calculate the percentages from those averages
and use total people divided by total households for average size.
We report both percentages as zero when earned income is zero or negative.


Why add corporate and business property taxes to earned income?
---------------------------------------------------------------
Businesses pay these taxes out of income that would otherwise go to
owners and, in the case of corporate income taxes, to workers as well.
The tax panel assigns the taxes to the households that bear them.  We
add the same amounts to earned income so they enter the measured tax
rate without reducing after-tax income a second time.  We follow CBO
for corporate income taxes and Auten and Splinter for business property
taxes.

    Example: with $300,000 in earned income before this adjustment,
    $12,000 in corporate taxes and $15,000 in business property taxes,
    we report $300,000 + $12,000 + $15,000 = $327,000 in earned income.
    We also include the $27,000 in taxes.


Private transfers
-----------------
We add two estimates of private receipts.

1. CPS receipts.  We include child support (INCCHILD), alimony (INCALIM),
   financial help from outside the household (INCASIST) and other income
   (INCOTHER).  Before the 1988 survey, INCALOTH combined these sources.
   From the 2015 survey on, INCOTHER includes alimony.  We set each
   negative amount to zero, sum receipts across household members and
   calculate the weighted mean per household in each quintile.

   As in Census money income, we count receipts without deducting payments
   from other households.  Child support, alimony and outside help can
   therefore appear twice, in the payer's earnings and in the recipient's
   transfers.  The Supplemental Poverty Measure (SPM) subtracts child
   support paid (Census SPM technical documentation, section 4.3.2).
   The CPS first asked about payments in the 2010 survey, so deducting
   them would break the series in income year 2009.
   https://www2.census.gov/programs-surveys/supplemental-poverty-measure/technical-documentation/spm_techdoc.pdf
   Example: a father pays $6,000 a year in child support from his wages.
   We count the $6,000 in his wages and in the mother's private transfers.

   INCOTHER also includes severance pay, hobby income and foster care
   payments.  The government transfer panel may already include foster
   care payments.  We retain INCOTHER for comparability with surveys
   before 1988, when INCALOTH combined these amounts with child support,
   alimony and outside help.
   https://cps.ipums.org/cps-action/variables/INCOTHER
   https://cps.ipums.org/cps-action/variables/INCALOTH

2. Estimated charitable giving for the poor:

       30.6% x (Giving USA total giving - gifts to foundations)

   For every year, we use the share of 2005 household giving
   "focused on the needs of the poor" (Center on Philanthropy at Indiana
   University, 2007, Table 26, p. 31).  We exclude gifts to foundations
   to avoid counting them again when foundations make grants (p. 14).

   The study estimated the 30.6% share from $252.55 billion in household
   giving (p. 28).  We apply it to Giving USA totals for all donors.
   For 2005, we estimate $82 billion, compared with the study's $77.3
   billion.  The share includes 4.6 percentage points for "other" giving
   (p. 31), which includes international aid.  That aid does not reach
   U.S. households, but the study does not report it separately, so we
   cannot exclude it.  We do not deduct gifts from donors' incomes.

   https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content

   Each year, we allocate giving by each quintile's share of all poor
   households in the weighted CPS sample.  We classify a household as poor
   if its householder falls below the official poverty line (OFFPOV).
   We divide each quintile's allocation by its total household count
   from CBO Table 1, including households above the poverty line.

   Example: of $100 billion for the poor, we assign $60 billion to the
   bottom quintile if it contains 60% of poor households.  With 30 million
   households in that quintile, $60 billion / 30 million = $2,000 per household.


Ranking households
------------------
As in the earned income script, we rank CPS households by income divided
by the square root of household size.  Ranking income includes wages,
farm and nonfarm self-employment income, estimated employer benefits,
pensions and other retirement income, interest, dividends and rent.
Households with negative income remain in the sample.  We keep each
household together, so each quintile contains roughly 20% of people,
not necessarily 20% of households.

We combine quintile averages, not records for the same households.
The CPS ranking determines the groups we use for labor income, CPS
capital income and private receipts.  CBO's ranking includes realized
gains, which ours excludes.  We use CBO averages for benefits and
realized gains, and match the tax and government transfer panels by
year and quintile.


Per person and size-adjusted columns
------------------------------------
In 2022, households averaged 2.0 people in the bottom quintile and 2.6
in the top quintile.  Comparing income per household therefore gives a
larger top-to-bottom ratio than comparing income per person.  When two
quintiles have equal populations, the ratio of their per-person incomes
equals the ratio of their total incomes.

For the size adjustment, we follow CBO and the OECD in dividing by the
square root of household size.  A household of four needs twice the
income of a person living alone to have the same adjusted income.  The
output columns approximate this adjustment using each group's mean income
and mean household size.  For ranking, we adjust each household separately.

    Example: $80,000 for a household of four is $20,000 per person
    and $80,000 / 2 = $40,000 after the size adjustment.


Data rules
----------
- The 2014 survey used two questionnaires.  Like the earned income and
  tax scripts, we use the redesigned 3/8 sample (HFLAG == 1) to keep
  income year 2013 comparable with later years.

- From the 2019 survey (2018 income) on, INCRETIR excludes pensions
  and annuities.  For ranking only, we replace it with the sum of
  INCPEN1, INCPEN2, INCRANN, INCRET1 and INCRET2.  If any of these
  columns is absent, we issue a warning and retain INCRETIR.

- We require a value for every year and quintile for each measure we
  read from the three panels and for CBO Table 1 population counts.
  We also require both Giving USA inputs for each year, CPS records
  for each survey and a positive weighted count of poor households
  across all quintiles in each survey.

- In the CPS income and weight fields we use, we treat blanks and
  nonnumeric entries as zero.  We also set income values at or above
  the relevant "not in universe" code to zero.  We exclude households
  with nonpositive weights.


Output
------
output/income_after_taxes_transfers_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# From <repo>/src/, we search <repo>/data/raw/ for raw inputs and read
# and write panels in <repo>/output/.  The DATA_ROOT and OUTPUT_DIR
# environment variables override these defaults.

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start):
    # We check the starting folder and up to seven parents for data/raw/.
    # If none contains it, we use the starting folder.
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


def find_file(pattern):
    """Return the last matching path in alphabetical order or raise FileNotFoundError."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    return matches[-1]


YEARS     = range(1979, 2023)   # income years 1979-2022
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# Estimated share of giving focused on the poor (Indiana University, 2007).
GIVING_SHARE_TO_POOR = 0.306

# As in the earned income script, we estimate benefits not in CPS wages
# at 21.6% of compensation for ranking only (BLS Employer Costs for
# Employee Compensation).  Wages account for the remaining 78.4%.
# Example: $50,000 x 0.216 / 0.784 gives $13,776 in benefits, or 21.6%
# of the $63,776 in total compensation.
ECEC_RATE = 0.216

# IPUMS uses a string of 9s when a question does not apply to a person,
# as with wage questions for young children.  The five-digit fields
# INCDRT and INCALOTH use 99999 for "not in universe".
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM":  99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":   9999999,
    "INCASIST":  9999999, "INCOTHER":  9999999,
    "INCCHILD":   999999, "INCALIM":    999999,
    "INCDRT":      99999, "INCALOTH":    99999,
}


# ----------------------------------------------------------------------------
# Step 1: Load the three earlier panels
# ----------------------------------------------------------------------------
# Example: earned.loc[2022, "Top"] gives the top quintile's average earned
# income per household in 2022.

def read_panel(filename, quintile_col, value_col):
    """Arrange one panel variable by year (rows) and quintile (columns)."""
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: {path} not found. Run the earlier scripts first.")
    df = pd.read_csv(path)
    df["q"] = df[quintile_col].str.strip().str.capitalize()   # Example: "bottom " becomes "Bottom".

    # We calculate "Average" below rather than using the input panels' averages.
    table = df[df["q"].isin(QUINTILES)].pivot(index="income_year", columns="q", values=value_col)

    # Reindexing exposes missing years and quintiles as well as empty cells.
    table = table.reindex(index=list(YEARS), columns=QUINTILES)
    if table.isna().any().any():
        raise SystemExit(f"ERROR: {filename} is missing a year or quintile for '{value_col}'.")
    return table


earned     = read_panel("earned_income_panel.csv",         "quintile_name", "total")           # earned income
govt       = read_panel("transfer_distribution_panel.csv", "quintile",      "total_govt")      # government transfers
households = read_panel("transfer_distribution_panel.csv", "quintile",      "hh_per_quintile") # households (CBO Table 1)
taxes      = read_panel("tax_distribution_panel.csv",      "quintile",      "total_taxes")     # all taxes
corporate  = (read_panel("tax_distribution_panel.csv",     "quintile",      "fed_corporate")
              + read_panel("tax_distribution_panel.csv",   "quintile",      "sl_corporate"))
business_property = read_panel("tax_distribution_panel.csv", "quintile", "sl_business_property")

# Total taxes include both business taxes.  Adding them back here lets
# us show who bears them without reducing final income a second time.
earned     = earned + corporate + business_property

# CBO Table 1 provides the population counts we use for mean household size.
cbo_t01 = pd.read_csv(find_file("households_ranked_by_market_inc_table_01_*_1979_*.csv"))
cbo_t01 = cbo_t01[cbo_t01["household_type"] == "all_households"]   # Exclude subgroups such as elderly households.

CBO_GROUPS = {"lowest_quintile": "Bottom", "second_quintile": "Second", "middle_quintile": "Middle",
              "fourth_quintile": "Fourth", "highest_quintile": "Top"}

# We exclude groups such as the top 1% and match the panel's quintile names.
# Example: "lowest_quintile" becomes "Bottom".
cbo_t01 = cbo_t01[cbo_t01["income_group"].isin(CBO_GROUPS)].copy()

# We convert CBO counts from millions of people to people.
# Example: 2022, Bottom = 66.5 (million) x 1,000,000 = 66,500,000 people.
cbo_t01["q"] = cbo_t01["income_group"].map(CBO_GROUPS)
people_count = cbo_t01.pivot(index="year", columns="q", values="num_people").reindex(index=list(YEARS), columns=QUINTILES) * 1e6
if people_count.isna().any().any():
    raise SystemExit("ERROR: CBO Table 1 is missing num_people for a year or quintile.")


# ----------------------------------------------------------------------------
# Step 2: Giving USA totals ($ billions)
# ----------------------------------------------------------------------------
# 1979-2013: Giving USA 2014 Data Tables.  2014-2022: annual report releases.
# Example: $500 billion in gifts less $60 billion to foundations leaves
# $440 billion.  At 30.6%, we attribute $134.6 billion to aid for the poor.
# We convert billions to dollars before calculating amounts per household.

giving = pd.read_csv(find_file("giving_usa_recipients_*.csv")).set_index("year")
giving_to_poor = GIVING_SHARE_TO_POOR * (giving["total_giving_B"] - giving["gifts_to_foundations_B"]) * 1e9
if giving_to_poor.reindex(YEARS).isna().any():
    raise SystemExit("ERROR: Giving USA file is missing total giving or gifts to foundations for some year.")


# ----------------------------------------------------------------------------
# Step 3: Load the CPS extract
# ----------------------------------------------------------------------------

print("Loading CPS ASEC extract...")
cps = pd.read_csv(find_file("cps_00015.csv"), low_memory=False)   # one row per person, every survey year

missing = [c for c in ["YEAR", "SERIAL", "RELATE", "ASECWTH", "OFFPOV"] + list(NIU_CODES)
           if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()
# Each 2014 ASEC sample represented the full population.  We use the
# redesigned 3/8 sample for comparability with later surveys.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# We set blank and nonnumeric entries to zero, along with values at or
# above each variable's "not in universe" code.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
# ASECWTH counts the U.S. households each sample household represents.
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# From the 2019 ASEC on, INCRETIR covers only retirement-account income
# for people aged 58 or older.  For ranking, we instead sum pensions
# (INCPEN1, INCPEN2), annuities (INCRANN) and retirement-account income
# at all ages (INCRET1, INCRET2) when all five columns are available.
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
# Step 4: Build the panel year by year
# ----------------------------------------------------------------------------

def percent(numerator, denominator, digits):
    # Example: percent(49000, 50000, 1) = 98.0.  Nonpositive denominators yield 0.
    return round(numerator / denominator * 100, digits) if denominator > 0 else 0.0


rows = []

for year in YEARS:
    survey_year = year + 1   # The ASEC asks about the previous calendar year.
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")

    # Private transfer variables by survey year (IPUMS):
    #   INCCHILD, INCASIST, INCOTHER  1988 on
    #   INCALIM                       1988-2014 (INCOTHER includes alimony from 2015)
    #   INCALOTH                      up to 1987
    if survey_year < 1988:
        transfer_cols = ["INCALOTH"]
        capital = people["INCDRT"] + people["INCINT"]          # before 1988 dividends, rent and trusts are one variable (INCDRT)
    else:
        transfer_cols = ["INCCHILD", "INCASIST", "INCOTHER"]
        if survey_year <= 2014:
            transfer_cols.append("INCALIM")
        capital = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]

    # We use only positive wages to estimate benefits.  We retain negative
    # income in the ranking and exclude private receipts and realized gains.
    people["rank_income"] = (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
                             + people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
                             + people["INCRETIR"] + capital)

    # We set negative amounts to zero separately for each source of receipts.
    people["private"] = people[transfer_cols].clip(lower=0).sum(axis=1)
    # A household is poor if its householder (RELATE 101) is below the
    # official poverty line (OFFPOV 1).
    people["poor"] = ((people["RELATE"] == 101) & (people["OFFPOV"] == 1)).astype(int)

    # We sum income and receipts by household (SERIAL).  The householder's
    # poverty status applies to the whole household.
    hh = people.groupby("SERIAL").agg(
        weight      = ("ASECWTH",     "first"),    # same for everyone in a household
        rank_income = ("rank_income", "sum"),
        private     = ("private",     "sum"),
        poor        = ("poor",        "max"),
        n_persons   = ("YEAR",        "size"),
    )
    hh = hh[hh["weight"] > 0].copy()

    # Example: a household of four with $100,000 in income ranks at
    # $100,000 / 2 = $50,000 after the size adjustment.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")   # Preserve SERIAL order for ties.
    persons  = hh["weight"] * hh["n_persons"]                # People each household represents

    # We assign the entire household to the quintile containing the midpoint
    # of its share of the ranked population.
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()

    # We number groups 0 through 4 to match the arrays below.
    # Example: a midpoint of 0.40 (40% of the way up) falls in group 2,
    # the middle quintile.  Group 4 starts at 0.8.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        labels=[0, 1, 2, 3, 4],
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)

    # We average receipts using household weights, including nonrecipients.
    # Example: A receives $1,000 and represents 1,500 households.  B receives
    # $0 and represents 500.  The mean is ($1,000 x 1,500 + $0 x 500) /
    # (1,500 + 500) = $750 per household.

    by_q = hh.groupby("quintile")
    reported = ((hh["private"] * hh["weight"]).groupby(hh["quintile"]).sum()
                / by_q["weight"].sum()).reindex(range(5)).values

    # We need the share of all poor households living in this quintile,
    # not the share of this quintile's households that are poor.
    poor_weight = (hh["poor"] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if poor_weight.sum() <= 0:
        raise SystemExit(f"ERROR: no poor households in ASEC {survey_year}. Check OFFPOV.")
    poor_share = poor_weight / poor_weight.sum()

    hh_count     = households.loc[year].values
    person_count = people_count.loc[year].values

    # Poor households determine where we assign the gifts.  We then
    # spread each quintile's dollars over all its households so the
    # average has the same denominator as the CPS receipts.
    private  = np.round(reported + giving_to_poor[year] * poor_share / hh_count)

    # We weight each quintile's mean by its household count.
    # Example: ($10,000 x 30 million + $50,000 x 20 million) /
    # 50 million households = $26,000 per household.
    values = {
        "earned":         earned.loc[year].values,
        "govt_transfers": govt.loc[year].values,
        "priv_transfers": private,
        "taxes":          taxes.loc[year].values,
    }
    year_rows = [{"income_year": year, "quintile": q,
                  "people_per_household": person_count[i] / hh_count[i],
                  **{name: round(float(v[i])) for name, v in values.items()}}
                 for i, q in enumerate(QUINTILES)]
    year_rows.append({"income_year": year, "quintile": "Average",
                      "people_per_household": person_count.sum() / hh_count.sum(),
                      **{name: round(float((v * hh_count).sum() / hh_count.sum()))
                         for name, v in values.items()}})

    # For the national row, calculate rates from the national averages.
    # Averaging the five quintile rates would give a different answer.
    for r in year_rows:
        r["ibt"] = r["earned"] + r["govt_transfers"] + r["priv_transfers"]
        r["iat"] = r["ibt"] - r["taxes"]
        r["iat_pct_earned"]     = percent(r["iat"], r["earned"], 1)
        # Private support raises household income, but it doesn't change
        # what the household pays to or receives from government.
        r["net_tax_pct_earned"] = percent(r["taxes"] - r["govt_transfers"], r["earned"], 2)
        size = r["people_per_household"]
        r["earned_per_person"]    = round(r["earned"] / size)
        r["iat_per_person"]       = round(r["iat"] / size)
        r["earned_size_adjusted"] = round(r["earned"] / np.sqrt(size))
        r["iat_size_adjusted"]    = round(r["iat"] / np.sqrt(size))
        r["people_per_household"] = round(size, 3)
    rows.extend(year_rows)


# ----------------------------------------------------------------------------
# Step 5: Save
# ----------------------------------------------------------------------------

COLUMNS = ["income_year", "quintile", "earned", "govt_transfers", "priv_transfers",
           "ibt", "taxes", "iat", "iat_pct_earned", "net_tax_pct_earned",
           "people_per_household", "earned_per_person", "iat_per_person",
           "earned_size_adjusted", "iat_size_adjusted"]
panel = pd.DataFrame(rows)[COLUMNS]
output_csv = os.path.join(OUTPUT_DIR, "income_after_taxes_transfers_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Saved {len(panel)} rows to {output_csv}")

print("\n2022, dollars per household:")
print(panel[panel["income_year"] == 2022].drop(columns="income_year").to_string(index=False))
