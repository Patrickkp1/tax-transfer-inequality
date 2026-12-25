"""
income_after_taxes_transfers_panel.py
=========================================

Household income before and after taxes and transfers, by quintile,
1979-2022.  This script combines the three earlier panels (earned income,
government transfers and taxes) and adds private transfers, which we
estimate here.

    income after taxes and transfers = earned income
                                     + government transfers
                                     + private transfers
                                     - taxes

Example: a quintile earns $50,000 per household, gets
$10,000 in government transfers and $1,000 in private transfers, and pays
$12,000 in taxes.  Income after taxes and transfers = $50,000 + $10,000
+ $1,000 - $12,000 = $49,000.

For what counts as a transfer, see the docstring of
transfer_distribution_panel.py.  For what counts as a tax, see
tax_distribution_panel.py.


Output columns (dollars per household, current dollars)
-------------------------------------------------------

    earned               earned income (earned income panel) + the
                         corporate income tax & business property tax
                         households bear (tax panel)

    govt_transfers       government transfers (transfer panel)

    priv_transfers       private transfers (estimated here, see below)

    ibt                  income before taxes = earned + govt_transfers
                         + priv_transfers

    taxes                federal + state and local taxes (tax panel)

    iat                  income after taxes and transfers = ibt - taxes

    iat_pct_earned       iat as a percent of earned income.  Above 100
                         means the group gets back more than it pays.

    net_tax_pct_earned   (taxes - govt_transfers) as a percent of earned
                         income: net taxes paid to government.  Private
                         transfers aren't subtracted, since they don't
                         come from government.  Negative when a group
                         gets more from government than it pays.

    people_per_household average household size in the quintile (CBO
                         Table 1: people / households)

    earned_per_person    earned / people_per_household

    iat_per_person       iat / people_per_household

    earned_size_adjusted earned / square root of people_per_household

    iat_size_adjusted    iat / square root of people_per_household

Each year has five quintile rows plus an "Average" row, which weights
each quintile by its number of households (CBO Table 1).


Why add corporate and business property taxes to earned income?
---------------------------------------------------------------
Businesses pay both taxes before their owners (and, for the corporate
tax, workers) ever see the money.  The tax panel counts them as
taxes on the households that bear them, so we add the same dollars to
earned income.  That way they raise measured tax rates but don't lower
income after taxes and transfers for money the household never had.
CBO does this for the corporate tax, and Auten and Splinter do it for
business property taxes.

    Example: CPS earned income $300,000, corporate tax
    borne $12,000, business property tax borne $15,000.  Earned income
    = $300,000 + $12,000 + $15,000 = $327,000, and the $27,000 is also
    in taxes.


Private transfers
-----------------
Private transfers have two parts, which we add together.

1. What CPS households report receiving: child support (INCCHILD),
   alimony (INCALIM), financial help from people outside the household
   (INCASIST) and other income (INCOTHER).  Before the 1988 survey these
   are one variable, INCALOTH.  We add up each person's amounts to the
   household, rank households the same way as the earned income script,
   and take the weighted average per household in each quintile.  Amounts
   are used as reported.

   We count what households receive, as Census money income does, but we
   don't subtract what other households pay out.  So child support,
   alimony and outside help are counted twice overall: once in the
   payer's earnings and again in the receiver's private transfers (Census
   SPM technical documentation, section 4.3.2).  The SPM subtracts child
   support paid, but the CPS only asks about it from the 2010 survey on,
   so subtracting it would break the series in 2009.
   https://www2.census.gov/programs-surveys/supplemental-poverty-measure/technical-documentation/spm_techdoc.pdf
   As an example: a father pays $6,000 a year in child support.  It's in
   his wages and in the mother's private transfers.

   INCOTHER is a catch-all.  Besides private income it holds severance
   pay, hobby income and foster care payments, and the foster care
   payments may already be in the government transfer panel.  We keep it
   because before the 1988 survey the same income is lumped into
   INCALOTH with child support, alimony and outside help, so dropping it
   from 1988 on would make the series jump in 1988.  Alimony is inside
   INCOTHER from the 2015 survey on as well.
   https://cps.ipums.org/cps-action/variables/INCOTHER
   https://cps.ipums.org/cps-action/variables/INCALOTH

2. Charitable giving that reaches the poor:

       30.6% x (Giving USA total giving - gifts to foundations)

   30.6% is the share of 2005 giving "focused on the needs of the poor"
   (Center on Philanthropy at Indiana University, 2007, Table 26, p. 31),
   used for every year.  Gifts to foundations are taken out because that
   money is double counted when foundations make grants (p. 14).

   Two limits.  The 30.6% is a share of household giving (a $252.55
   billion base, p. 28), and we apply it to Giving USA giving from all
   donors.  The two bases are close: in 2005 our formula gives $82
   billion against Indiana's own $77.3 billion.  The 30.6% also includes
   an "other" category (4.6 points, p. 31) that holds international aid,
   which doesn't reach U.S. households.  The study doesn't split it out,
   so we leave it in.  Like child support, the giving is also still in
   the donors' income, since we don't subtract it from them.

   https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content

   The charity total is split by each quintile's share of poor households
   in the CPS, where a household is poor if its householder is below the
   official poverty line (the Census variable OFFPOV).  The shares are
   recomputed every year, and each quintile's amount is then divided by
   its number of households.

   Example: $100 billion reaches the poor, and the bottom quintile holds
   60% of poor households and has 30 million households.
   That's $60 billion / 30 million = $2,000 per household.


Ranking households
------------------
We rank households the same way as the earned income script.  We sort
CPS households by income divided by the square root of household size,
then cut them into five groups that each hold 20% of people (not 20% of
households).  The ranking income is
wages, self-employment and farm income, an estimate of employer benefits,
pensions and retirement income, and interest, dividends and rent.

The quintile rows mix two sources: earned income and private transfers
are measured on CPS households, while taxes and government transfers
follow CBO's quintiles.  Both rank households the same way, but they are
technically not the same households.


Per person and size-adjusted columns
------------------------------------
Bottom-quintile households are smaller than top-quintile households (2.0
against 2.6 people in 2022), so a per-household comparison overstates the
gap between people.  Each CBO quintile holds the same number of people,
so the per-person ratio of two quintiles is also the ratio of their total
dollars.  The size-adjusted columns divide by the square root of
household size, the adjustment CBO and the OECD use: a household of four
needs twice, not four times, the income of one person.  It is applied to
the quintile average, not household by household, so it is approximate.

    Example: $80,000 for a household of 4 is $20,000
    per person and $80,000 / 2 = $40,000 size-adjusted.


Data rules
----------
- 2014 survey: the Census ran two versions that year.  We keep the
  redesigned 3/8 sample (HFLAG == 1), as the earned income and tax
  scripts do, so income year 2013 matches later years.

- From the 2019 survey on, IPUMS INCRETIR no longer covers pensions, so
  pension income is rebuilt from INCPEN1, INCPEN2, INCRANN, INCRET1 and
  INCRET2 (used only for ranking).

- Missing data: if an input is missing a year or quintile, the script
  stops with an error.  It never fills the gap with zero.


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
# The script lives in <repo>/src/.  Raw inputs are searched for anywhere
# under <repo>/data/raw/.  The earlier panels are read from <repo>/output/,
# and the result is written there too.  Set DATA_ROOT or OUTPUT_DIR to override.

HERE = os.path.dirname(os.path.abspath(__file__))   # the folder this script is saved in


def find_repo_root(start):
    # Walk up from the script's folder (at most 8 levels) to the first folder
    # that contains data/raw/.  If none is found, use the script's folder.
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
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    return matches[-1]


YEARS     = range(1979, 2023)   # income years 1979-2022 (range stops before 2023)
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# Share of charitable giving that reaches the poor (Indiana University, 2007; see the docstring)
GIVING_SHARE_TO_POOR = 0.306

# BLS Employer Costs for Employee Compensation: benefits are about 21.6% of
# compensation.  We use this only to rank households, as in the earned
# income script.  The CPS has wages but not employer benefits, so we
# estimate benefits from wages:
#     benefits = wages x 0.216 / (1 - 0.216)

# Example: $50,000 wages -> $50,000 x 0.216 / 0.784 = $13,776
# benefits, so pay + benefits = $63,776, and $13,776 is 21.6% of that.
ECEC_RATE = 0.216

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
# "Not in universe" means the question didn't apply to that person (e.g. a
# child asked about wages), and IPUMS fills it with a string of 9s.
# INCDRT and INCALOTH are 5-digit variables (99999 = not in universe).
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
# Each panel becomes a table with one row per year and one column per quintile.

# Example: earned.loc[2022, "Top"] = the top quintile's earned income in 2022.

def read_panel(filename, quintile_col, value_col):
    """Read one column of an earlier panel as a year x quintile table."""
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: {path} not found. Run the earlier scripts first.")
    df = pd.read_csv(path)
    df["q"] = df[quintile_col].str.strip().str.capitalize()   # "bottom " -> "Bottom", so names match

    # Keep the five quintile rows (drop "Average") and reshape them into a grid:
    # one row per year, one column per quintile.
    table = df[df["q"].isin(QUINTILES)].pivot(index="income_year", columns="q", values=value_col)

    # Make sure every year 1979-2022 is there and the columns run Bottom to Top.
    # A missing year or quintile shows up as a blank, which stops the script below.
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

# Corporate and business property taxes are paid out of business income
# before owners see it, so we add them back to earned income (the corporate
# tax as in CBO, the business property tax as in Auten-Splinter).
earned     = earned + corporate + business_property

# People per quintile, from CBO Table 1.  We later divide this by households
# to get people per household (used for the per-person and size-adjusted columns).
cbo_t01 = pd.read_csv(find_file("households_ranked_by_market_inc_table_01_*_1979_*.csv"))
cbo_t01 = cbo_t01[cbo_t01["household_type"] == "all_households"]   # all households, not just e.g. elderly

CBO_GROUPS = {"lowest_quintile": "Bottom", "second_quintile": "Second", "middle_quintile": "Middle",
              "fourth_quintile": "Fourth", "highest_quintile": "Top"}

# Table 1 also has rows for groups like the top 1 percent.  Keep only the
# five quintiles, then give each one our name ("lowest_quintile" -> "Bottom").
cbo_t01 = cbo_t01[cbo_t01["income_group"].isin(CBO_GROUPS)].copy()

# Reshape into a grid: one row per year, one column per quintile.  Each cell
# is how many people are in that quintile that year.  CBO reports people in
# millions, so x 1e6 turns it into people.
# Example: 2022, Bottom = 66.5 (million) x 1,000,000 = 66,500,000 people.
cbo_t01["q"] = cbo_t01["income_group"].map(CBO_GROUPS)
people_count = cbo_t01.pivot(index="year", columns="q", values="num_people").reindex(index=list(YEARS), columns=QUINTILES) * 1e6
if people_count.isna().any().any():
    raise SystemExit("ERROR: CBO Table 1 is missing num_people for a year or quintile.")


# ----------------------------------------------------------------------------
# Step 2: Giving USA totals ($ billions)
# ----------------------------------------------------------------------------
# 1979-2013: Giving USA 2014 Data Tables.  2014-2022: annual report releases.
# Example: $500B total giving - $60B to foundations = $440B, and
# x 30.6% = $134.6B that reaches the poor.

# Giving USA reports billions (500 = $500 billion).  x 1e9 turns that into
# dollars, so we can divide by households later to get dollars per household.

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
# 2014 ASEC has two split samples, each weighted to the full population.
# Keep the 3/8 redesigned file (HFLAG == 1) so income year 2013 matches 2014+.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# A blank means the variable was not collected that year, so it becomes 0.
# Then any "not in universe" code (a string of 9s) also becomes 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
# ASECWTH = household weight: how many U.S. households this one stands for.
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
# Step 4: Build the panel year by year
# ----------------------------------------------------------------------------

def percent(numerator, denominator, digits):
    # e.g. percent(49000, 50000, 1) = 98.0.  Returns 0 instead of dividing by zero.
    return round(numerator / denominator * 100, digits) if denominator > 0 else 0.0


rows = []

for year in YEARS:
    survey_year = year + 1                  # the ASEC asks about last year
    people = cps[cps["YEAR"] == survey_year].copy()   # everyone in this year's survey
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")

    # Private transfer variables by survey year (IPUMS):
    #   INCCHILD, INCASIST, INCOTHER  1988 on
    #   INCALIM                       1988-2014 (alimony is inside INCOTHER after)
    #   INCALOTH                      up to 1987
    if survey_year < 1988:
        transfer_cols = ["INCALOTH"]
        capital = people["INCDRT"] + people["INCINT"]          # before 1988 dividends, rent and trusts are one variable (INCDRT)
    else:
        transfer_cols = ["INCCHILD", "INCASIST", "INCOTHER"]
        if survey_year <= 2014:
            transfer_cols.append("INCALIM")
        capital = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]

    # Ranking income: same definition as the earned income script.
    # wages + self-employment + farm + estimated employer benefits + retirement + capital.
    # Negative wages are set to 0 before estimating benefits (clip), since no one gets negative benefits.
    people["rank_income"] = (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
                             + people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
                             + people["INCRETIR"] + capital)

    # Each person's private transfers (negative amounts set to 0).
    people["private"] = people[transfer_cols].clip(lower=0).sum(axis=1)
    # A household is poor if its householder (RELATE 101) is below the
    # official poverty line (OFFPOV 1).
    people["poor"] = ((people["RELATE"] == 101) & (people["OFFPOV"] == 1)).astype(int)

    # Roll people up into households.  SERIAL is the household ID.
    # Income and transfers are added up, the household is poor if its
    # householder is, and n_persons counts how many people live in it.
    hh = people.groupby("SERIAL").agg(
        weight      = ("ASECWTH",     "first"),    # same for everyone in a household
        rank_income = ("rank_income", "sum"),
        private     = ("private",     "sum"),
        poor        = ("poor",        "max"),
        n_persons   = ("YEAR",        "size"),
    )
    hh = hh[hh["weight"] > 0].copy()   # drop households with no weight (they stand for no one)

    # CBO-style quintiles: sort by size-adjusted income, and put each household
    # in the quintile that holds the middle of its people.
    # Size-adjusted: a family of 4 with $100,000 counts as $100,000 / 2 = $50,000.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")   # poorest to richest; mergesort keeps ties in a fixed order
    persons  = hh["weight"] * hh["n_persons"]                 # U.S. people each household stands for

    # As in the earned income script, the midpoint lines everyone up poorest to richest
    # and tells us where this household's middle person stands, as a share of the line
    # (0.40 = 40% of the way up).
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()

    # Midpoint 0-0.2 sorts into quintile 0 (bottom), 0.2-0.4 -> 1, ..., 0.8-1 -> 4 (top).
    # Same pd.cut as the earned income script, numbered 0-4 to match the five slots below.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[0, 1, 2, 3, 4],              # group numbers
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)

    # Average reported private transfers per household in each quintile.
    # Each CPS household counts as many times as its weight (ASECWTH), the number
    # of U.S. households it stands for.

    # Example: household A got $1,000 and stands for 1,500 households, and B got
    # $0 and stands for 500.  ($1,000 x 1,500 + $0 x 500) / (1,500 + 500) = $750
    # per household.

    by_q = hh.groupby("quintile")
    reported = ((hh["private"] * hh["weight"]).groupby(hh["quintile"]).sum()
                / by_q["weight"].sum()).reindex(range(5)).values

    # Each quintile's share of poor households (weighted count, then divided by the total).
    poor_weight = (hh["poor"] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if poor_weight.sum() <= 0:
        raise SystemExit(f"ERROR: no poor households in ASEC {survey_year}. Check OFFPOV.")
    poor_share = poor_weight / poor_weight.sum()

    hh_count     = households.loc[year].values     # five numbers: households in each quintile
    person_count = people_count.loc[year].values   # five numbers: people in each quintile

    # Private transfers per household = what CPS households report (child support, alimony, etc.)
    #   + charity to the poor x this quintile's share of poor households / its households.
    private  = np.round(reported + giving_to_poor[year] * poor_share / hh_count)

    # One row per quintile, then the "Average" row: each quintile weighted by
    # its households.  Example: $10,000 x 30M + $50,000 x 20M,
    # divided by 50M households = $26,000.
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

    # Fill in the columns built from the four pieces (see the docstring above).
    for r in year_rows:
        r["ibt"] = r["earned"] + r["govt_transfers"] + r["priv_transfers"]
        r["iat"] = r["ibt"] - r["taxes"]
        r["iat_pct_earned"]     = percent(r["iat"], r["earned"], 1)
        # Net taxes paid to government, so private transfers aren't subtracted.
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
