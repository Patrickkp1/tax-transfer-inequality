"""
top_percentile_taxes_transfers_panel_v10.py
===========================================

Income, transfers and taxes for the top of the income distribution,
1979-2022 (current dollars, averages per household or per tax return).

Groups
------
    Bottom ... Top             the five quintiles, copied from the upstream
                               panels (1979-2022)
    81-90, 91-95, 96-99        CBO groups inside the top quintile, per
    pctile, Top 1 percent      household (1979-2022)
    Top 0.1 / 0.01 / 0.001     IRS groups, per tax return (2001-2022)
    percent
    Top 400 returns            the 400 tax returns with the largest adjusted
                               gross income, per return.  IRS published
                               these for 1992-2014; 2015-2022 are estimated.

Run after tax_distribution_panel and income_after_taxes_transfers_panel.

Rule for the four CBO groups inside the top quintile
----------------------------------------------------
Every item is built so that the household-weighted average of the four
groups equals the Top quintile row.  The script checks this at the end.

    earned income         CBO market income (which already includes the
                          federal corporate tax households bear) + the
                          group's state corporate tax + the group's
                          business property tax
    corporate tax         federal: CBO Table 7.  State: Top quintile value
                          x the group's CBO corporate tax relative to the
                          top quintile's
    business property tax Top quintile value x the group's CBO capital
                          income relative to the top quintile's (CBO
                          Table 5: business income, capital gains,
                          interest, rent and dividends), as in the tax
                          panel
    government transfers  Top quintile value x the group's CBO transfers
                          relative to the top quintile's (CBO Table 3)
    income, payroll and   CBO Table 7, as in the tax panel
      excise taxes
    customs               Top quintile value x the group's CBO excise tax
                          relative to the top quintile's
    state UI, railroad,   Top quintile value x the group's CBO payroll tax
      other retirement    relative to the top quintile's
    estate and gift       Top quintile dollars x Treasury's share for the
                          group / group households
    state and local       Top quintile value x ITEP rate(r) x r / average,
      taxes               where r = group income / top quintile income and
                          ITEP rate(r) is the tax as a share of income from
                          ITEP Who Pays? 7th ed. (national averages for the
                          next 15%, next 4% and top 1%), interpolated in
                          log r.  Above the top 1% the top-1% rate is held,
                          as in Piketty, Saez and Zucman.  The shape is
                          2024 tax law, used for every year.
    private transfers     Top quintile value for every group (a few hundred
                          dollars per household; no data inside the top
                          quintile)

Rule for the IRS groups (per tax return)
----------------------------------------
    earned income         adjusted gross income (IRS) + corporate tax
                          + business property tax
    income tax            total income tax (IRS)
    corporate tax         Top 1 percent value x non-wage AGI relative to
                          the top 1%'s (AGI x (1 - wage share)).  CBO puts
                          75% of the tax on capital income, which non-wage
                          AGI tracks at the top.
    business property tax Top 1 percent value x the same non-wage AGI
                          ratio (it falls on capital, not wages)
    payroll tax           computed from wages: Social Security up to the
                          wage base, Medicare on all wages (capped before
                          1994), plus 0.9% above $250,000 from 2013.
                          Wages = AGI x the group's wage share.  IRS
                          publishes that share by percentile from 2014 on;
                          2001-2013 use the 2014 share.
    excise, customs       Top 1 percent value x log2(1+r) ratio (ASSUMED:
                          spending grows much more slowly than income)
    state UI, railroad,   Top 1 percent value (these are tied to capped wages)
      other retirement
    estate and gift       2009 on: Treasury's top 0.1% share / IRS top 0.1%
                          returns; smaller groups scaled by non-wage AGI
                          (AGI minus wages), a stand-in for wealth.
                          Before 2009: Top 1 percent value scaled the same
                          way.  ASSUMED: estate tax follows wealth.
    state and local       same ITEP rates as above
      taxes
    private transfers,    Top 1 percent value
      government transfers
Returns are not households, and AGI is not the same as CBO market income.
The IRS rows are rougher than the CBO rows.

v6 changes (vs v5)
------------------
1. Wage shares for the 400 largest returns were wrong in every year but
   2014 (the old table had 9.74% for 1992; IRS says 26.22%).  All three
   columns of that table are now copied from the IRS publication.
2. Medicare tax on the 400 largest returns: wage cap added for 1992
   ($130,200) and 1993 ($135,000).  The cap ended in 1994.
3. State and local taxes and private transfers of the four CBO groups now
   average to the Top quintile.  The old CPS-based weights are gone.
4. Customs and the unemployment/railroad/retirement taxes are scaled by
   the matching CBO tax, not by total federal taxes (which included the
   corporate tax).
5. IRS groups are per tax return throughout.  v5 divided estate tax by
   households and everything else by returns.
6. IRS groups: excise and customs no longer grow one-for-one with income.
7. Columns: same tax names as the tax panel (fed_customs,
   fed_social_other, fed_estate, sl_mv_other; fed_other now includes
   excise).  tax_rate_pct -> net_tax_pct_earned.  Dropped fed_corp
   (always zero), n_households_M, irs_data_available, social_insurance and
   means_tested (CBO's mix applied to our total; the transfer panel has
   the real program detail).
8. The script stops on any missing input.  Removed unused code.

v7 changes (vs v6)
------------------
1. State and local taxes inside the top quintile follow ITEP's rates by
   income group instead of assumed curves (r, sqrt r, log2(1+r)).
2. Private transfers are the Top quintile value for every top group; the
   assumed 1/sqrt(r) curve is gone.
3. Estate tax inside the IRS groups scales with non-wage AGI, not AGI.
4. "Forbes 400" renamed "Top 400 returns".

v8 changes (vs v7)
------------------
1. Federal and state corporate income taxes added (fed_corporate,
   sl_corporate) and included in earned income, matching tax panel v8 and
   income panel v6.

v9 changes (vs v8)
------------------
1. The Treasury estate tax file is found under either of its names
   (treasury_estate_gift_shares.csv or
   Authors_Compilation-treasury_estate_gift_shares.csv).  No numbers change.

v10 changes (vs v9)
-------------------
1. State and local business property tax added (sl_business_property),
   matching tax panel v12.  It is counted in sl_total and, like the
   corporate tax, in earned income.

Output: output/top_percentile_taxes_transfers_panel.csv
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


YEARS     = range(1979, 2023)
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# CBO name -> label in the output
SUBGROUPS = {"percentiles_81_90": "81-90 pctile",
             "percentiles_91_95": "91-95 pctile",
             "percentiles_96_99": "96-99 pctile",
             "top_1_percent":     "Top 1 percent"}

# IRS name -> label in the output
IRS_GROUPS = {"top0.1":   "Top 0.1 percent",
              "top0.01":  "Top 0.01 percent",
              "top0.001": "Top 0.001 percent"}

TAX_COLUMNS = ["fed_pit", "fed_payroll", "fed_excise", "fed_customs", "fed_social_other",
               "fed_estate", "fed_corporate", "sl_sales", "sl_income", "sl_property", "sl_mv_other",
               "sl_corporate", "sl_business_property"]


# ----------------------------------------------------------------------------
# Upstream panels (quintile rows)
# ----------------------------------------------------------------------------

def read_upstream(name, columns):
    path = os.path.join(OUTPUT_DIR, name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found. Run the upstream script first.")
    df = pd.read_csv(path)
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SystemExit(f"ERROR: {name} is missing columns {missing}. Rerun the latest upstream script.")
    df = df[df["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])
    for year in YEARS:
        for q in QUINTILES:
            if (year, q) not in df.index:
                raise SystemExit(f"ERROR: {name} has no row for {year} {q}.")
    return df


tax_panel    = read_upstream("tax_distribution_panel.csv", TAX_COLUMNS)
income_panel = read_upstream("income_after_taxes_transfers_panel.csv",
                             ["earned", "govt_transfers", "priv_transfers", "taxes"])


# ----------------------------------------------------------------------------
# CBO Tables 1, 3 and 7
# ----------------------------------------------------------------------------
# Table 1: households (millions, rounded to 0.1 million).
# Table 3: average income and transfers per household, 2022 dollars.
# Table 5: average market income by type per household, 2022 dollars.
# Table 7: average federal taxes per household, 2022 dollars.

def read_cbo(table_number):
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    df = df[df["household_type"] == "all_households"]
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)
cbo_t03 = read_cbo(3)
cbo_t05 = read_cbo(5)      # Table 5: parts of market income, 2022 dollars
cbo_t07 = read_cbo(7)

# 2022 dollars -> current dollars:  value x PCE[year] / PCE[2022]
pce = pd.read_csv(find_file("PCEPI_annual*.csv"))
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))


# ----------------------------------------------------------------------------
# Treasury: who pays the estate and gift tax (percent by income group)
# ----------------------------------------------------------------------------
# 1979-2008 use Office of Tax Analysis Paper 85 (2000), 2009-2015 the 2016
# table, 2016-2022 the table for that year.

estate_table = pd.read_csv(find_file("*treasury_estate_gift_shares.csv"))


def estate_shares_within_top(year):
    """Each group's share of the top quintile's estate tax.  "top0.1" is
    None when Treasury did not publish it (before the 2016 table)."""
    source = "paper85_2000" if year <= 2008 else ("ota_2016" if year <= 2015 else f"ota_{year}")
    t = estate_table[estate_table["source_id"] == source]
    if t.empty:
        raise SystemExit(f"ERROR: no Treasury estate tax shares for {year}.")
    pct = dict(zip(t["group"], t["share_pct"]))
    top1  = pct["p99_100"] if "p99_100" in pct else pct["p99_99.9"] + pct["p99.9_100"]
    top20 = pct["p80_90"] + pct["p90_95"] + pct["p95_99"] + top1
    return {"percentiles_81_90": pct["p80_90"] / top20,
            "percentiles_91_95": pct["p90_95"] / top20,
            "percentiles_96_99": pct["p95_99"] / top20,
            "top_1_percent":     top1 / top20,
            "top0.1":            pct["p99.9_100"] / top20 if "p99.9_100" in pct else None}


# ----------------------------------------------------------------------------
# IRS Table 4.1 time series: returns, AGI and income tax by percentile
# ----------------------------------------------------------------------------
# One sheet, tax years 2001-2022.  Each block starts with a header row and
# has one row per year.  Column 1 = all returns, 2 = top 0.001%,
# 3 = top 0.01%, 4 = top 0.1%.  Money is in $ millions.

irs41 = pd.read_excel(find_file("*in41ts*.xls*"), header=None)

IRS41_BLOCKS  = {"returns": (6,  "number of returns"),
                 "agi_m":   (75, "adjusted gross income (millions"),
                 "tax_m":   (98, "total income tax (millions")}
IRS41_COLUMNS = {"all": 1, "top0.001": 2, "top0.01": 3, "top0.1": 4}
IRS41_YEARS   = range(2001, 2023)

irs = {}          # irs[year][group] = {"returns", "agi_m", "tax_m"}
for item, (header_row, label) in IRS41_BLOCKS.items():
    if label not in str(irs41.iloc[header_row, 0]).lower():
        raise SystemExit(f"ERROR: IRS Table 4.1 row {header_row} is not '{label}'. Check the file layout.")
    for i, year in enumerate(IRS41_YEARS):
        row = header_row + 1 + i
        if int(float(irs41.iloc[row, 0])) != year:
            raise SystemExit(f"ERROR: IRS Table 4.1 row {row} is not {year}. Check the file layout.")
        for group, col in IRS41_COLUMNS.items():
            irs.setdefault(year, {}).setdefault(group, {})[item] = float(irs41.iloc[row, col])


# ----------------------------------------------------------------------------
# IRS Table 3 / Table 4.3: wages as a share of AGI by percentile, 2014-2022
# ----------------------------------------------------------------------------
# One file per tax year (NNin03etr.xls for 2014-2018, NNin43ts.xls from
# 2019).  Rows 9-12 = top 0.001%, 0.01%, 0.1%, 1%.  Column 3 = AGI,
# column 5 = salaries and wages.

IRS_WAGE_ROWS = {"top0.001": (9, ".001 percent"), "top0.01": (10, ".01 percent"), "top0.1": (11, ".1 percent"),
                 "top1": (12, "1 percent")}

wage_share = {}   # wage_share[year][group]
for path in (glob.glob(os.path.join(DATA_ROOT, "**", "*in03etr*.xls"), recursive=True)
             + glob.glob(os.path.join(DATA_ROOT, "**", "*in43ts*.xls"), recursive=True)):
    year  = 2000 + int(os.path.basename(path)[:2])
    sheet = pd.read_excel(path, header=None)
    for group, (row, label) in IRS_WAGE_ROWS.items():
        if label not in str(sheet.iloc[row, 0]):
            raise SystemExit(f"ERROR: {os.path.basename(path)} row {row} is not '{label}'.")
        wage_share.setdefault(year, {})[group] = float(sheet.iloc[row, 5]) / float(sheet.iloc[row, 3])

missing = [y for y in range(2014, 2023) if y not in wage_share]
if missing:
    raise SystemExit(f"ERROR: IRS percentile income tables missing for {missing} (data/raw/irs_soi/).")


# ----------------------------------------------------------------------------
# The 400 returns with the largest AGI, 1992-2014
# ----------------------------------------------------------------------------
# IRS Statistics of Income, "The 400 Individual Income Tax Returns Reporting
# the Largest Adjusted Gross Incomes Each Year, 1992-2014", Table 1
# (data/raw/forbes-400-irs/14intop400.pdf), columns 4, 140 and 9.
# Totals for all 400 returns, $ thousands:
#          (adjusted gross income, total income tax, salaries and wages)
top400_irs = {
    1992: ( 18_716_032,  4_936_897,  4_907_119),
    1993: ( 18_527_854,  5_437_295,  3_073_467),
    1994: ( 18_466_682,  5_275_239,  1_873_910),
    1995: ( 20_345_145,  6_088_571,  2_870_395),
    1996: ( 29_883_593,  8_309_376,  3_329_743),
    1997: ( 37_216_831,  8_991_855,  4_374_872),
    1998: ( 44_195_098,  9_731_299,  5_542_892),
    1999: ( 53_543_167, 11_900_254,  7_851_599),
    2000: ( 69_566_247, 15_507_223, 11_619_416),
    2001: ( 52_439_444, 11_981_382,  8_010_118),
    2002: ( 41_623_784,  9_522_648,  4_902_371),
    2003: ( 52_496_648, 10_250_277,  5_986_367),
    2004: ( 69_110_866, 12_550_332,  8_653_750),
    2005: ( 85_565_478, 15_599_966,  7_380_281),
    2006: (105_322_274, 18_086_563,  7_806_073),
    2007: (137_903_411, 22_924_540,  9_000_235),
    2008: (108_204_064, 19_593_085,  8_852_430),
    2009: ( 80_966_919, 16_116_865,  6_942_218),
    2010: (106_054_960, 19_133_979,  5_186_067),
    2011: ( 87_938_355, 15_047_444,  4_940_546),
    2012: (134_277_630, 22_449_298, 10_095_362),
    2013: (105_973_516, 24_257_763,  8_951_007),
    2014: (127_127_267, 29_405_179,  5_682_344),
}

# 2015-2022: IRS stopped publishing.  Estimate = the top 0.001% total x the
# typical (median) ratio of the top 400 to the top 0.001% over 2001-2014.
# The wage share is held at 2014.
overlap = [y for y in top400_irs if y >= 2001]
TOP400_AGI_RATIO = float(np.median([top400_irs[y][0] / 1000 / irs[y]["top0.001"]["agi_m"] for y in overlap]))
TOP400_TAX_RATIO = float(np.median([top400_irs[y][1] / 1000 / irs[y]["top0.001"]["tax_m"] for y in overlap]))


def top400(year):
    """(AGI, income tax, wage share) per return for the 400 largest returns."""
    if year in top400_irs:
        agi_k, tax_k, wages_k = top400_irs[year]
        return agi_k * 1000 / 400, tax_k * 1000 / 400, wages_k / agi_k
    agi = irs[year]["top0.001"]["agi_m"] * TOP400_AGI_RATIO * 1e6 / 400
    tax = irs[year]["top0.001"]["tax_m"] * TOP400_TAX_RATIO * 1e6 / 400
    return agi, tax, top400_irs[2014][2] / top400_irs[2014][0]


# ----------------------------------------------------------------------------
# Payroll tax on a given amount of wages (employee + employer shares)
# ----------------------------------------------------------------------------
# Social Security: 12.4% up to the wage base (10.4% in 2011-2012, the payroll
# tax holiday).  Medicare: 2.9% on all wages; before 1994 it had its own cap.
# Additional Medicare tax from 2013: 0.9% above $250,000 (the joint-return
# threshold; most of these returns are joint).  Source: SSA, Contribution
# and Benefit Base.

SS_WAGE_BASE = {
    1992: 55500,  1993: 57600,  1994: 60600,  1995: 61200,  1996: 62700,  1997: 65400,
    1998: 68400,  1999: 72600,  2000: 76200,  2001: 80400,  2002: 84900,  2003: 87000,
    2004: 87900,  2005: 90000,  2006: 94200,  2007: 97500,  2008: 102000, 2009: 106800,
    2010: 106800, 2011: 106800, 2012: 110100, 2013: 113700, 2014: 117000, 2015: 118500,
    2016: 118500, 2017: 127200, 2018: 128400, 2019: 132900, 2020: 137700, 2021: 142800,
    2022: 147000,
}
MEDICARE_WAGE_CAP = {1992: 130200, 1993: 135000}      # no cap from 1994


def payroll_tax(wages, year):
    ss_rate  = 0.104 if year in (2011, 2012) else 0.124
    medicare = min(wages, MEDICARE_WAGE_CAP.get(year, wages)) * 0.029
    if year >= 2013:
        medicare += max(0.0, wages - 250_000) * 0.009
    return min(wages, SS_WAGE_BASE[year]) * ss_rate + medicare


# ----------------------------------------------------------------------------
# ITEP: state and local taxes as a share of income inside the top 20%
# ----------------------------------------------------------------------------
# ITEP, Who Pays? 7th edition (January 2024), data file, row "Average Across
# All States".  Columns: next 15% (80-95th pctile), next 4% (95-99th), top 1%.
# Average family income in those groups (report, U.S. profile): $186,800,
# $428,800 and $1,889,900, so each group's income relative to the top 20%
# average is:

ITEP_SHEETS = {"sl_sales":    "SE_TOTAL",     # all sales and excise taxes
               "sl_income":   "INC_PIT",      # personal income tax
               "sl_property": "PROP_IND",     # home, rent and car (individuals)
               "sl_mv_other": "OTH_TOTAL"}    # other taxes
ITEP_INCOME = np.array([186_800, 428_800, 1_889_900])
ITEP_R      = ITEP_INCOME / ((15 * ITEP_INCOME[0] + 4 * ITEP_INCOME[1] + 1 * ITEP_INCOME[2]) / 20)

itep_file  = find_file("ITEP_WhoPays7_Data*.xlsx")
itep_rates = {}
for item, sheet in ITEP_SHEETS.items():
    t = pd.read_excel(itep_file, sheet_name=sheet, header=None)
    if list(t.iloc[4, 5:8]) != ["Next 15%", "Next 4%", "Top 1%"]:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} columns are not next 15% / next 4% / top 1%.")
    row = t[t[0] == "Average Across All States"]
    if len(row) != 1:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} has no 'Average Across All States' row.")
    itep_rates[item] = row.iloc[0, 5:8].astype(float).to_numpy()


def itep_curve(item, r):
    """Tax relative to income (ITEP rate, interpolated in log r) x r.
    np.interp holds the end rates beyond the first and last ITEP group."""
    return np.interp(np.log(r), np.log(ITEP_R), itep_rates[item]) * r


def finish_row(row):
    """Round the parts, then add up totals from the rounded parts."""
    for col in TAX_COLUMNS + ["earned_income", "govt_transfers", "priv_transfers"]:
        row[col] = int(round(row[col]))
    row["fed_other"]   = row["fed_excise"] + row["fed_customs"] + row["fed_social_other"] + row["fed_estate"]
    row["fed_total"]   = row["fed_pit"] + row["fed_payroll"] + row["fed_corporate"] + row["fed_other"]
    row["sl_total"]    = (row["sl_sales"] + row["sl_income"] + row["sl_property"] + row["sl_mv_other"]
                          + row["sl_corporate"] + row["sl_business_property"])
    row["total_taxes"] = row["fed_total"] + row["sl_total"]
    transfers = row["govt_transfers"] + row["priv_transfers"]
    row["income_after_transfers_taxes"] = row["earned_income"] + transfers - row["total_taxes"]
    # income after taxes and transfers as a percent of earned income
    row["iat_pct_earned"]     = round(row["income_after_transfers_taxes"] / row["earned_income"] * 100, 1)
    # taxes minus transfers as a percent of earned income (negative = net recipient)
    row["net_tax_pct_earned"] = round((row["total_taxes"] - transfers) / row["earned_income"] * 100, 1)
    return row


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

rows = []

for year in YEARS:
    nominal = to_current_dollars[year]

    def households(group):
        return float(cbo_t01.loc[(year, group), "num_households"]) * 1e6

    def cbo_income(group, column):      # Table 3, current dollars
        return float(cbo_t03.loc[(year, group), column]) * nominal

    def cbo_tax(group, column):         # Table 7, current dollars
        return float(cbo_t07.loc[(year, group), column]) * nominal

    def cbo_capital(group):             # Table 5: capital income per household (the tax panel's list)
        return sum(float(cbo_t05.loc[(year, group), col]) for col in
                   ["business_inc", "capital_gains", "tax_exempt_interest", "taxable_interest",
                    "positive_rental_inc", "dividends"])

    # ---- quintile rows: copied from the upstream panels ----
    for cbo_name, q in zip(["lowest_quintile", "second_quintile", "middle_quintile",
                            "fourth_quintile", "highest_quintile"], QUINTILES):
        row = {"income_year": year, "group": q, "n_households": int(households(cbo_name)),
               "earned_income":  income_panel.loc[(year, q), "earned"],
               "govt_transfers": income_panel.loc[(year, q), "govt_transfers"],
               "priv_transfers": income_panel.loc[(year, q), "priv_transfers"],
               "source": "CBO households"}
        for col in TAX_COLUMNS:
            row[col] = tax_panel.loc[(year, q), col]
        rows.append(finish_row(row))

    top      = rows[-1]                                  # the Top quintile row
    top_cbo  = "highest_quintile"
    top_income = cbo_income(top_cbo, "market_inc")       # yardstick for r
    top_cbo_transfers = (cbo_income(top_cbo, "social_insurance_benefits")
                         + cbo_income(top_cbo, "means_tested_transfers"))
    estate_share = estate_shares_within_top(year)

    # Average of each curve over the four groups, weighted by households.
    # Dividing by it makes the four groups average to the Top quintile.
    sub_households = np.array([households(g) for g in SUBGROUPS])
    sub_r          = np.array([cbo_income(g, "market_inc") / top_income for g in SUBGROUPS])
    curve_average  = {item: float((itep_curve(item, sub_r) * sub_households).sum() / sub_households.sum())
                      for item in ITEP_SHEETS}

    def curve_value(item, income):
        return top[item] * itep_curve(item, income / top_income) / curve_average[item]

    # ---- the four CBO groups inside the top quintile ----
    for g, label in SUBGROUPS.items():
        income = cbo_income(g, "market_inc")
        cbo_transfers = cbo_income(g, "social_insurance_benefits") + cbo_income(g, "means_tested_transfers")
        sl_corporate = top["sl_corporate"] * cbo_tax(g, "corporate_inc_tax") / cbo_tax(top_cbo, "corporate_inc_tax")
        # Business property tax follows capital income.  Example (made-up numbers): if the
        # top 1% has 6 times the top quintile's capital income per household, it pays 6 times
        # the Top quintile's business property tax per household.
        sl_business_property = top["sl_business_property"] * cbo_capital(g) / cbo_capital(top_cbo)
        row = {"income_year": year, "group": label, "n_households": int(households(g)),
               "earned_income":    income + sl_corporate + sl_business_property,
               "fed_corporate":    cbo_tax(g, "corporate_inc_tax"),
               "sl_corporate":     sl_corporate,
               "sl_business_property": sl_business_property,
               "govt_transfers":   top["govt_transfers"] * cbo_transfers / top_cbo_transfers,
               "priv_transfers":   top["priv_transfers"],
               "fed_pit":          cbo_tax(g, "individual_inc_tax"),
               "fed_payroll":      cbo_tax(g, "payroll_taxes"),
               "fed_excise":       cbo_tax(g, "excise_taxes"),
               "fed_customs":      top["fed_customs"] * cbo_tax(g, "excise_taxes") / cbo_tax(top_cbo, "excise_taxes"),
               "fed_social_other": top["fed_social_other"] * cbo_tax(g, "payroll_taxes") / cbo_tax(top_cbo, "payroll_taxes"),
               "fed_estate":       top["fed_estate"] * households(top_cbo) * estate_share[g] / households(g),
               "source": "CBO households"}
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = curve_value(col, income)
        rows.append(finish_row(row))

    top1        = rows[-1]                               # the Top 1 percent row
    top1_income = cbo_income("top_1_percent", "market_inc")

    # ---- IRS groups and the 400 largest returns (per tax return) ----
    irs_rows = []                                        # (label, returns, AGI, income tax, wage share, source)
    if year in irs:
        for g, label in IRS_GROUPS.items():
            n = irs[year][g]["returns"]
            irs_rows.append((label, n, irs[year][g]["agi_m"] * 1e6 / n, irs[year][g]["tax_m"] * 1e6 / n,
                             wage_share[max(year, 2014)][g], "IRS returns"))
    if year >= 1992:
        agi, tax, share = top400(year)
        irs_rows.append(("Top 400 returns", 400, agi, tax, share,
                         "IRS returns" if year in top400_irs else "IRS returns, estimated"))

    # Estate tax anchor: Treasury's top 0.1% share where published, else the
    # Top 1 percent row.  Other groups scale the anchor by non-wage AGI
    # (AGI minus wages), a stand-in for wealth.
    if year in irs and estate_share["top0.1"] is not None:
        n01 = irs[year]["top0.1"]["returns"]
        anchor_estate  = top["fed_estate"] * households(top_cbo) * estate_share["top0.1"] / n01
        anchor_nonwage = irs[year]["top0.1"]["agi_m"] * 1e6 / n01 * (1 - wage_share[max(year, 2014)]["top0.1"])
    else:
        anchor_estate  = top1["fed_estate"]
        anchor_nonwage = top1_income * (1 - wage_share[max(year, 2014)]["top1"])

    # Corporate tax: Top 1 percent value scaled by non-wage AGI.
    top1_nonwage = top1_income * (1 - wage_share[max(year, 2014)]["top1"])

    for label, n, agi, tax, share, source in irs_rows:
        spending_ratio = np.log2(1 + agi / top_income) / np.log2(1 + top1_income / top_income)
        corporate_ratio = agi * (1 - share) / top1_nonwage
        fed_corporate = top1["fed_corporate"] * corporate_ratio
        sl_corporate  = top1["sl_corporate"] * corporate_ratio
        sl_business_property = top1["sl_business_property"] * corporate_ratio   # also on capital
        row = {"income_year": year, "group": label, "n_households": int(round(n)),
               "earned_income":    agi + fed_corporate + sl_corporate + sl_business_property,
               "fed_corporate":    fed_corporate,
               "sl_corporate":     sl_corporate,
               "sl_business_property": sl_business_property,
               "govt_transfers":   top1["govt_transfers"],
               "priv_transfers":   top1["priv_transfers"],
               "fed_pit":          tax,
               "fed_payroll":      payroll_tax(agi * share, year),
               "fed_excise":       top1["fed_excise"] * spending_ratio,
               "fed_customs":      top1["fed_customs"] * spending_ratio,
               "fed_social_other": top1["fed_social_other"],
               "fed_estate":       anchor_estate * agi * (1 - share) / anchor_nonwage,
               "source": source}
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = curve_value(col, agi)
        rows.append(finish_row(row))


COLUMNS = ["income_year", "group", "n_households", "earned_income", "govt_transfers", "priv_transfers",
           "income_after_transfers_taxes", "iat_pct_earned", "net_tax_pct_earned",
           "fed_pit", "fed_payroll", "fed_other", "fed_excise", "fed_customs", "fed_social_other",
           "fed_estate", "fed_corporate", "fed_total", "sl_sales", "sl_income", "sl_property", "sl_mv_other",
           "sl_corporate", "sl_business_property", "sl_total",
           "total_taxes", "source"]
panel = pd.DataFrame(rows)[COLUMNS]
output_csv = os.path.join(OUTPUT_DIR, "top_percentile_taxes_transfers_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Wrote {output_csv}: {len(panel)} rows")


# ----------------------------------------------------------------------------
# Checks (the script stops if one fails)
# ----------------------------------------------------------------------------

# 1. Quintile rows match the income panel.
for year in YEARS:
    for q in QUINTILES:
        row = panel[(panel["income_year"] == year) & (panel["group"] == q)].iloc[0]
        if abs(row["total_taxes"] - income_panel.loc[(year, q), "taxes"]) > 2:
            raise SystemExit(f"ERROR: {year} {q} taxes differ from income_after_taxes_transfers_panel.csv. "
                             "Rerun the upstream scripts in order.")

# 2. The four CBO groups average to the Top quintile.  CBO rounds its
#    dollar figures and household counts (the top 1% count is 0.8-1.2
#    million, rounded to 0.1 million), so allow 3%.
worst = 0.0
for year in YEARS:
    sub = panel[(panel["income_year"] == year) & (panel["group"].isin(SUBGROUPS.values()))]
    top = panel[(panel["income_year"] == year) & (panel["group"] == "Top")].iloc[0]
    for col in ["govt_transfers", "priv_transfers", "fed_total", "sl_total", "total_taxes"]:
        average = (sub[col] * sub["n_households"]).sum() / sub["n_households"].sum()
        gap = average / top[col] - 1
        worst = max(worst, abs(gap))
        if abs(gap) > 0.03:
            raise SystemExit(f"ERROR: {year} {col}: the four top groups average {average:,.0f}, Top is {top[col]:,.0f}.")
print(f"Four top groups average to the Top quintile (largest gap {worst:.1%}).")

# 3. Income rises going up the distribution.
ORDER = ["Top 1 percent", "Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent", "Top 400 returns"]
for year, grp in panel.groupby("income_year"):
    earned = grp.set_index("group")["earned_income"].reindex(ORDER).dropna()
    if not earned.is_monotonic_increasing:
        raise SystemExit(f"ERROR: {year}: income does not rise from the top 1% to the top 400 returns.")
print("Income rises from the top 1% to the top 400 returns in every year.")
