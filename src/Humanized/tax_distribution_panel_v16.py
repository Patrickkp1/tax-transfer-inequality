"""
tax_distribution_panel_v16.py
=============================

Average taxes per household by quintile, 1979-2022.

Output columns (dollars per household, current dollars):

  Federal

    fed_pit           individual income tax, net of refundable credits
                      (e.g. EITC, child tax credit)

    fed_payroll       Social Security, Medicare and federal unemployment
                      payroll taxes, worker and employer shares

    fed_corporate     corporate income tax

    fed_excise        excise taxes (gas, tobacco, alcohol and so on)

    fed_customs       customs duties (tariffs)

    fed_social_other  state unemployment insurance deposits, railroad
                      retirement taxes and federal employee retirement
                      contributions

    fed_estate        estate and gift taxes

    fed_other         fed_excise + fed_customs + fed_social_other + fed_estate

    fed_total         fed_pit + fed_payroll + fed_corporate + fed_other

  State and local

    sl_sales          general and selective sales taxes

    sl_income         individual income taxes

    sl_property       property taxes on owner-occupied homes

    sl_business_property  property taxes on everything else (businesses,
                      farms and rental housing)

    sl_mv_other       all other taxes (e.g. motor vehicle and other licenses,
                      severance, death and gift taxes)

    sl_corporate      corporate income tax

    sl_total          sum of the six

  total_taxes         fed_total + sl_total


What counts as a tax on households?
-----------------------------------
Every tax a household pays, directly or indirectly, to federal, state or
local government.  The corporate income tax is counted the way CBO counts it:
75% falls on owners of capital (by interest, dividends, rents and
capital gains) and 25% on workers (by pay).  The income script
(income_after_taxes_transfers_panel_v11.py, not the earned income
script) adds the same dollars to earned income, so income after taxes
and transfers doesn't change.  Only earned income and tax rates at the
top go up.

Property taxes on businesses, farms and rental housing (Census property
tax minus BEA's tax on owner-occupied homes) are split by each quintile's
share of capital income, with none on wages or renters, following the
Piketty-Saez-Zucman and Auten-Splinter methods.  Capital income here is
CBO Table 5's business income, capital gains, interest, rent and dividends.
The income script adds these dollars to earned income too, the same way
it adds the corporate tax.

Refundable tax credits are subtracted inside CBO's income tax, so they
are counted once here, as lower taxes, and not again as transfers.


Where do the national totals come from?
---------------------------------------
Federal income, payroll, corporate and excise taxes: CBO already gives
the average tax per household in each quintile (Table 7), in 2022
dollars, so no national total is needed.  We convert them to current
dollars with the PCE price index.

https://www.cbo.gov/publication/61911

Every other tax starts from a national dollar total:

    Tax                     Where its national total comes from
    ---------------------   ---------------------------------------
    customs                 OMB Historical Table 2.5

    fed_social_other        OMB Historical Table 2.4, minus the federal
                            unemployment tax, which CBO's payroll tax
                            already counts

    estate and gift         OMB Historical Table 2.5

    S&L sales, income,      Census State & Local Government Finances
    corporate and other


    S&L property (homes)    BEA, property taxes on owner-occupied homes
                            (FRED series A2016C1A027NBEA,
                            https://fred.stlouisfed.org/series/A2016C1A027NBEA)

    S&L business property   Census property tax minus BEA's tax on
                            owner-occupied homes.  Landlords pay the tax
                            on rented homes, so it's counted here.


How totals are split across quintiles
-------------------------------------
For each tax and year:

    dollars per household = national total x quintile share
                            / households in quintile

Households per quintile come from CBO Table 1.  CBO quintiles hold equal
numbers of people, so the bottom quintile has more households than the
top.  Each tax's quintile shares come from:

    Tax                     Where its quintile shares come from
    ---------------------   ---------------------------------------
    customs                 CBO excise tax shares (Table 12)

    fed_social_other        CBO payroll tax shares (Table 12)

    estate and gift         Treasury Office of Tax Analysis

    S&L sales and other     BLS Consumer Expenditure Survey (share of
                            spending.  The input file's 1979-1983
                            rows repeat 1984, the first survey year.)

    S&L income              CPS STATETAX (income years 1991-2003),
                            STATAXAC (2004 on, after state credits)

    S&L property (homes)    CPS PROPTAX

    S&L corporate           CBO corporate tax shares (Table 12)

    S&L business property   CBO capital income (Table 5)

Example: if state income taxes are $400 billion and the CPS says the top
quintile pays 60%, the top quintile pays $240 billion.  With 25 million
households in it, that's $240B / 25 million = $9,600 per household.

For the CPS shares, households are ranked the way CBO ranks them (market
income divided by the square root of household size, 20% of people in
each quintile).  STATETAX, STATAXAC and PROPTAX come from the Census
Bureau's tax model.

STATETAX is state income tax before state credits such as state EITCs,
and STATAXAC is the same tax after them.  After credits, the tax can be
negative when a refundable credit is bigger than the tax.  IPUMS has
STATAXAC from income year 2004 (the 2005 survey), so we use it from then
on and STATETAX before.

    https://cps.ipums.org/cps-action/variables/STATETAX
    https://cps.ipums.org/cps-action/variables/STATAXAC

Two differences from CBO's ranking:
- CBO's ranking income includes realized capital gains, but the CPS
  doesn't ask about them, so they aren't in our ranking.
- CBO leaves households with negative income out of the quintiles.  We
  keep them in the bottom quintile, the same as the earned income
  script.  They're about 0.2% of households.

    https://www.cbo.gov/publication/62300

Filling in years the CPS doesn't cover
--------------------------------------
State income tax and property tax on homes are split using what CPS
households report paying.  But the CPS has them only in some years:

    STATETAX / STATAXAC (state income tax)  income years 1991-2022
    PROPTAX  (property tax, homes)  income years 1991-2017

For the missing years we start from the CPS shares in the closest year
the CPS covers, then move them up or down by however much a second
source says they changed since that year.

    Example: the CPS shows the top quintile paying 60% of state income
    tax in 1991.  TAXSIM, the second source for state income tax, says
    the top quintile paid 55% in 1991 and 52% in 1985, a drop of 3
    percentage points.  So 1985 gets 60% - 3 = 57%.

The CPS sets the level, and the second source only sets the change.

    State income tax, 1979-1990:  second source is NBER TAXSIM, a tax
        calculator (state_income_tax_taxsim_v6.py, run first).  If
        that output is missing, the script warns you and uses the 1991
        shares for every earlier year.

    Property tax on homes, 2018-2022:  second source is the BLS
        Consumer Expenditure Survey, Table 1101
        (data/raw/bls_ce/cex_property_tax_by_quintile_2017_2022.csv).

    Property tax on homes, 1979-1990:  no second source, so these
        years use the 1991 shares.


Data rules
----------
- Fiscal years: OMB and Census numbers are for fiscal years.  Each
  fiscal year is treated as the calendar year it ends in.

- Missing data: if a source is missing a number the script needs, the
  script stops with an error.  It never fills the gap with zero.  The
  only years that borrow another year's shares are the ones noted above.

- The CPS extract must include STATETAX, STATAXAC and PROPTAX, plus
  INCPEN1, INCPEN2, INCRANN, INCRET1 and INCRET2 for ranking 2018-2022.


Output
------
output/tax_distribution_panel.csv
"""

import os
import glob
import warnings
import numpy as np
import pandas as pd

# OMB's Excel files trigger a harmless formatting warning, so it's hidden.
warnings.filterwarnings("ignore", message="Workbook contains no default style")


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs can be anywhere under
# <repo>/data/raw/, and the output goes to <repo>/output/.  Set DATA_ROOT or
# OUTPUT_DIR to override either one.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in


# Walk up from the script's folder until we reach the project folder,
# the one that contains data/raw.

def find_repo_root(start):
    cur = os.path.abspath(start)  # The folder we're checking now
    for _ in range(8):  # Check at most 8 folders, starting with this one
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur  # Found data/raw, so this is the project folder
        parent = os.path.dirname(cur)  # One folder up
        if parent == cur:
            break  # Already at the top, so there's nowhere higher to look
        cur = parent  # Move up one folder and check again
    return os.path.abspath(start)  # No data/raw found, so fall back to the starting folder


# Project folder: the nearest folder at or above HERE that contains data/raw.
REPO_ROOT  = find_repo_root(HERE)

# Inputs are read from data/raw, unless DATA_ROOT is set when the script
# is run (e.g. DATA_ROOT=/some/folder python3 this_script.py).
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")

# CSV outputs go to output/ (OUTPUT_DIR overrides it the same way).
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't exist yet.


def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    # Search DATA_ROOT and every subfolder for files matching the pattern.
    # Sorting keeps the order the same on every run.
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    # No match: stop and say what we looked for and where.
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    # If more than one file matches, use the last one in A-to-Z order.
    # With years in the names, that's the newest (2023 comes after 2022).
    return matches[-1]


def need(table, year, what):
    """table[year], or stop with a clear message.  No silent zeros."""
    # Look up a year in a {year: value} table.  If the year is missing or
    # blank, stop and name the source that's missing it rather than use 0.
    # "what" is the source's name for the error message.
    if year not in table or pd.isna(table[year]):
        raise SystemExit(f"ERROR: {what} has no value for {year}.")
    return float(table[year])


YEARS     = range(1979, 2023)  # Income years 1979-2022 (range stops before 2023)
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# CBO's names for the five quintiles, in the same order as QUINTILES above.
CBO_GROUPS = ["lowest_quintile", "second_quintile", "middle_quintile",
              "fourth_quintile", "highest_quintile"]


# ----------------------------------------------------------------------------
# CBO Tables 1, 7 and 12
# ----------------------------------------------------------------------------

def read_cbo(table_number):
    # CBO's files are named by table number, e.g. "..._table_07_..." for Table 7.
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    # All households (not just the elderly or families with children), five quintiles only.
    df = df[(df["household_type"] == "all_households") & (df["income_group"].isin(CBO_GROUPS))]
    # Look up rows by (year, quintile), e.g. cbo_t07.loc[(2022, "lowest_quintile"), "payroll_taxes"].
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)    # num_households, in millions
cbo_t07 = read_cbo(7)    # average federal taxes per household, 2022 dollars
cbo_t12 = read_cbo(12)   # each group's share of each federal tax, percent
cbo_t05 = read_cbo(5)    # average income per household by source, 2022 dollars

# CBO's dollars are in 2022 prices.  The PCE price index converts them to
# each year's own prices:  value x PCE[year] / PCE[2022].
# Example: $1,000 in 2022 dollars, PCE 2000 = 70, PCE 2022 = 100,
# so $1,000 x 70 / 100 = $700 in 2000 dollars.
pce = pd.read_csv(find_file("PCEPI_annual*.csv"))
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year       # first column is a date, e.g. 2022-01-01
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])  # the 2022 index value
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))  # {year: PCE[year] / PCE[2022]}


def cbo_shares(year, column):
    """What fraction of a tax each quintile pays, from CBO Table 12.
    Returns five numbers that add up to 1."""
    # CBO doesn't distribute customs, other federal payroll taxes or the
    # state corporate tax.  We have only a national dollar total for each,
    # so each borrows CBO's split of the closest federal tax:
    #     customs                          -> CBO's excise taxes
    #     other payroll (fed_social_other) -> CBO's payroll taxes
    #     state corporate tax              -> CBO's corporate tax
    #
    # Table 12 gives each quintile's percent of the tax, e.g. the top
    # quintile pays 64% of excise taxes.  The five percents add to a bit
    # under 100%.  The missing sliver belongs to a few households with
    # negative income (business losses) that CBO counts in its total but
    # puts in no quintile.  Every dollar has to land in a quintile, so each
    # percent is divided by the sum of the five.
    #
    # Example: 1%, 4%, 10%, 20%, 64% adds to 99%.  Dividing each by 99 gives
    # 1.0%, 4.0%, 10.1%, 20.2%, 64.6%, which adds to 100%.
    pct = np.array([cbo_t12.loc[(year, g), column] for g in CBO_GROUPS], dtype=float)
    return pct / pct.sum()


# Capital income from CBO Table 5, used to split business property taxes
# across quintiles.  These are the items Auten-Splinter use: dividends,
# capital gains, interest and pass-through business income (business
# income and rent).
CAPITAL_INCOME = ["business_inc", "capital_gains", "tax_exempt_interest",
                  "taxable_interest", "positive_rental_inc", "dividends"]


def capital_shares(year):
    """Each quintile's share of capital income from CBO Table 5 (five
    numbers that add up to 1)."""
    # CBO gives the average per household, so average x households = the quintile's dollars.
    # Example: $20,000 capital income per household x 25 million
    # households = $500 billion for the top quintile.

    dollars = np.zeros(5)  # one slot per quintile, filled with its capital income in dollars

    for i, g in enumerate(CBO_GROUPS):
        per_household = sum(cbo_t05.loc[(year, g), col] for col in CAPITAL_INCOME)
        dollars[i] = per_household * cbo_t01.loc[(year, g), "num_households"]
    if dollars.sum() <= 0:
        raise SystemExit(f"ERROR: CBO capital income is unusable for {year}.")
    return dollars / dollars.sum()


# ----------------------------------------------------------------------------
# OMB Historical Tables 2.4 and 2.5 ($ millions, fiscal years)
# ----------------------------------------------------------------------------
# Table 2.4: years run across row 2, with one receipt category per row.
# Table 2.5: years run down column 0, with column 2 = estate and gift
# taxes and column 3 = customs duties.
# ".........." means zero.  Years labelled "estimate" are skipped.

def omb_number(cell):
    # Take out commas ("1,234" -> "1234").  A cell of only dots means zero.
    text = str(cell).replace(",", "").strip()
    return 0.0 if set(text) == {"."} else float(text)


# Table 2.4: a {year: column number} lookup from the years in row 2,
# e.g. omb24_col[2022] = the column holding 2022.
omb24 = pd.read_excel(find_file("BUDGET-*-TAB-3-4*.xls*"), header=None)
omb24_col = {int(y): c for c, y in omb24.iloc[2, :].items() if str(y).strip().isdigit()}

# The rows we read, by row number, with the label that must be in column 0.
# If OMB moves rows in a later budget, the label won't match and the script
# stops instead of reading the wrong row.
OMB24_ROWS = {12: "Trust funds",                                  # railroad retirement
              13: "Railroad social security equivalent account",
              18: "Total",                                        # unemployment insurance
              22: "Total"}                                        # other retirement

for row, label in OMB24_ROWS.items():
    if str(omb24.iloc[row, 0]).strip() != label:
        raise SystemExit(f"ERROR: OMB Table 2.4 row {row} is not '{label}'. Check the file layout.")

# "Total" could be any total, so the section headings above those two rows are checked too.
if "Unemployment insurance" not in str(omb24.iloc[15, 0]) or "Other retirement" not in str(omb24.iloc[19, 0]):
    raise SystemExit("ERROR: OMB Table 2.4 layout changed. Check the row numbers.")

# Table 2.5: check the column headings, then keep only rows whose first cell is a year.
omb25 = pd.read_excel(find_file("BUDGET-*-TAB-3-5*.xls*"), header=None)
if "Estate" not in str(omb25.iloc[2, 2]) or "Customs" not in str(omb25.iloc[2, 3]):
    raise SystemExit("ERROR: OMB Table 2.5 layout changed. Check the column numbers.")
omb25 = omb25[omb25.iloc[:, 0].astype(str).str.strip().str.isdigit()]
omb25_year  = omb25.iloc[:, 0].astype(str).str.strip().astype(int)
estate_gift = dict(zip(omb25_year, omb25.iloc[:, 2].map(omb_number)))  # {year: $ millions}
customs     = dict(zip(omb25_year, omb25.iloc[:, 3].map(omb_number)))  # {year: $ millions}

# Federal unemployment tax (FUTA).  CBO's payroll taxes already include it,
# so it's taken out of OMB's unemployment insurance total.
#   1984 on   OMB Public Budget Database receipts (BUDGET-*-DB-3.xlsx),
#             accounts 804201 and 012100, $ thousands
#   1979-83   the database lumps FUTA with state deposits, so BEA NIPA
#             Table 3.6 line 9 is used instead (series CON150, $ millions)
omb_receipts = pd.read_excel(find_file("BUDGET-*-DB-3.xlsx"))
omb_receipts = omb_receipts[omb_receipts["Account Code"].isin([804201, 12100])]
bea_futa = pd.read_csv(find_file("NipaDataA_CON150.csv"))
bea_futa = dict(zip(bea_futa["Period"].astype(int),
                    pd.to_numeric(bea_futa["Value"].astype(str).str.replace(",", ""))))

futa = {}   # {year: $ millions}
for year in YEARS:
    if year >= 1984:
        futa[year] = pd.to_numeric(omb_receipts[str(year)], errors="coerce").sum() / 1000.0  # $ thousands -> $ millions
    else:
        futa[year] = need(bea_futa, year, "BEA federal unemployment tax")


# ----------------------------------------------------------------------------
# Treasury: who pays estate and gift taxes (percent by income group)
# ----------------------------------------------------------------------------
#   1979-2008  Treasury OTA Paper 85, Table 12 (2000 income levels)
#   2009-2015  Treasury OTA 2016 current-law table (same pre-2018 law)
#   2016-2022  Treasury OTA current-law table for that year
# Shares are rescaled to sum to 1, because Treasury leaves out families
# with negative income.

estate_table = pd.read_csv(find_file("*treasury_estate_gift_shares.csv"))


def estate_shares(year):
    # Pick the Treasury table for this year (see the list above).
    source = "paper85_2000" if year <= 2008 else "ota_2016" if year <= 2015 else f"ota_{year}"
    rows = estate_table[estate_table["source_id"] == source]
    if rows.empty:
        raise SystemExit(f"ERROR: no Treasury estate tax shares for {year}.")
    pct = dict(zip(rows["group"], rows["share_pct"]))  # {group: percent}, e.g. pct["p0_20"]
    # Treasury splits the top 20% into smaller groups (top 10%, top 1% and
    # so on), so the bottom four quintiles are taken as given and the top
    # quintile gets everything else.
    lower = [pct["p0_20"], pct["p20_40"], pct["p40_60"], pct["p60_80"]]
    shares = np.array(lower + [sum(pct.values()) - sum(lower)], dtype=float)
    return shares / shares.sum()  # rescale so the five add to 1


# ----------------------------------------------------------------------------
# State and local tax totals
# ----------------------------------------------------------------------------
# Census State & Local Government Finance, United States totals, from the
# Tax Policy Center data query (results.csv).  $ thousands.

census = pd.read_csv(find_file("results.csv"), header=2, low_memory=False)  # column names are on row 3
census = census[census["State"] == "United States"].copy()  # Keep U.S. totals only, not each state
census["Year"] = census["Year"].astype(int)
census = census.set_index("Year")  # look up rows by year

# Our short name -> Census column name.  In each name, the first code
# (e.g. R05) is the column's number in the Census file, and the second
# (e.g. T01) is Census's item code.
CENSUS_COLS = {"total":      "(R05) Total Taxes",
               "property":   "(R06) Property Tax (T01)",
               "gen_sales":  "(R09) Total Gen Sales Tax (T09)",
               "sel_sales":  "(R10) Total Select Sales Tax",
               "income":     "(R27) Individual Income Tax (T40)",
               "corporate":  "(R28) Corp Net Income Tax (T41)"}
# One row per year, one column per tax, in dollars.  Take out "$" and
# commas, then $ thousands x 1,000 = dollars.
sl = pd.DataFrame({name: pd.to_numeric(census[col].astype(str).str.replace(r"[$,]", "", regex=True),
                                       errors="coerce") * 1000.0
                   for name, col in CENSUS_COLS.items()})
if sl.reindex(YEARS).isna().any().any():
    raise SystemExit("ERROR: results.csv is missing a state and local tax total for some year.")

# Property tax on owner-occupied homes, BEA ($ billions, calendar year).
# Census's property tax covers all property, so Census minus BEA = property
# tax on businesses, farms and rental housing.
bea_homes = pd.read_csv(find_file("A2016C1A027NBEA.csv"))
home_property_tax = dict(zip(pd.to_datetime(bea_homes.iloc[:, 0]).dt.year, bea_homes.iloc[:, 1] * 1e9))  # {year: dollars}

# BLS Consumer Expenditure Survey: each quintile's share of spending.
# 1984-2022 come from BLS tables.  The input file already has 1979-1983
# rows copied from 1984 (the first survey year), so this script doesn't
# fill them in.  Limitation: BLS ranks households by money income, not
# CBO's market income.
cex = pd.read_csv(find_file("cex_sales_tax_distribution_weights_detailed_COMPLETE.csv"))
cex["q"] = cex["quintile"].str[:2]                     # "Q1" ... "Q5"

# One row per year, five columns (Q1 = bottom ... Q5 = top).
cex = cex.pivot(index="year", columns="q", values="normalized_weight")[["Q1", "Q2", "Q3", "Q4", "Q5"]]

# Stop if a year is missing or a year's five shares don't add up to 1.
if cex.reindex(YEARS).isna().any().any() or not np.allclose(cex.reindex(YEARS).sum(axis=1), 1, atol=1e-4):
    raise SystemExit("ERROR: CEX spending shares are missing a year or do not sum to 1.")


# ----------------------------------------------------------------------------
# CPS: quintile shares of state income tax and property tax
# ----------------------------------------------------------------------------

# IPUMS "not in universe" and missing codes.  Values at or above the code
# are set to 0.  INCDRT has only 5 digits, so its code is 99999.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
    "STATETAX":  9999997, "PROPTAX":     99997,
    "STATAXAC":  9999999,
}

# BLS Employer Costs for Employee Compensation: benefits are about 21.6% of
# compensation.  Used only to rank households, as in the earned income script.
ECEC_RATE = 0.216

print("Loading CPS ASEC extract...")
cps = pd.read_csv(find_file("cps_00015.csv"), low_memory=False)  # one row per person

# Stop if the extract is missing a needed variable.
missing = [c for c in ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES) if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: CPS extract is missing {missing}. Add them to the IPUMS extract.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()

# 2014 ASEC has two split samples, each weighted to the full population.
# Keep the 3/8 redesigned sample (HFLAG == 1) so income year 2013 matches 2014 on.
if "HFLAG" not in cps.columns:
    raise SystemExit("CPS file is missing HFLAG (needed to split the 2014 ASEC)")
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)].copy()

# Blanks (variable not collected that year) and "not in universe" codes
# (e.g. 99999999) both become 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# Pension and retirement income, used only to rank households.  From the 2019
# ASEC on, IPUMS INCRETIR covers only retirement-account income of people 58
# and older.  Pensions (INCPEN1, INCPEN2), annuities (INCRANN) and retirement
# accounts at every age (INCRET1, INCRET2) are separate variables.  Adding
# them back rebuilds the pre-2019 total, so the ranking means the same thing
# every year.
PENSION_2019_ON = ["INCPEN1", "INCPEN2", "INCRANN", "INCRET1", "INCRET2"]
if all(c in cps.columns for c in PENSION_2019_ON):
    rebuilt = pd.Series(0.0, index=cps.index)  # start everyone at $0
    for col in PENSION_2019_ON:
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)
        rebuilt += values.where(values < 9999999, 0)          # 9999999 = not in universe
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]  # replace from the 2019 ASEC on
else:
    print("\n" + "!" * 78)
    print("WARNING: the CPS extract has no INCPEN1, INCPEN2, INCRANN, INCRET1, INCRET2.")
    print("  From the 2019 ASEC on, INCRETIR leaves out pensions and annuities, so")
    print("  retirees are ranked too low in income years 2018-2022.")
    print("  Add those five variables to the IPUMS extract and rerun.")
    print("!" * 78 + "\n")


def cps_tax_shares(income_year, column):
    """Each quintile's share of state income tax or PROPTAX in one income year."""
    survey_year = income_year + 1          # the ASEC asks about last year
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")

    # Ranking income: same definition as build_earned_income_panel.
    # Before 1988 the CPS lumps dividends, rent and other income into INCDRT.
    if survey_year < 1988:
        capital = people["INCDRT"] + people["INCINT"]
    else:
        capital = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]
    # Wages + business + farm + employer benefits + pensions + capital income.
    # Employer benefits: if benefits are 21.6% of pay plus benefits, then
    # benefits = wages x 0.216 / (1 - 0.216), about 28% of wages.
    people["rank_income"] = (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
                             + people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
                             + people["INCRETIR"] + capital)

    # State income tax: after state credits (STATAXAC) from the 2005 ASEC
    # (income year 2004) on, before credits (STATETAX) for earlier years.
    # A negative STATAXAC is a refundable state credit bigger than the tax
    # owed.  It stays negative and nets against the household's state tax.
    # BEA has no state refundable credit line, so it isn't double counted
    # as a transfer.
    # Example: $1,000 of tax and a $1,300 state EITC is -$300.
    if survey_year >= 2005:
        people["state_tax"] = people["STATAXAC"]
    else:
        people["state_tax"] = people["STATETAX"]

    # We checked the householder and spouse records in the 1992-2023 ASEC
    # poverty extract, using the tax field selected above. Among couples with
    # any nonzero tax or credit, we found none with amounts on both records.
    # This checks spouses, not filing status. We sum the records because
    # different returns in one household can have identical dollar amounts.
    state_tax = people.groupby("SERIAL")["state_tax"].sum()

    # One row per household (SERIAL is the household ID).
    hh = people.groupby("SERIAL").agg(
        rank_income = ("rank_income", "sum"),    # household income for ranking
        n_persons   = ("YEAR",        "size"),   # number of people in the household
        weight      = ("ASECWTH",     "first"),  # household survey weight
        PROPTAX     = ("PROPTAX",     "max"),    # household-level variable
    )
    hh["state_tax"] = state_tax.reindex(hh.index).fillna(0)
    hh = hh[hh["weight"] > 0].copy()  # drop households with no weight

    # CBO-style quintiles: sort by size-adjusted income, and put each
    # household in the quintile that holds the middle of its people.
    # Size-adjusted: a family of 4 with $100,000 counts as $100,000 / 2 = $50,000.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]  # people each household stands for

    # As in the earned income script: line everyone up poorest to richest.
    # midpoint is where this household's middle person stands, as a share
    # of the line (0.40 = 40% of the way up).
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()

    # Midpoints 0-0.2 go to quintile 0 (bottom), 0.2-0.4 to 1, ..., 0.8-1 to 4 (top).
    # Same pd.cut as the earned income script, but numbered 0-4 to match the five slots below.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[0, 1, 2, 3, 4],              # group numbers
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)

    # Each quintile's tax dollars (tax x weight, added up), then its share of the total.
    dollars = (hh[column] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if dollars.sum() <= 0:
        raise SystemExit(f"ERROR: {column} is zero for every household in ASEC {survey_year}.")
    return dollars / dollars.sum()


STATETAX_YEARS = range(1991, 2023)   # income years with STATETAX or STATAXAC
PROPTAX_YEARS  = range(1991, 2018)   # income years with PROPTAX

print("Computing CPS tax shares...")
income_tax_shares   = {y: cps_tax_shares(y, "state_tax") for y in STATETAX_YEARS}  # {year: five shares}
property_tax_shares = {y: cps_tax_shares(y, "PROPTAX")  for y in PROPTAX_YEARS}   # {year: five shares}


# ----------------------------------------------------------------------------
# Years the CPS tax variables do not cover
# ----------------------------------------------------------------------------

def carry_shares(cps_link_year_shares, second_source, link_year, year):
    """CPS shares in the link year + the change in the second source's
    shares between the link year and `year`."""
    # Example: CPS top share in 1991 = 60%.  TAXSIM top share is 55% in
    # 1991 and 52% in 1985, so 1985 = 60% + (52% - 55%) = 57%.
    shares = cps_link_year_shares + (second_source[year] - second_source[link_year])
    shares = np.clip(shares, 0, None)  # a share below zero becomes zero
    return shares / shares.sum()       # rescale so the five add to 1


# State income tax, 1979-1990: TAXSIM
taxsim_csv = os.path.join(OUTPUT_DIR, "state_income_tax_shares_taxsim.csv")

if os.path.exists(taxsim_csv):
    # One row per year, five columns (Bottom ... Top).
    taxsim = pd.read_csv(taxsim_csv).pivot(index="income_year", columns="quintile", values="taxsim_share")
    taxsim = taxsim.reindex(index=range(1979, 1992), columns=QUINTILES)
    if taxsim.isna().any().any():
        raise SystemExit("ERROR: state_income_tax_shares_taxsim.csv is missing a year in 1979-1991.")
    taxsim = {y: taxsim.loc[y].values for y in taxsim.index}  # {year: five shares}
    for year in range(1979, 1991):
        income_tax_shares[year] = carry_shares(income_tax_shares[1991], taxsim, 1991, year)
    # Print 1991 CPS next to 1991 TAXSIM as a check, plus what 1979 ends up as.
    print("\nState income tax shares, percent (1991: CPS STATETAX next to TAXSIM):")
    print("  1991 CPS    ", np.round(income_tax_shares[1991] * 100, 1))
    print("  1991 TAXSIM ", np.round(taxsim[1991] * 100, 1))
    print("  1979 TAXSIM ", np.round(taxsim[1979] * 100, 1))
    print("  1979 used   ", np.round(income_tax_shares[1979] * 100, 1))
else:
    print("\n*** state_income_tax_shares_taxsim.csv not found in output/.")
    print("*** State income tax for 1979-1990 uses the 1991 shares.")
    print("*** Run state_income_tax_taxsim_v5.py first to use TAXSIM for those years.")
    for year in range(1979, 1991):
        income_tax_shares[year] = income_tax_shares[1991]

# Property tax on homes, 2018-2022: Consumer Expenditure Survey.
# Each quintile's dollars = households (thousands) x average property tax.
cex_property = pd.read_csv(find_file("cex_property_tax_by_quintile_2017_2022.csv"))
cex_property["dollars"] = cex_property["consumer_units_thousands"] * cex_property["property_tax_mean"]

# One row per year, five columns (Q1 = bottom ... Q5 = top).
cex_property = cex_property.pivot(index="year", columns="quintile", values="dollars")[["Q1", "Q2", "Q3", "Q4", "Q5"]]
if cex_property.reindex(range(2017, 2023)).isna().any().any():
    raise SystemExit("ERROR: the CEX property tax file is missing a year in 2017-2022.")
cex_property = cex_property.div(cex_property.sum(axis=1), axis=0)  # dollars -> shares that add to 1
cex_property = {y: cex_property.loc[y].values for y in cex_property.index}  # {year: five shares}

for year in range(2018, 2023):
    property_tax_shares[year] = carry_shares(property_tax_shares[2017], cex_property, 2017, year)

# Property tax on homes, 1979-1990: no second source, so 1991 is used.
for year in range(1979, 1991):
    property_tax_shares[year] = property_tax_shares[1991]

# Print 2017 CPS next to 2017 CEX as a check, plus what 2022 ends up as.
print("\nProperty tax shares, percent:")
print("  2017 CPS    ", np.round(property_tax_shares[2017] * 100, 1))
print("  2017 CEX    ", np.round(cex_property[2017] * 100, 1))
print("  2022 CEX    ", np.round(cex_property[2022] * 100, 1))
print("  2022 used   ", np.round(property_tax_shares[2022] * 100, 1))


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

rows = []  # one row per year and quintile

for year in YEARS:
    # Households in each quintile (CBO reports millions, so x 1 million).
    households = np.array([cbo_t01.loc[(year, g), "num_households"] for g in CBO_GROUPS]) * 1e6

    def per_household(total_dollars, shares):
        # National total x quintile share / households in quintile.
        # Example (made-up numbers): $400 billion x 60% / 25 million = $9,600.
        return np.round(total_dollars * shares / households).astype(int)

    def cbo_tax(column):
        # CBO's average tax per household for each quintile, in this year's dollars.
        values = [cbo_t07.loc[(year, g), column] for g in CBO_GROUPS]
        return np.round(np.array(values, dtype=float) * to_current_dollars[year]).astype(int)

    # Federal: CBO taxes (already per household)
    fed_pit     = cbo_tax("individual_inc_tax")
    fed_payroll = cbo_tax("payroll_taxes")
    fed_excise  = cbo_tax("excise_taxes")
    fed_corporate = cbo_tax("corporate_inc_tax")

    # Federal: OMB totals ($ millions), split across quintiles.
    social_other = (omb_number(omb24.iloc[18, omb24_col[year]]) - futa[year]   # state UI deposits + railroad UI
                    + omb_number(omb24.iloc[12, omb24_col[year]])              # railroad retirement
                    + omb_number(omb24.iloc[13, omb24_col[year]])
                    + omb_number(omb24.iloc[22, omb24_col[year]]))             # other retirement
    fed_customs      = per_household(need(customs, year, "OMB customs duties") * 1e6, cbo_shares(year, "excise_taxes"))
    fed_social_other = per_household(social_other * 1e6,                              cbo_shares(year, "payroll_taxes"))
    fed_estate       = per_household(need(estate_gift, year, "OMB estate and gift taxes") * 1e6, estate_shares(year))

    fed_other = fed_excise + fed_customs + fed_social_other + fed_estate
    fed_total = fed_pit + fed_payroll + fed_corporate + fed_other

    # State and local: Census totals (dollars), split across quintiles.
    spending = cex.loc[year].values  # each quintile's share of spending
    totals   = sl.loc[year]          # this year's Census totals
    # "Other" taxes = total taxes minus the five Census lines we count separately.
    other    = (totals["total"] - totals["property"] - totals["gen_sales"]
                - totals["sel_sales"] - totals["income"] - totals["corporate"])

    sl_sales    = per_household(totals["gen_sales"] + totals["sel_sales"], spending)
    sl_income   = per_household(totals["income"], income_tax_shares[year])
    sl_property = per_household(need(home_property_tax, year, "BEA property tax on homes"),
                                property_tax_shares[year])
    sl_mv_other = per_household(other, spending)

    # Business property tax = all property tax (Census) minus tax on owner-occupied
    # homes (BEA).  2022: about $649 billion - $220 billion = $430 billion.
    # Split by capital income.
    business_property = totals["property"] - need(home_property_tax, year, "BEA property tax on homes")
    if business_property < 0:
        raise SystemExit(f"ERROR: business property tax is negative in {year}.")
    sl_business_property = per_household(business_property, capital_shares(year))
    sl_corporate = per_household(totals["corporate"], cbo_shares(year, "corporate_inc_tax"))
    sl_total    = sl_sales + sl_income + sl_property + sl_business_property + sl_mv_other + sl_corporate

    # One row per quintile.  i is the position (0 = bottom ... 4 = top).
    for i, quintile in enumerate(QUINTILES):
        rows.append({
            "income_year":      year,
            "quintile":         quintile,
            "fed_total":        int(fed_total[i]),
            "fed_pit":          int(fed_pit[i]),
            "fed_payroll":      int(fed_payroll[i]),
            "fed_other":        int(fed_other[i]),
            "fed_excise":       int(fed_excise[i]),
            "fed_customs":      int(fed_customs[i]),
            "fed_social_other": int(fed_social_other[i]),
            "fed_estate":       int(fed_estate[i]),
            "fed_corporate":    int(fed_corporate[i]),
            "sl_total":         int(sl_total[i]),
            "sl_sales":         int(sl_sales[i]),
            "sl_income":        int(sl_income[i]),
            "sl_property":      int(sl_property[i]),
            "sl_business_property": int(sl_business_property[i]),
            "sl_mv_other":      int(sl_mv_other[i]),
            "sl_corporate":     int(sl_corporate[i]),
            "total_taxes":      int(fed_total[i] + sl_total[i]),
        })


# ----------------------------------------------------------------------------
# Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(rows)
output_csv = os.path.join(OUTPUT_DIR, "tax_distribution_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Saved {len(panel)} rows to {output_csv}")

# Print 2022 as a quick check.
print("\n2022, dollars per household:")
print(panel[panel["income_year"] == 2022].drop(columns="income_year").to_string(index=False))
