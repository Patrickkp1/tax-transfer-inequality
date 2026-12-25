"""
income_after_taxes_transfers_panel_v8.py
========================================

Household income before and after taxes and transfers, by quintile,
1979-2022.  This script puts the three earlier panels together and adds
private transfers, which are estimated here.

Reads from output/:
    earned_income_panel.csv            column: total
    transfer_distribution_panel.csv    columns: total_govt, hh_per_quintile
    tax_distribution_panel.csv         columns: total_taxes, fed_corporate,
                                                sl_corporate, sl_business_property

Output columns (dollars per household, current dollars):
    earned               earned income, including the corporate income tax
                         and business property tax households bear (CPS
                         earned income + fed_corporate + sl_corporate
                         + sl_business_property from the tax panel)
    govt_transfers       government transfers
    priv_transfers       private transfers
    ibt                  income before taxes = earned + govt + private transfers
    taxes                federal + state and local taxes
    iat                  income after taxes = ibt - taxes
    iat_pct_earned       iat as a percent of earned income
    net_tax_pct_earned   (taxes - govt transfers - private transfers) as a
                         percent of earned income.  Negative when a group
                         receives more than it pays.
    people_per_household average household size in the quintile (CBO Table 1:
                         people / households)
    earned_per_person    earned / people_per_household
    iat_per_person       iat / people_per_household
    earned_size_adjusted earned / square root of people_per_household
    iat_size_adjusted    iat / square root of people_per_household

Per person and size-adjusted columns
------------------------------------
Bottom-quintile households are smaller than top-quintile households (2.0
against 2.6 people in 2022), so a per-household comparison overstates the
gap between people.  Each CBO quintile holds the same number of people, so
the per-person ratio of two quintiles is also the ratio of their total
dollars.  The size-adjusted columns divide by the square root of household
size, the adjustment CBO and the OECD use: a household of four needs twice,
not four times, the income of one person.  It is applied to the quintile
average, not household by household, so it is approximate.

The "Average" row weights each quintile by its number of households (CBO
Table 1, carried in the transfer panel).  Note that the quintile rows mix
two sources: earned income and private transfers are measured on CPS
households, while taxes and government transfers follow CBO's quintiles.
Both rank households the same way, but they are not the same households.

Private transfers
-----------------
Two parts.

1. What CPS households report receiving: child support (INCCHILD), alimony
   (INCALIM), financial help from outside the household (INCASIST) and other
   income (INCOTHER).  Before the 1988 survey these are one variable,
   INCALOTH.  Person amounts are added up to the household, households are
   ranked the same way as in the earned income script, and the quintile
   value is the weighted average per household.  Amounts are used as
   reported.

2. Charitable giving that reaches the poor:
       30.6% x (Giving USA total giving - gifts to foundations)
   30.6% is the share of 2005 giving "focused on the needs of the poor"
   (Center on Philanthropy at Indiana University, 2007, Table 26, p. 31),
   used for every year.  Gifts to foundations are taken out because that
   money is counted again when foundations make grants (p. 14).
   https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content
   The total is split across quintiles by each quintile's share of poor
   households in the CPS (householder below the official poverty line),
   recomputed every year, and divided by the quintile's households.

v7 changes (vs v6)
------------------
1. Added people_per_household and the per-person and size-adjusted
   columns.  No earlier column changes.
2. 2014 ASEC: keep only the 3/8 redesigned sample (HFLAG == 1), as the
   earned income and tax scripts do.  Affects private transfers in income
   year 2013 only.
3. Ranking, income years 2018-2022: pension and retirement income is rebuilt
   from INCPEN1, INCPEN2, INCRANN, INCRET1 and INCRET2 (INCRETIR changed
   meaning in the 2019 ASEC), as in earned income v5.

v8 changes (vs v7)
------------------
1. Earned income also includes the state and local business property tax
   (tax panel v12), for the same reason as the corporate tax: it comes out
   of business owners' income before they see it, so it is part of what
   they earned.  Auten and Splinter treat it this way.

v6 changes (vs v5)
------------------
1. Earned income includes the corporate income tax (federal and state),
   the same dollars the tax panel now counts as a tax, as CBO does.  Income
   after taxes and transfers is unchanged.

v5 changes (vs v4)
------------------
1. INCDRT "not in universe" code corrected to 99999 (affects ranking in
   income years 1979-1986 only).
2. Column tax_pct_ibt renamed net_tax_pct_earned: it was never a share of
   income before taxes.
3. The script stops if an input year is missing instead of skipping it or
   using $0 for charitable giving.  Removed out-of-date printed text and
   unused code.

Output: output/income_after_taxes_transfers_panel.csv
"""

import os
import glob
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Raw inputs are searched for anywhere
# under <repo>/data/raw/; the earlier panels are read from <repo>/output/
# and the result is written there.  Set DATA_ROOT or OUTPUT_DIR to override.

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


def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    return matches[-1]


YEARS     = range(1979, 2023)
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# Share of charitable giving that reaches the poor (Indiana University, 2007)
GIVING_SHARE_TO_POOR = 0.306

# BLS Employer Costs for Employee Compensation: benefits are about 21.6% of
# compensation.  Used only to rank households, as in the earned income script.
ECEC_RATE = 0.216

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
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
# Each becomes a table with one row per year and one column per quintile.

def read_panel(filename, quintile_col, value_col):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: {path} not found. Run the earlier scripts first.")
    df = pd.read_csv(path)
    df["q"] = df[quintile_col].str.strip().str.capitalize()
    table = df[df["q"].isin(QUINTILES)].pivot(index="income_year", columns="q", values=value_col)
    table = table.reindex(index=list(YEARS), columns=QUINTILES)
    if table.isna().any().any():
        raise SystemExit(f"ERROR: {filename} is missing a year or quintile for '{value_col}'.")
    return table


earned     = read_panel("earned_income_panel.csv",         "quintile_name", "total")
govt       = read_panel("transfer_distribution_panel.csv", "quintile",      "total_govt")
households = read_panel("transfer_distribution_panel.csv", "quintile",      "hh_per_quintile")
taxes      = read_panel("tax_distribution_panel.csv",      "quintile",      "total_taxes")
corporate  = (read_panel("tax_distribution_panel.csv",     "quintile",      "fed_corporate")
              + read_panel("tax_distribution_panel.csv",   "quintile",      "sl_corporate"))
business_property = read_panel("tax_distribution_panel.csv", "quintile", "sl_business_property")
# Both taxes are paid out of business income before owners see it, so we add them back
# to earned income (corporate tax as in CBO, business property tax as in Auten-Splinter).
earned     = earned + corporate + business_property

# People per household by quintile (CBO Table 1, both in millions)
cbo_t01 = pd.read_csv(find_file("households_ranked_by_market_inc_table_01_*_1979_*.csv"))
cbo_t01 = cbo_t01[cbo_t01["household_type"] == "all_households"]
CBO_GROUPS = {"lowest_quintile": "Bottom", "second_quintile": "Second", "middle_quintile": "Middle",
              "fourth_quintile": "Fourth", "highest_quintile": "Top"}
cbo_t01 = cbo_t01[cbo_t01["income_group"].isin(CBO_GROUPS)].copy()
cbo_t01["q"] = cbo_t01["income_group"].map(CBO_GROUPS)
people_count = cbo_t01.pivot(index="year", columns="q", values="num_people").reindex(index=list(YEARS), columns=QUINTILES) * 1e6
if people_count.isna().any().any():
    raise SystemExit("ERROR: CBO Table 1 is missing num_people for a year or quintile.")


# ----------------------------------------------------------------------------
# Step 2: Giving USA totals ($ billions)
# ----------------------------------------------------------------------------
# 1979-2013: Giving USA 2014 Data Tables.  2014-2022: annual report releases.

giving = pd.read_csv(find_file("giving_usa_recipients_*.csv")).set_index("year")
giving_to_poor = GIVING_SHARE_TO_POOR * (giving["total_giving_B"] - giving["gifts_to_foundations_B"]) * 1e9
if giving_to_poor.reindex(YEARS).isna().any():
    raise SystemExit("ERROR: Giving USA file is missing total giving or gifts to foundations for some year.")


# ----------------------------------------------------------------------------
# Step 3: Load the CPS extract
# ----------------------------------------------------------------------------

print("Loading CPS ASEC extract...")
cps = pd.read_csv(find_file("cps_00015.csv"), low_memory=False)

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
# Step 4: Build the panel year by year
# ----------------------------------------------------------------------------

def percent(numerator, denominator, digits):
    return round(numerator / denominator * 100, digits) if denominator > 0 else 0.0


rows = []

for year in YEARS:
    survey_year = year + 1                  # the ASEC asks about last year
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")

    # Private transfer variables by survey year (IPUMS):
    #   INCCHILD, INCASIST, INCOTHER  1988 on
    #   INCALIM                       1988-2014 (alimony is inside INCOTHER after)
    #   INCALOTH                      up to 1987
    if survey_year < 1988:
        transfer_cols = ["INCALOTH"]
        capital = people["INCDRT"] + people["INCINT"]
    else:
        transfer_cols = ["INCCHILD", "INCASIST", "INCOTHER"]
        if survey_year <= 2014:
            transfer_cols.append("INCALIM")
        capital = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]

    # Ranking income: same definition as build_earned_income_panel
    people["rank_income"] = (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
                             + people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
                             + people["INCRETIR"] + capital)
    people["private"] = people[transfer_cols].clip(lower=0).sum(axis=1)
    # A household is poor if its householder (RELATE 101) is below the
    # official poverty line (OFFPOV 1).
    people["poor"] = ((people["RELATE"] == 101) & (people["OFFPOV"] == 1)).astype(int)

    hh = people.groupby("SERIAL").agg(
        weight      = ("ASECWTH",     "first"),    # same for everyone in a household
        rank_income = ("rank_income", "sum"),
        private     = ("private",     "sum"),
        poor        = ("poor",        "max"),
        n_persons   = ("YEAR",        "size"),
    )
    hh = hh[hh["weight"] > 0].copy()

    # CBO-style quintiles: sort by size-adjusted income; a household goes in
    # the quintile that holds the middle of its people.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    hh["quintile"] = np.minimum((midpoint * 5).astype(int), 4)

    # Reported private transfers: weighted average per household
    by_q = hh.groupby("quintile")
    reported = ((hh["private"] * hh["weight"]).groupby(hh["quintile"]).sum()
                / by_q["weight"].sum()).reindex(range(5)).values

    # Each quintile's share of poor households
    poor_weight = (hh["poor"] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if poor_weight.sum() <= 0:
        raise SystemExit(f"ERROR: no poor households in ASEC {survey_year}. Check OFFPOV.")
    poor_share = poor_weight / poor_weight.sum()

    hh_count     = households.loc[year].values
    person_count = people_count.loc[year].values
    private  = np.round(reported + giving_to_poor[year] * poor_share / hh_count)

    # One row per quintile, then the household-weighted average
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

    for r in year_rows:
        r["ibt"] = r["earned"] + r["govt_transfers"] + r["priv_transfers"]
        r["iat"] = r["ibt"] - r["taxes"]
        r["iat_pct_earned"]     = percent(r["iat"], r["earned"], 1)
        r["net_tax_pct_earned"] = percent(r["taxes"] - r["govt_transfers"] - r["priv_transfers"],
                                          r["earned"], 2)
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
