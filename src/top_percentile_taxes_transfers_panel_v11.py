"""
top_percentile_taxes_transfers_panel_v11.py
===========================================

Income, transfers and taxes for the top end of the income distribution,
1979-2022, in current dollars.  The quintile panels stop at the top 20%.
This script splits the top 20% into smaller groups, down to the 400
largest tax returns, so we can see who pays what at the very top.

Run after tax_distribution_panel.py and income_after_taxes_transfers_panel.py.

For what counts as a tax or a transfer, see those scripts' docstrings.


Income Groupings
---------------

    Bottom ... Top          the five quintiles, copied from the earlier
                            panels (1979-2022), per household

    81-90 pctile,           CBO's four groups inside the top quintile,
    91-95 pctile,           per household (1979-2022)
    96-99 pctile,

    Top 1 percent

    Top 0.1 percent,        IRS groups, per tax return (2001-2022)
    Top 0.01 percent,
    Top 0.001 percent

    Top 400 returns         the 400 tax returns with the largest adjusted
                            gross income, per return.  IRS published these
                            for 1992-2014; 2015-2022 are estimated.


Output columns (dollars per household or per return)
----------------------------------------------------

    n_households                  households (CBO groups) or tax returns
                                  (IRS groups) in the group

    earned_income                 earned income, including the corporate
                                  and business property taxes the group bears

    govt_transfers                government transfers

    priv_transfers                private transfers

    income_after_transfers_taxes  earned_income + govt_transfers
                                  + priv_transfers - total_taxes

    iat_pct_earned                income after taxes and transfers as a
                                  percent of earned income

    net_tax_pct_earned            (total_taxes - transfers) as a percent of
                                  earned income.  Negative when a group
                                  receives more than it pays.

    fed_ and sl_ columns          the same taxes, with the same names, as
                                  tax_distribution_panel.py

    source                        "CBO households", "IRS returns" or
                                  "IRS returns, estimated"


The four CBO groups inside the top quintile (Top 20% ---> Top 1%)
---------------------------------------------------------------
CBO publishes income, transfers and federal taxes for these groups, but
our Top quintile row has more in it than CBO's (state and local taxes,
customs, estate tax, private transfers and so on).  So we start from our
Top quintile value for each item and split it across the four groups by
the matching CBO number.

    As an example: our Top quintile gets $3,000 in government
    transfers per household.  CBO says the top 1% gets half as much in
    transfers as the top quintile overall.  The top 1% gets
    $3,000 x 0.5 = $1,500.

Every item is built so that the four groups, weighted by households,
average back to our Top quintile row.  The script checks this at the end.

    earned income          CBO market income (which already includes the
                           federal corporate tax households bear) + the
                           group's state corporate tax + the group's
                           business property tax

    federal income,        CBO Table 7, as in the tax panel
      payroll, excise and
      corporate taxes

    state corporate tax    Top quintile value x the group's CBO corporate
                           tax relative to the top quintile's

    business property tax  Top quintile value x the group's CBO capital
                           income relative to the top quintile's (CBO
                           Table 5: business income, capital gains,
                           interest, rent and dividends), as in the tax
                           panel

    government transfers   Top quintile value x the group's CBO transfers
                           relative to the top quintile's (CBO Table 3)

    customs                Top quintile value x the group's CBO excise tax
                           relative to the top quintile's (both are taxes
                           on things people buy)

    state UI, railroad,    Top quintile value x the group's CBO payroll tax
      other retirement     relative to the top quintile's (all are taxes
                           on pay)

    estate and gift        Top quintile dollars x Treasury's share for the
                           group / the group's households

    state and local        split by ITEP's tax rates by income group (see
      taxes                below)

    private transfers      Top quintile value for every group (a few
                           hundred dollars per household; there is no data
                           inside the top quintile)


The IRS groups per tax return (Top 1% ---> Top .001%)
-----------------------------------------------------
CBO stops at the top 1%.  For smaller groups we use IRS tax return data,
which gives the number of returns, adjusted gross income (AGI) and income
tax for each group.  Anything the IRS doesn't give us is the Top 1 percent
value, scaled up where it makes sense.

    earned income          AGI (IRS) + corporate tax + business property
                           tax

    income tax             total income tax (IRS)

    corporate tax          Top 1 percent value x the group's non-wage AGI
                           relative to the top 1%'s.  Non-wage AGI = AGI
                           x (1 - wage share).  CBO puts 75% of the tax on
                           capital income, which non-wage AGI tracks at
                           the top.

    business property tax  Top 1 percent value x the same non-wage AGI
                           ratio (it falls 100% on capital, not wages)

    payroll tax            computed from wages: Social Security up to the
                           wage base, Medicare on all wages (capped before
                           1994), plus 0.9% above $250,000 from 2013.
                           Wages = AGI x the group's wage share.  IRS
                           publishes that share by percentile from 2014
                           on; the 2001-2013 years use the 2014 share.

    excise, customs        Top 1 percent value x log2(1 + r) ratio
                           (ASSUMED: spending grows much more slowly than
                           income)

    state UI, railroad,    Top 1 percent value (these are tied to capped
      other retirement     wages)

    estate and gift        2009 on: Treasury's top 0.1% share / IRS top
                           0.1% returns; smaller groups scaled by non-wage
                           AGI, a stand-in for wealth.  Before 2009: Top 1
                           percent value scaled the same way.  ASSUMED:
                           estate tax follows wealth.

    state and local        same ITEP rates as the CBO groups
      taxes

    private and govt       Top 1 percent value
      transfers

Returns are not households, and AGI is not the same as CBO market
income, so the IRS rows are rougher than the CBO rows.


State and local taxes inside the top 20%
----------------------------------------
ITEP's Who Pays? (7th edition, January 2024) gives state and local taxes
as a share of income for three groups inside the top 20%: the next 15%,
the next 4% and the top 1% (national averages).  For each of our groups:

    r     = group income / top quintile income
    rate  = ITEP's tax rate at r, drawn as a smooth line between ITEP's
            three groups (on a log scale of r)
    value = Top quintile value x rate x r / (the same, averaged over the
            four CBO groups)

Dividing by the average makes the four CBO groups add back up to our Top
quintile row.  Above the top 1% we keep the top-1% rate, as Piketty, Saez
and Zucman do.  ITEP's rates are for 2024 tax law and are used for every
year.

    Example (made-up numbers): the top 1% has 6 times the top quintile's
    income (r = 6) and ITEP's rate there is 7%, so 6 x 7% = 0.42.  If the
    four groups average 0.30, the top 1% pays 0.42 / 0.30 = 1.4 times the
    Top quintile's state and local tax per household.


Top 400 returns, 2015-2022
--------------------------
The IRS stopped publishing the top 400 after 2014.  We estimate them as
the top 0.001% total x the typical (median) ratio of the top 400 to the
top 0.001% over 2001-2014.  The wage share stays at its 2014 level.


Checks
------
The script stops if:
  1. A quintile row's taxes don't match the income panel.
  2. The four CBO groups don't average to the Top quintile within 3%
     (CBO rounds its dollars and household counts).
  3. Income doesn't rise from the top 1% to the top 400 returns.

Missing data: if an input is missing a year, group or column, the script
stops with an error.  It never fills the gap with zero.


Sources
-------
CBO, The Distribution of Household Income, 2022, Tables 1, 3, 5 and 7:
    https://www.cbo.gov/publication/59757
IRS Statistics of Income, Table 4.1 (returns, AGI and income tax by
    percentile) and Tables 3 / 4.3 (wages by percentile):
    https://www.irs.gov/statistics/soi-tax-stats-individual-statistical-tables-by-tax-rate-and-income-percentile
IRS, The 400 Individual Income Tax Returns Reporting the Largest Adjusted
    Gross Incomes Each Year, 1992-2014, Table 1:
    https://www.irs.gov/pub/irs-soi/14intop400.pdf
Treasury Office of Tax Analysis: estate and gift tax by income group
    (Paper 85, 2000, and distribution tables 2016-2022)
ITEP, Who Pays? 7th edition (2024):
    https://itep.org/wp-content/uploads/ITEP-Who-Pays-7th-edition.pdf
SSA, Contribution and Benefit Base (Social Security wage base):
    https://www.ssa.gov/oact/cola/cbb.html


Output
------
output/top_percentile_taxes_transfers_panel.csv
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

HERE = os.path.dirname(os.path.abspath(__file__))   # the folder this script is saved in


def find_repo_root(start):
    # Walk up from the script's folder until we find one that has data/raw/ in it.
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


YEARS     = range(1979, 2023)   # income years 1979-2022 (range stops before 2023)
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# CBO's names for its four groups inside the top quintile -> our labels
SUBGROUPS = {"percentiles_81_90": "81-90 pctile",
             "percentiles_91_95": "91-95 pctile",
             "percentiles_96_99": "96-99 pctile",
             "top_1_percent":     "Top 1 percent"}

# Our short names for the IRS groups -> labels in the output
IRS_GROUPS = {"top0.1":   "Top 0.1 percent",
              "top0.01":  "Top 0.01 percent",
              "top0.001": "Top 0.001 percent"}

# Every tax column, named as in the tax panel.  The totals (fed_other,
# fed_total, sl_total, total_taxes) are added up from these in finish_row().
TAX_COLUMNS = ["fed_pit", "fed_payroll", "fed_excise", "fed_customs", "fed_social_other",
               "fed_estate", "fed_corporate", "sl_sales", "sl_income", "sl_property", "sl_mv_other",
               "sl_corporate", "sl_business_property"]


# ----------------------------------------------------------------------------
# Upstream panels (quintile rows)
# ----------------------------------------------------------------------------
# The five quintile rows come straight from the tax and income panels.  The
# Top quintile row is then the starting point for splitting the top 20%.

def read_upstream(name, columns):
    """Read an earlier panel's quintile rows.  Stops if a column, year or quintile is missing."""
    path = os.path.join(OUTPUT_DIR, name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} not found. Run the upstream script first.")
    df = pd.read_csv(path)
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SystemExit(f"ERROR: {name} is missing columns {missing}. Rerun the latest upstream script.")
    # Keep the five quintile rows (drop "Average") and look rows up by (year, quintile).
    # Example: df.loc[(2022, "Top"), "fed_pit"] = the top quintile's federal income tax in 2022.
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
# CBO ranks households by market income and publishes averages for the
# quintiles and for its four groups inside the top quintile.
# Table 1: households (millions, rounded to 0.1 million).
# Table 3: average income and transfers per household, 2022 dollars.
# Table 5: average market income by type per household, 2022 dollars.
# Table 7: average federal taxes per household, 2022 dollars.

def read_cbo(table_number):
    """Read one CBO table (all households only), looked up by (year, income group)."""
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    df = df[df["household_type"] == "all_households"]   # all households, not just e.g. elderly
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)
cbo_t03 = read_cbo(3)
cbo_t05 = read_cbo(5)      # Table 5: parts of market income, 2022 dollars
cbo_t07 = read_cbo(7)

# CBO is in 2022 dollars; everything else here is in current dollars.
# 2022 dollars -> current dollars:  value x PCE[year] / PCE[2022]
# As an example: if prices in 2000 were 60% of 2022 prices, $10,000 (2022 dollars)
# = $10,000 x 0.60 = $6,000 in 2000 dollars.
pce = pd.read_csv(find_file("PCEPI_annual*.csv"))
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year            # first column is the date; keep the year
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))   # year -> PCE[year] / PCE[2022]


# ----------------------------------------------------------------------------
# Treasury: who pays the estate and gift tax (percent by income group)
# ----------------------------------------------------------------------------
# Treasury's Office of Tax Analysis estimates what percent of the estate and
# gift tax each income group bears.
# 1979-2008 use Office of Tax Analysis Paper 85 (2000), 2009-2015 the 2016
# table, 2016-2022 the table for that year.

estate_table = pd.read_csv(find_file("*treasury_estate_gift_shares.csv"))


def estate_shares_within_top(year):
    """Each group's share of the top quintile's estate tax.  "top0.1" is
    None when Treasury did not publish it (before the 2016 table)."""
    # Pick the Treasury table that covers this year.
    source = "paper85_2000" if year <= 2008 else ("ota_2016" if year <= 2015 else f"ota_{year}")
    t = estate_table[estate_table["source_id"] == source]
    if t.empty:
        raise SystemExit(f"ERROR: no Treasury estate tax shares for {year}.")
    pct = dict(zip(t["group"], t["share_pct"]))   # group -> percent of the estate tax, e.g. "p99_100" -> 80
    # Some tables split the top 1% into 99-99.9 and 99.9-100; add them back together.
    top1  = pct["p99_100"] if "p99_100" in pct else pct["p99_99.9"] + pct["p99.9_100"]
    top20 = pct["p80_90"] + pct["p90_95"] + pct["p95_99"] + top1   # the whole top 20%
    # Each group's share of the top 20%'s estate tax.
    # As an example: top 1% = 76%, top 20% = 95%  ->  76 / 95 = 0.80 of the top quintile's estate tax.
    return {"percentiles_81_90": pct["p80_90"] / top20,
            "percentiles_91_95": pct["p90_95"] / top20,
            "percentiles_96_99": pct["p95_99"] / top20,
            "top_1_percent":     top1 / top20,
            "top0.1":            pct["p99.9_100"] / top20 if "p99.9_100" in pct else None}


# ----------------------------------------------------------------------------
# IRS Table 4.1 time series: returns, AGI and income tax by percentile
# ----------------------------------------------------------------------------
# For the groups CBO doesn't publish (top 0.1%, 0.01%, 0.001%).
# One sheet, tax years 2001-2022.  Each block starts with a header row and
# has one row per year.  Column 1 = all returns, 2 = top 0.001%,
# 3 = top 0.01%, 4 = top 0.1%.  Money is in $ millions.

irs41 = pd.read_excel(find_file("*in41ts*.xls*"), header=None)   # read as a plain grid of cells

# Which row each block's header is on, and the words that header should contain.
IRS41_BLOCKS  = {"returns": (6,  "number of returns"),
                 "agi_m":   (75, "adjusted gross income (millions"),
                 "tax_m":   (98, "total income tax (millions")}
IRS41_COLUMNS = {"all": 1, "top0.001": 2, "top0.01": 3, "top0.1": 4}
IRS41_YEARS   = range(2001, 2023)

irs = {}          # irs[year][group] = {"returns", "agi_m", "tax_m"}
# Read each block.  We check the header and each year so a change in the IRS
# layout stops the script instead of reading the wrong numbers.
# As an example: irs[2022]["top0.1"]["returns"] = number of returns in the top 0.1% in 2022.
for item, (header_row, label) in IRS41_BLOCKS.items():
    if label not in str(irs41.iloc[header_row, 0]).lower():
        raise SystemExit(f"ERROR: IRS Table 4.1 row {header_row} is not '{label}'. Check the file layout.")
    for i, year in enumerate(IRS41_YEARS):
        row = header_row + 1 + i        # years start on the row after the header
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
# We need the wage share to work out payroll tax (on wages) and non-wage
# income (a stand-in for capital income and wealth).

IRS_WAGE_ROWS = {"top0.001": (9, ".001 percent"), "top0.01": (10, ".01 percent"), "top0.1": (11, ".1 percent"),
                 "top1": (12, "1 percent")}

wage_share = {}   # wage_share[year][group]
# Loop over every one of those files we can find.
for path in (glob.glob(os.path.join(DATA_ROOT, "**", "*in03etr*.xls"), recursive=True)
             + glob.glob(os.path.join(DATA_ROOT, "**", "*in43ts*.xls"), recursive=True)):
    year  = 2000 + int(os.path.basename(path)[:2])   # "22in43ts.xls" -> 2022
    sheet = pd.read_excel(path, header=None)
    for group, (row, label) in IRS_WAGE_ROWS.items():
        if label not in str(sheet.iloc[row, 0]):
            raise SystemExit(f"ERROR: {os.path.basename(path)} row {row} is not '{label}'.")
        # Wage share = wages / AGI.  As an example: $40B wages / $200B AGI = 0.20.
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
# As an example: if the top 400 usually have 30% of the top 0.001%'s AGI, and
# the top 0.001% have $300B in 2020, the top 400 have $90B, or $225M per return.
overlap = [y for y in top400_irs if y >= 2001]     # years both tables cover (2001-2014)
TOP400_AGI_RATIO = float(np.median([top400_irs[y][0] / 1000 / irs[y]["top0.001"]["agi_m"] for y in overlap]))
TOP400_TAX_RATIO = float(np.median([top400_irs[y][1] / 1000 / irs[y]["top0.001"]["tax_m"] for y in overlap]))


def top400(year):
    """(AGI, income tax, wage share) per return for the 400 largest returns."""
    # 1992-2014: the IRS numbers.  They are totals in $ thousands, so x 1000 and / 400.
    if year in top400_irs:
        agi_k, tax_k, wages_k = top400_irs[year]
        return agi_k * 1000 / 400, tax_k * 1000 / 400, wages_k / agi_k
    # 2015-2022: estimated from the top 0.001% ($ millions, so x 1e6), wage share held at 2014.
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
    # As an example (2022): $1,000,000 in wages.
    #   Social Security: $147,000 wage base x 12.4%       = $18,228
    #   Medicare:        $1,000,000 x 2.9%                = $29,000
    #   Extra Medicare:  ($1,000,000 - $250,000) x 0.9%   =  $6,750
    #   Total                                             = $53,978
    ss_rate  = 0.104 if year in (2011, 2012) else 0.124
    medicare = min(wages, MEDICARE_WAGE_CAP.get(year, wages)) * 0.029   # no cap = all wages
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
# average is ITEP_R below:
#   top 20% average = (15 x $186,800 + 4 x $428,800 + 1 x $1,889,900) / 20 = $320,355
#   ITEP_R          = $186,800 / $320,355, ... = about 0.58, 1.34 and 5.90

# Our tax column -> the ITEP sheet that has its rates.
ITEP_SHEETS = {"sl_sales":    "SE_TOTAL",     # all sales and excise taxes
               "sl_income":   "INC_PIT",      # personal income tax
               "sl_property": "PROP_IND",     # home, rent and car (individuals)
               "sl_mv_other": "OTH_TOTAL"}    # other taxes
ITEP_INCOME = np.array([186_800, 428_800, 1_889_900])
ITEP_R      = ITEP_INCOME / ((15 * ITEP_INCOME[0] + 4 * ITEP_INCOME[1] + 1 * ITEP_INCOME[2]) / 20)

itep_file  = find_file("ITEP_WhoPays7_Data*.xlsx")
itep_rates = {}   # itep_rates[tax] = three rates: next 15%, next 4%, top 1%
for item, sheet in ITEP_SHEETS.items():
    t = pd.read_excel(itep_file, sheet_name=sheet, header=None)
    if list(t.iloc[4, 5:8]) != ["Next 15%", "Next 4%", "Top 1%"]:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} columns are not next 15% / next 4% / top 1%.")
    row = t[t[0] == "Average Across All States"]
    if len(row) != 1:
        raise SystemExit(f"ERROR: ITEP sheet {sheet} has no 'Average Across All States' row.")
    # As an example: sales tax = [2.9, 2.0, 1.0] percent of income.
    itep_rates[item] = row.iloc[0, 5:8].astype(float).to_numpy()


def itep_curve(item, r):
    """Tax relative to income (ITEP rate, interpolated in log r) x r.
    np.interp holds the end rates beyond the first and last ITEP group.

    As an example: r = 3 falls between ITEP's next 4% (r = 1.34) and top 1%
    (r = 5.90), so its rate is drawn on the line between those two rates.
    If that rate is 1.5, the value is 1.5 x 3 = 4.5.  Only the relative size
    matters, because curve_value() divides by the average later."""
    return np.interp(np.log(r), np.log(ITEP_R), itep_rates[item]) * r


def finish_row(row):
    """Round the parts, then add up totals from the rounded parts.
    That way the totals always equal the sum of the columns shown."""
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

rows = []          # one entry per group per year

for year in YEARS:
    nominal = to_current_dollars[year]   # multiply CBO's 2022 dollars by this to get this year's dollars

    # Small helpers to look up a CBO number for this year and group.

    def households(group):
        return float(cbo_t01.loc[(year, group), "num_households"]) * 1e6   # millions -> households

    def cbo_income(group, column):      # Table 3, current dollars
        return float(cbo_t03.loc[(year, group), column]) * nominal

    def cbo_tax(group, column):         # Table 7, current dollars
        return float(cbo_t07.loc[(year, group), column]) * nominal

    def cbo_capital(group):             # Table 5: capital income per household (the tax panel's list)
        # Left in 2022 dollars: it is only used as a ratio, so the price level cancels out.
        return sum(float(cbo_t05.loc[(year, group), col]) for col in
                   ["business_inc", "capital_gains", "tax_exempt_interest", "taxable_interest",
                    "positive_rental_inc", "dividends"])

    # ---- quintile rows: copied from the upstream panels ----
    # n_households is CBO's household count (Table 1).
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

    top      = rows[-1]                                  # the Top quintile row (the last one added)
    top_cbo  = "highest_quintile"
    # The top quintile's CBO market income.  Every group's income is compared
    # to it: r = group income / top quintile income.
    top_income = cbo_income(top_cbo, "market_inc")       # yardstick for r
    # CBO's transfers to the top quintile (social insurance + means-tested).
    top_cbo_transfers = (cbo_income(top_cbo, "social_insurance_benefits")
                         + cbo_income(top_cbo, "means_tested_transfers"))
    estate_share = estate_shares_within_top(year)       # each group's share of the top 20%'s estate tax

    # Average of each curve over the four groups, weighted by households.
    # Dividing by it makes the four groups average to the Top quintile.
    sub_households = np.array([households(g) for g in SUBGROUPS])
    sub_r          = np.array([cbo_income(g, "market_inc") / top_income for g in SUBGROUPS])
    curve_average  = {item: float((itep_curve(item, sub_r) * sub_households).sum() / sub_households.sum())
                      for item in ITEP_SHEETS}

    def curve_value(item, income):
        # State and local tax for a group with this income (see the docstring).
        # As an example: Top quintile pays $10,000 in sales tax, the group's curve value
        # is 0.42 and the four-group average is 0.30 -> $10,000 x 0.42 / 0.30 = $14,000.
        return top[item] * itep_curve(item, income / top_income) / curve_average[item]

    # ---- the four CBO groups inside the top quintile ----
    # Each item = our Top quintile value x the group's CBO number relative to
    # the top quintile's (see the docstring).
    for g, label in SUBGROUPS.items():
        income = cbo_income(g, "market_inc")             # CBO market income (includes the federal corporate tax)
        cbo_transfers = cbo_income(g, "social_insurance_benefits") + cbo_income(g, "means_tested_transfers")
        # State corporate tax follows CBO's federal corporate tax.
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
               # Estate tax: Top quintile's total dollars x the group's share / the group's households.
               # As an example: $2,000 x 26M households = $52B; x 80% = $41.6B; / 1.3M = $32,000.
               "fed_estate":       top["fed_estate"] * households(top_cbo) * estate_share[g] / households(g),
               "source": "CBO households"}
        # State and local sales, income, home property and other taxes follow ITEP's rates.
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = curve_value(col, income)
        rows.append(finish_row(row))

    top1        = rows[-1]                               # the Top 1 percent row
    top1_income = cbo_income("top_1_percent", "market_inc")   # top 1%'s CBO market income per household

    # ---- IRS groups and the 400 largest returns (per tax return) ----
    irs_rows = []                                        # (label, returns, AGI, income tax, wage share, source)
    # Per return = IRS total / number of returns.  IRS money is in $ millions, so x 1e6.
    # Wage shares exist from 2014 on, so earlier years use 2014 (max(year, 2014)).
    if year in irs:
        for g, label in IRS_GROUPS.items():
            n = irs[year][g]["returns"]
            irs_rows.append((label, n, irs[year][g]["agi_m"] * 1e6 / n, irs[year][g]["tax_m"] * 1e6 / n,
                             wage_share[max(year, 2014)][g], "IRS returns"))
    if year >= 1992:                                     # the top 400 start in 1992
        agi, tax, share = top400(year)
        irs_rows.append(("Top 400 returns", 400, agi, tax, share,
                         "IRS returns" if year in top400_irs else "IRS returns, estimated"))

    # Estate tax anchor: Treasury's top 0.1% share where published, else the
    # Top 1 percent row.  Other groups scale the anchor by non-wage AGI
    # (AGI minus wages), a stand-in for wealth.
    # anchor_estate = estate tax per return in the anchor group;
    # anchor_nonwage = non-wage AGI per return in the anchor group.
    if year in irs and estate_share["top0.1"] is not None:
        n01 = irs[year]["top0.1"]["returns"]
        anchor_estate  = top["fed_estate"] * households(top_cbo) * estate_share["top0.1"] / n01
        anchor_nonwage = irs[year]["top0.1"]["agi_m"] * 1e6 / n01 * (1 - wage_share[max(year, 2014)]["top0.1"])
    else:
        anchor_estate  = top1["fed_estate"]
        anchor_nonwage = top1_income * (1 - wage_share[max(year, 2014)]["top1"])

    # Corporate tax: Top 1 percent value scaled by non-wage AGI.
    # The top 1%'s non-wage income per household, used as the yardstick below.
    top1_nonwage = top1_income * (1 - wage_share[max(year, 2014)]["top1"])

    for label, n, agi, tax, share, source in irs_rows:
        # Spending (excise, customs) grows much more slowly than income.
        # As an example: AGI 20 times the top quintile's income, top 1% 6 times:
        # log2(21) / log2(7) = 4.39 / 2.81 = 1.56, so 1.56 times the top 1%'s excise tax
        # even though income is more than 3 times as high.
        spending_ratio = np.log2(1 + agi / top_income) / np.log2(1 + top1_income / top_income)
        # Non-wage AGI relative to the top 1%'s.  As an example: $10M AGI with a 20% wage
        # share = $8M non-wage; top 1% non-wage $1M -> ratio 8.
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
               "fed_payroll":      payroll_tax(agi * share, year),   # wages = AGI x wage share
               "fed_excise":       top1["fed_excise"] * spending_ratio,
               "fed_customs":      top1["fed_customs"] * spending_ratio,
               "fed_social_other": top1["fed_social_other"],
               # Anchor's estate tax x this group's non-wage AGI relative to the anchor's.
               "fed_estate":       anchor_estate * agi * (1 - share) / anchor_nonwage,
               "source": source}
        for col in ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]:
            row[col] = curve_value(col, agi)
        rows.append(finish_row(row))


# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------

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
        # Household-weighted average of the four groups vs. the Top quintile.
        average = (sub[col] * sub["n_households"]).sum() / sub["n_households"].sum()
        gap = average / top[col] - 1
        worst = max(worst, abs(gap))
        if abs(gap) > 0.03:
            raise SystemExit(f"ERROR: {year} {col}: the four top groups average {average:,.0f}, Top is {top[col]:,.0f}.")
print(f"Four top groups average to the Top quintile (largest gap {worst:.1%}).")

# 3. Income rises going up the distribution.
ORDER = ["Top 1 percent", "Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent", "Top 400 returns"]
for year, grp in panel.groupby("income_year"):
    # Line up the groups top 1% -> top 400 (dropna skips groups with no data that year).
    earned = grp.set_index("group")["earned_income"].reindex(ORDER).dropna()
    if not earned.is_monotonic_increasing:
        raise SystemExit(f"ERROR: {year}: income does not rise from the top 1% to the top 400 returns.")
print("Income rises from the top 1% to the top 400 returns in every year.")
