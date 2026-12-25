"""
tax_distribution_panel_v11.py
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
    
    sl_mv_other       all other taxes (e.g. motor vehicle and other licenses,
                      severance, death and gift taxes)
                      
    sl_corporate      corporate income tax
    
    sl_total          sum of the five

  total_taxes         fed_total + sl_total


What counts as a tax on households?
-----------------------------------
Every tax a household pays, directly or indirectly, to federal, state or
local government.  The corporate income tax is counted the way CBO does
it: 75% falls on owners of capital (by interest, dividends, rents and
capital gains) and 25% on workers (by pay).  The income script adds the
same dollars to earned income, so income after taxes and transfers
doesn't change, only earned income and tax rates at the top go up.

Left out on purpose: property taxes paid by businesses.

Refundable tax credits are subtracted inside CBO's income tax, so they
are counted once here, as lower taxes, and not again as transfers.


Where do the national totals come from?
---------------------------------------
Federal income, payroll, corporate and excise taxes: CBO already gives
the average tax per household in each quintile (Table 7), in 2022
dollars.  We change them to current dollars with the PCE price index.
No national total is needed.

https://www.cbo.gov/publication/59757

Every other tax starts from a national dollar total:

    tax                     national total
    customs                 OMB Historical Table 2.5
    fed_social_other        OMB Historical Table 2.4, minus the federal
                            unemployment tax, which CBO's payroll tax
                            already counts
    estate and gift         OMB Historical Table 2.5
    state and local         Census State & Local Government Finances,
                            except property tax on homes, which is BEA
                            (FRED A2016C1A027NBEA)


How totals are split across quintiles
-------------------------------------
For each tax and year:

    dollars per household = national total x quintile share
                            / households in quintile

Households per quintile come from CBO Table 1.  CBO quintiles hold equal
numbers of people, so the bottom quintile has more households than the
top.  Each tax's quintile shares come from:

    tax                     quintile shares
    customs                 CBO excise tax shares (Table 12)
    fed_social_other        CBO payroll tax shares (Table 12)
    estate and gift         Treasury Office of Tax Analysis
    S&L sales and other     BLS Consumer Expenditure Survey (share of
                            spending; 1979-1983 use 1984, the first
                            survey year)
    S&L income              CPS STATETAX
    S&L property (homes)    CPS PROPTAX
    S&L corporate           CBO corporate tax shares (Table 12)

As an example: if state income taxes are $400 billion and the CPS says
the top quintile pays 60%, the top quintile pays $240 billion.  With 25
million households in it, that's $240B / 25 million = $9,600 per
household.

CPS shares: we rank CPS households the way CBO does (market income
divided by the square root of household size, 20% of people in each
quintile).  STATETAX and PROPTAX come from the Census Bureau's tax model.

Years the CPS doesn't cover: STATETAX starts in income year 1991 and
PROPTAX covers 1991-2017.  For other years we start from the nearest CPS
year and move the shares by how much a second source changed:

    shares in year t = CPS shares in the nearest CPS year
                       + (second source in year t - second source in that CPS year)

    State income tax, 1979-1990: second source is NBER TAXSIM
    (state_income_tax_taxsim_v2.py, run first).  If its output is
    missing, the script says so and uses the 1991 shares.

    Property tax on homes, 2018-2022: second source is the BLS Consumer
    Expenditure Survey, Table 1101
    (data/raw/bls_ce/cex_property_tax_by_quintile_2017_2022.csv).

    Property tax on homes, 1979-1990: no second source, so the 1991
    shares are used.


Data rules
----------
- Fiscal years: OMB and Census numbers are for fiscal years.  We treat
  each fiscal year as the calendar year it ends in.

- Missing data: if a source is missing a number the script needs, the
  script stops with an error.  It never fills the gap with zero.  The
  only years that borrow another year's shares are the ones noted above.

- The CPS extract must include STATETAX, PROPTAX and FILESTAT, plus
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

# OMB's Excel files trigger a harmless formatting warning; we hide it.
warnings.filterwarnings("ignore", message="Workbook contains no default style")


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs are searched for anywhere under
# <repo>/data/raw/ and the output goes to <repo>/output/.  Set DATA_ROOT or
# OUTPUT_DIR to override.

HERE = os.path.dirname(os.path.abspath(__file__))  # Lists the directory where this src script is saved


# Function to find the directory root path of the current src script

def find_repo_root(start):
    cur = os.path.abspath(start)  # The current folder (directory) I'm checking now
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

# Setting the project's data/raw folder to read in data inputs, unless DATA_ROOT is set
# when the script is run (e.g. DATA_ROOT=/some/folder python3 this_script.py).
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")

# Setting the project's output folder to write csv files to (OUTPUT_DIR works the same way).
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't already exist.


def find_file(pattern):
    """Latest file under DATA_ROOT matching `pattern`.  Stops if none."""
    # We search the DATA_ROOT and all its subfolders for paths matching the file pattern we're looking for.
    # We sort the matching paths so they come back in a consistent order.
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    # If nothing is matched, stop and say what we looked for and where.
    if not matches:
        raise FileNotFoundError(f"No file matching '{pattern}' under {DATA_ROOT}")
    # If more than one file matches, use the last one in A-to-Z order.
    # With years in the names, that's the newest (2023 comes after 2022).
    return matches[-1]


def need(table, year, what):
    """table[year], or stop with a clear message.  No silent zeros."""
    # We look up a year in a {year: value} table.  If the year is missing or blank,
    # we stop and say which source is missing it, instead of just using 0.
    # "what" is just the source's name for the error message.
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
    # Keep all households (not just the elderly or families with children) and only the five quintiles.
    df = df[(df["household_type"] == "all_households") & (df["income_group"].isin(CBO_GROUPS))]
    # Look up rows by (year, quintile), e.g. cbo_t07.loc[(2022, "lowest_quintile"), "payroll_taxes"].
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)    # num_households, millions
cbo_t07 = read_cbo(7)    # average federal taxes per household, 2022 dollars
cbo_t12 = read_cbo(12)   # each group's share of each federal tax, percent

# CBO's dollars are in 2022 prices.  We change them to each year's own prices
# with the PCE price index:  value x PCE[year] / PCE[2022].
# Example (made-up numbers): $1,000 in 2022 dollars, PCE 2000 = 70, PCE 2022 = 100,
# so $1,000 x 70 / 100 = $700 in 2000 dollars.
pce = pd.read_csv(find_file("PCEPI_annual*.csv"))
pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year       # first column is a date, e.g. 2022-01-01
pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])  # the 2022 index value
to_current_dollars = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))  # {year: PCE[year] / PCE[2022]}


def cbo_shares(year, column):
    """Each quintile's share of a federal tax from CBO Table 12 (five
    numbers that add up to 1)."""
    # CBO's five shares add to slightly less than 100%, because CBO leaves
    # households with negative income out of the bottom quintile.  We divide
    # by their sum so they add to exactly 1.
    # Example (made-up numbers): 1, 4, 10, 20, 64 (sum 99) -> 1/99, 4/99, ... 64/99.
    pct = np.array([cbo_t12.loc[(year, g), column] for g in CBO_GROUPS], dtype=float)
    return pct / pct.sum()


# ----------------------------------------------------------------------------
# OMB Historical Tables 2.4 and 2.5 ($ millions, fiscal years)
# ----------------------------------------------------------------------------
# Table 2.4: years run across row 2; one receipt category per row.
# Table 2.5: years run down column 0; column 2 = estate and gift taxes,
# column 3 = customs duties.
# ".........." means zero.  Columns labelled "estimate" are not read.

def omb_number(cell):
    # Take out commas ("1,234" -> "1234").  A cell of only dots means zero.
    text = str(cell).replace(",", "").strip()
    return 0.0 if set(text) == {"."} else float(text)


# Table 2.4.  We make a {year: column number} lookup from the years in row 2,
# e.g. omb24_col[2022] = the column holding 2022.
omb24 = pd.read_excel(find_file("BUDGET-*-TAB-3-4*.xls*"), header=None)
omb24_col = {int(y): c for c, y in omb24.iloc[2, :].items() if str(y).strip().isdigit()}

# The rows we read, by row number, with the label that must be in column 0.
# If OMB moves rows in a later budget, the label won't match and the script stops,
# so we never read the wrong row by accident.
OMB24_ROWS = {12: "Trust funds",                                  # railroad retirement
              13: "Railroad social security equivalent account",
              18: "Total",                                        # unemployment insurance
              22: "Total"}                                        # other retirement
for row, label in OMB24_ROWS.items():
    if str(omb24.iloc[row, 0]).strip() != label:
        raise SystemExit(f"ERROR: OMB Table 2.4 row {row} is not '{label}'. Check the file layout.")
# The two "Total" rows above could be any total, so we also check the section headings above them.
if "Unemployment insurance" not in str(omb24.iloc[15, 0]) or "Other retirement" not in str(omb24.iloc[19, 0]):
    raise SystemExit("ERROR: OMB Table 2.4 layout changed. Check the row numbers.")

# Table 2.5.  We check the column headings, then keep only rows whose first cell is a year.
omb25 = pd.read_excel(find_file("BUDGET-*-TAB-3-5*.xls*"), header=None)
if "Estate" not in str(omb25.iloc[2, 2]) or "Customs" not in str(omb25.iloc[2, 3]):
    raise SystemExit("ERROR: OMB Table 2.5 layout changed. Check the column numbers.")
omb25 = omb25[omb25.iloc[:, 0].astype(str).str.strip().str.isdigit()]
omb25_year  = omb25.iloc[:, 0].astype(str).str.strip().astype(int)
estate_gift = dict(zip(omb25_year, omb25.iloc[:, 2].map(omb_number)))  # {year: $ millions}
customs     = dict(zip(omb25_year, omb25.iloc[:, 3].map(omb_number)))  # {year: $ millions}

# Federal unemployment tax (FUTA).  CBO's payroll taxes already include it,
# so we take it out of OMB's unemployment insurance total to avoid counting it twice.
#   1984 on   OMB Public Budget Database receipts (BUDGET-*-DB-3.xlsx),
#             accounts 804201 and 012100, $ thousands
#   1979-83   the database lumps FUTA with state deposits, so we use BEA NIPA
#             Table 3.6 line 9 (series CON150, $ millions)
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
# Shares are rescaled to sum to 1 (Treasury leaves out families with
# negative income).

estate_table = pd.read_csv(find_file("*treasury_estate_gift_shares.csv"))


def estate_shares(year):
    # Pick the Treasury table for this year (see the list above).
    source = "paper85_2000" if year <= 2008 else "ota_2016" if year <= 2015 else f"ota_{year}"
    rows = estate_table[estate_table["source_id"] == source]
    if rows.empty:
        raise SystemExit(f"ERROR: no Treasury estate tax shares for {year}.")
    pct = dict(zip(rows["group"], rows["share_pct"]))  # {group: percent}, e.g. pct["p0_20"]
    # Treasury splits the top 20% into smaller groups (top 10%, top 1% and so on),
    # so we take the bottom four quintiles as given and give the top quintile
    # everything else.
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

# Our short name -> Census column name.  In each name, the first code (e.g. R05)
# is the column's number in the Census file and the second (e.g. T01) is
# Census's item code.
CENSUS_COLS = {"total":      "(R05) Total Taxes",
               "property":   "(R06) Property Tax (T01)",
               "gen_sales":  "(R09) Total Gen Sales Tax (T09)",
               "sel_sales":  "(R10) Total Select Sales Tax",
               "income":     "(R27) Individual Income Tax (T40)",
               "corporate":  "(R28) Corp Net Income Tax (T41)"}
# One row per year, one column per tax, in dollars: take out "$" and commas,
# then $ thousands x 1,000 = dollars.
sl = pd.DataFrame({name: pd.to_numeric(census[col].astype(str).str.replace(r"[$,]", "", regex=True),
                                       errors="coerce") * 1000.0
                   for name, col in CENSUS_COLS.items()})
if sl.reindex(YEARS).isna().any().any():
    raise SystemExit("ERROR: results.csv is missing a state and local tax total for some year.")

# Property tax on owner-occupied homes, BEA ($ billions, calendar year).
# We use BEA here and not Census, because Census's property tax also
# includes what businesses pay.
bea_homes = pd.read_csv(find_file("A2016C1A027NBEA.csv"))
home_property_tax = dict(zip(pd.to_datetime(bea_homes.iloc[:, 0]).dt.year, bea_homes.iloc[:, 1] * 1e9))  # {year: dollars}

# BLS Consumer Expenditure Survey: each quintile's share of spending.
# 1984-2022 from BLS tables; 1979-1983 use the 1984 shares (no survey).
# Note: BLS ranks households by money income, not CBO's market income.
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

# IPUMS "not in universe" / missing codes.  Values at or above the code are
# set to 0.  INCDRT is a 5-digit variable (99999 = not in universe).
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
    "STATETAX":  9999997, "PROPTAX":     99997,
}

# BLS Employer Costs for Employee Compensation: benefits are about 21.6% of
# compensation.  Used only to rank households, as in the earned income script.
ECEC_RATE = 0.216

print("Loading CPS ASEC extract...")
cps = pd.read_csv(find_file("cps_00015.csv"), low_memory=False)  # one row per person

# Stop if the extract is missing a variable we need.
missing = [c for c in ["YEAR", "SERIAL", "ASECWTH", "FILESTAT"] + list(NIU_CODES) if c not in cps.columns]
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
# A "not in universe" code (e.g. 99999999) also becomes 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
for col in ["ASECWTH", "FILESTAT"]:
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)

# Pension and retirement income, used only to rank households.  From the 2019
# ASEC on, IPUMS INCRETIR covers only retirement-account income of people 58
# and older; pensions (INCPEN1, INCPEN2), annuities (INCRANN) and retirement
# accounts at every age (INCRET1, INCRET2) are separate variables.  Rebuild
# the pre-2019 total from them so the ranking means the same thing each year.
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
    """Each quintile's share of STATETAX or PROPTAX in one income year."""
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

    # STATETAX on a joint return (FILESTAT 1-3) can appear on both spouses'
    # records; count it once.  Negative STATETAX is a refundable state
    # credit larger than the tax owed.  It stays negative so it nets against
    # the household's state tax (BEA has no state refundable credit line, so
    # it is not counted again as a transfer).
    joint = people["FILESTAT"].isin([1, 2, 3])
    # Household state tax = single filers added up + joint returns counted once
    # (duplicates on the same household with the same amount are dropped).
    state_tax = pd.concat([
        people[~joint].groupby("SERIAL")["STATETAX"].sum(),
        people[joint].drop_duplicates(["SERIAL", "STATETAX"]).groupby("SERIAL")["STATETAX"].sum(),
    ]).groupby(level=0).sum()

    # One row per household (SERIAL is the household ID).
    hh = people.groupby("SERIAL").agg(
        rank_income = ("rank_income", "sum"),    # household income for ranking
        n_persons   = ("YEAR",        "size"),   # number of people in the household
        weight      = ("ASECWTH",     "first"),  # household survey weight
        PROPTAX     = ("PROPTAX",     "max"),    # household-level variable
    )
    hh["STATETAX"] = state_tax.reindex(hh.index).fillna(0)
    hh = hh[hh["weight"] > 0].copy()  # drop households with no weight

    # CBO-style quintiles: sort by size-adjusted income; a household goes in
    # the quintile that holds the middle of its people.
    # Size-adjusted: a family of 4 with $100,000 counts as $100,000 / 2 = $50,000.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]  # people each household stands for
    # Midpoint lines everyone up poorest to richest and tells us where this household's
    # middle person stands, as a share of the line (0.40 = 40% of the way up).
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # 0-0.2 -> 0 (bottom), 0.2-0.4 -> 1, ..., 0.8-1 -> 4 (top).
    hh["quintile"] = np.minimum((midpoint * 5).astype(int), 4)

    # Each quintile's tax dollars (tax x weight, added up), then its share of the total.
    dollars = (hh[column] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if dollars.sum() <= 0:
        raise SystemExit(f"ERROR: {column} is zero for every household in ASEC {survey_year}.")
    return dollars / dollars.sum()


STATETAX_YEARS = range(1991, 2023)   # income years with STATETAX
PROPTAX_YEARS  = range(1991, 2018)   # income years with PROPTAX

print("Computing CPS tax shares...")
income_tax_shares   = {y: cps_tax_shares(y, "STATETAX") for y in STATETAX_YEARS}  # {year: five shares}
property_tax_shares = {y: cps_tax_shares(y, "PROPTAX")  for y in PROPTAX_YEARS}   # {year: five shares}


# ----------------------------------------------------------------------------
# Years the CPS tax variables do not cover
# ----------------------------------------------------------------------------

def carry_shares(cps_link_year_shares, second_source, link_year, year):
    """CPS shares in the link year + the change in the second source's
    shares between the link year and `year`."""
    # Example (made-up numbers): CPS top share in 1991 = 60%.  TAXSIM top share
    # is 55% in 1991 and 52% in 1985, so 1985 = 60% + (52% - 55%) = 57%.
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
    print("*** Run state_income_tax_taxsim.py first to use TAXSIM for those years.")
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
        # CBO's average tax per household for each quintile, changed to this year's dollars.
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
    # "Other" taxes = total taxes minus the five we count separately.
    other    = (totals["total"] - totals["property"] - totals["gen_sales"]
                - totals["sel_sales"] - totals["income"] - totals["corporate"])

    sl_sales    = per_household(totals["gen_sales"] + totals["sel_sales"], spending)
    sl_income   = per_household(totals["income"], income_tax_shares[year])
    sl_property = per_household(need(home_property_tax, year, "BEA property tax on homes"),
                                property_tax_shares[year])
    sl_mv_other = per_household(other, spending)
    sl_corporate = per_household(totals["corporate"], cbo_shares(year, "corporate_inc_tax"))
    sl_total    = sl_sales + sl_income + sl_property + sl_mv_other + sl_corporate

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
