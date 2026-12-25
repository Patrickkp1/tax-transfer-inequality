"""
transfer_distribution_panel_v11.py
==================================

Builds a long-format panel of average government transfer payments per
household by quintile, 1979-2022.  For each income year and each of the
five quintiles, the panel reports per-household dollars from:

    OASI                 — old-age Social Security
    Medicare             — net of enrollee premiums (Part A voluntary, B, D)
    SSDI                 — Social Security Disability Insurance
    Medicaid + CHIP
    SNAP                 — food stamps
    Other federal        — UI, SSI, veterans, rental assistance,
                           school meals, Lifeline, etc.
    State and local      — S&L social benefits (incl. TANF, LIHEAP, WIC,
                           foster care)

Rule for national totals: every program BEA records as a government social
benefit to persons comes from BEA NIPA Table 3.12. Other sources are used
only for (a) transfers BEA does not record as social benefits — HUD/USDA
rental assistance, public housing, and elderly/disabled housing (OMB),
school meals, child care meals and summer meals (USDA), Lifeline
(USAC), and 2021 rental/mortgage arrears relief (BEA Table 5.11) — (b) the
OASI/DI split of BEA line 5 (SSA trust funds), and (c) the Medicare
premium offset (Medicare Trustees).

Not counted: in-kind services (Head Start, child care, SSBG, TANF non-cash
services), VA-run medical care, and student loan relief.

Refundable tax credits (BEA line 25) are left out of transfers. BEA line 25
holds the full value of the credits (EITC, CTC, education credits, ACA
premium credits, 2008 stimulus, Making Work Pay, 2020-21 recovery rebates),
and CBO's individual income tax already subtracts that same full value.
The credits are counted once, as lower federal taxes in
tax_distribution_panel_v5.py. BEA "to persons" lines include small payments
to nonprofits serving households.

Quintile allocation weights come from CBO Tables 5 and 6 (researcher CSVs,
households ranked by market income), weighted by CBO Table 1 household
counts, except for OASI where the script optionally re-ranks households by
earned income using a CPS extract when available.

v8 change (vs v7): per-household dollars divide each quintile's program
total by the number of households in that quintile (Census HH-1 total x
the quintile's share of households in CBO Table 01).  CBO quintiles hold
equal numbers of people, so the bottom quintile has more households than
the top; v7 divided by total households / 5.  The "average" row is now
weighted by households.

v10 change (vs v9): railroad retirement (L12), PBGC (L13) and black lung
(L22) are earnings-based pensions and disability insurance, so they now use
CBO Table 05 social insurance shares instead of Table 06 means-tested
shares. National totals are unchanged. Two out-of-date comments were also
corrected (public housing is included; BEA treats the Universal Service
Fund as part of the business sector).

v11 change (vs v10): adds programs that go to households but are not in
BEA Table 3.12:
  - HUD Housing for the Elderly (Section 202, OMB account 320), Housing for
    Persons with Disabilities (Section 811, account 237), and Other Assisted
    Housing Programs (Section 236 and rent supplement, account 206). BEA
    records these as housing subsidies (Table 3.13).
  - USDA Child and Adult Care Food Program and Summer Food Service Program
    (ccsummar*.xlsx, sfsummar*.xlsx). Like school meals, BEA records these as
    grants to states. Special Milk is already in cncost.xlsx. In 2020-2021
    many school meals were reported under Summer Food instead of school
    lunch, so the two USDA files do not overlap.
All are split with CBO Table 06 means-tested shares.
Checked and left out: Pandemic EBT (already in BEA SNAP, line 21), FEMA
housing aid and Road Home grants (FEMA data start in 2002 and are by
disaster, not by year), and the Emergency Broadband Benefit / Affordable
Connectivity Program (BEA has not said where it records them, so adding
them could double count).

Output: output/transfer_distribution_panel.csv
"""

import os
import glob
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


# ----------------------------------------------------------------------------
# File paths — repo-aware
# ----------------------------------------------------------------------------
# This script is meant to live at <repo>/src/.  It walks up the directory
# tree until it finds a "data/raw" folder, then searches recursively for
# input files.  Output goes to <repo>/output/.
#
# Override either folder by setting the DATA_ROOT or OUTPUT_DIR env vars.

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


def find_file(pattern, must_exist=False):
    """Recursively search DATA_ROOT for a file matching `pattern`.
    Returns the latest match (alphabetical sort) or None.
    Raises FileNotFoundError when must_exist=True and nothing matches."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern),
                               recursive=True))
    if matches:
        return matches[-1]
    if must_exist:
        raise FileNotFoundError(
            f"No file matching '{pattern}' found under {DATA_ROOT}"
        )
    return None


def find_cbo_table(table_num):
    """Find a CBO supplemental table CSV by number (1-13).
    Returns the latest match.  Raises FileNotFoundError if nothing matches."""
    pattern = f"households_ranked_by_market_inc_table_{table_num:02d}_*_1979_*.csv"
    return find_file(pattern, must_exist=True)


# Discover input files.  All set to None when not found, so downstream
# code can gracefully skip data sources that haven't been downloaded yet.
oasi_trust_fund_csv  = find_file("OASI_Trust_Fund_Cost_*.csv")
di_trust_fund_csv    = find_file("DI_Trust_Fund_Cost_*.csv")
bea_nipa_excel       = find_file("Table*.xlsx")           # BEA NIPA 3.12
cbo_table05_csv      = find_cbo_table(5)
cbo_table06_csv      = find_cbo_table(6)
cbo_table01_csv      = find_cbo_table(1)   # household counts, for share weighting
nslp_excel           = find_file("cncost*.xlsx")           # USDA school lunch
cacfp_excel          = find_file("ccsummar*.xlsx", must_exist=True)  # USDA child & adult care meals
sfsp_excel           = find_file("sfsummar*.xlsx", must_exist=True)  # USDA summer meals
# Rental assistance is summed from account-level rows of the OMB Public
# Budget Database (outlays_fy*.xlsx); see RENTAL_ASSISTANCE_ACCOUNTS.
# USAC Lifeline disbursements: hand-cleaned authoritative panel built from
# USAC Annual Reports 1999–2024 + the official Lifeline Data & Statistics
# xlsx, with per-year High Cost / Lifeline / E-Rate / Rural Health Care
# columns. The script reads the "Lifeline ($M)" column.
usac_lifeline_excel  = find_file("USAC_USF_Disbursements*.xlsx", must_exist=True)

# OMB Public Budget Database (account-level outlays), used for rental assistance.
omb_outlays_excel    = find_file("outlays_fy*.xlsx", must_exist=True)

# BEA Table 5.11U line 14, "Other capital transfers paid to persons" (series
# W027RC), quarterly. Rows for W027RC copied from BEA's flat file
# https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt
bea_capital_transfers_csv = find_file("NipaDataQ_W027RC*.csv", must_exist=True)

# Optional full CPS extract — used to build OASI quintile weights from
# earned-income-ranked households.  If not present, the script falls back
# to CBO Table 05 social_security shares.
cps_extract_csv = (find_file("cps_00015.csv")
                   or os.path.join(DATA_ROOT, "cps_00015.csv"))

output_csv = os.path.join(OUTPUT_DIR, "transfer_distribution_panel.csv")


# ----------------------------------------------------------------------------
# Medicare offset (enrollee premiums)
# ----------------------------------------------------------------------------
# Gross Medicare benefits (BEA NIPA 3.12 line 6) are partly paid for by
# enrollees' own premiums (Part A voluntary enrollees, Part B, and Part D),
# so we subtract those before distributing. Deductibles and coinsurance are
# NOT subtracted: line 6 counts only program payments, so enrollee cost
# sharing is already outside it.
#
# Source: 2025 Medicare Trustees Report, Expanded and Supplementary Tables,
# "Operations of the HI Trust Fund" (column 5, Premiums from voluntary
# enrollees), "Operations of the Part B Account" and "Operations of the
# Part D Account" (column 1, Premiums from enrollees; Part D includes premiums
# paid directly to plans). $ millions, calendar years, cash basis.
# https://www.cms.gov/files/zip/2025-expanded-and-supplementary-tables-and-figures.zip

medicare_part_a_excel = find_file("Operations of the Hospital Insurance (HI) Trust Fund*.xlsx", must_exist=True)
medicare_part_b_excel = find_file("Operations of the Part B Account*.xlsx", must_exist=True)
medicare_part_d_excel = find_file("Operations of the Part D Account*.xlsx", must_exist=True)


def load_trustees_premiums(filepath, premium_col):
    """Read the premiums column ($M) by calendar year from a Trustees Report
    operations table (HI: column 5; Part B and Part D: column 1).
    Returns {year: $M}.
    Only historical years 1966-2024 are kept (later rows are projections)."""
    raw = pd.read_excel(filepath, sheet_name=0, header=None)
    out = {}
    for year_cell, premium_cell in zip(raw.iloc[:, 0], raw.iloc[:, premium_col]):
        year = pd.to_numeric(year_cell, errors="coerce")
        premium = pd.to_numeric(premium_cell, errors="coerce")
        if pd.isna(year) or not (1966 <= year <= 2024):
            continue
        if int(year) not in out:   # keep the first (historical) row for each year
            out[int(year)] = 0.0 if pd.isna(premium) else float(premium)
    return out


def load_medicare_premiums():
    """Part A (voluntary) + Part B + Part D enrollee premiums ($M) by year."""
    part_a = load_trustees_premiums(medicare_part_a_excel, premium_col=5)
    part_b = load_trustees_premiums(medicare_part_b_excel, premium_col=1)
    part_d = load_trustees_premiums(medicare_part_d_excel, premium_col=1)   # Part D starts 2006
    return {yr: part_a.get(yr, 0.0) + part_b.get(yr, 0.0) + part_d.get(yr, 0.0)
            for yr in part_b}


# ---------------------------------------------------------------------------
# Constants and lookup tables
# ---------------------------------------------------------------------------

years_to_run = list(range(1979, 2023))

quintile_names   = ["bottom", "second", "middle", "fourth", "top"]

# Maps CBO income_group text labels to our short quintile names
cbo_to_quintile_name = {
    "lowest_quintile":  "bottom",
    "second_quintile":  "second",
    "middle_quintile":  "middle",
    "fourth_quintile":  "fourth",
    "highest_quintile": "top",
}

# Total US households by year (Census CPS Table HH-1, thousands)
total_households_by_year = {
    1979: 80776, 1980: 82368, 1981: 83527, 1982: 83918, 1983: 85290,
    1984: 86789, 1985: 88458, 1986: 89479, 1987: 91066, 1988: 92830,
    1989: 93347, 1990: 94312, 1991: 95669, 1992: 96426, 1993: 97107,
    1994: 98990, 1995: 99627, 1996:101018, 1997:101018, 1998:102528,
    1999:103874, 2000:104705, 2001:108209, 2002:109297, 2003:111278,
    2004:112000, 2005:113146, 2006:114384, 2007:116011, 2008:117181,
    2009:117181, 2010:118682, 2011:119927, 2012:121084, 2013:122459,
    2014:124587, 2015:125819, 2016:126224, 2017:127586, 2018:128451,
    2019:129931, 2020:128451, 2021:129000, 2022:131434,
}


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------

def load_trust_fund_data():
    """Load OASI and DI Trust Fund benefit payments from CSV. Returns two dicts: {year: $M}."""
    oasi_payments = pd.read_csv(oasi_trust_fund_csv).set_index("Year")["Benefit_Payments"].to_dict()
    di_payments   = pd.read_csv(di_trust_fund_csv).set_index("Year")["Benefit_Payments"].to_dict()
    return oasi_payments, di_payments


def load_bea_lookup():
    """
    Parse BEA NIPA Table 3.12 (Table-1.xlsx).
    Returns a function: get_bea(line_number, year) -> value in $millions.

    Key lines used in this script:
      L5  = Social Security (OASDI, US residents only); split into OASI and
            DI using SSA trust fund shares
      L6  = Medicare (gross; enrollee premiums subtracted separately)
      L7  = Unemployment insurance (all levels)
      L12 = Railroad retirement
      L13 = Pension Benefit Guaranty Corporation
      L14 = Veterans life insurance
      L15 = Workers compensation (federal employees only)
      L16 = Military medical insurance (TRICARE/CHAMPVA)
      L17 = Veterans benefits (pension, disability, readjustment)
      L21 = SNAP
      L22 = Black lung benefits
      L23 = Supplemental Security Income (SSI)
      L25 = Refundable tax credits (NOT USED: already netted in CBO income tax)
      L26 = Other federal (payments to nonprofits, student aid, disaster
            relief, economic impact payments, etc.)
      L27 = Total S&L social benefits
      L32 = S&L Medical care = Medicaid (federal + state) + CHIP + state
            general medical aid
      L35 = Family assistance (AFDC/TANF), L38 = Energy assistance (LIHEAP),
      L39 = Other public assistance (WIC, foster care, adoption assistance)
            — all inside L27, so they are not added again.
    Source: BEA NIPA Handbook / MP-5, "Government Transactions".
    """
    raw = pd.read_excel(bea_nipa_excel, header=None)

    # Row 5 of the spreadsheet contains the year headers
    year_to_col = {}
    for col_idx, cell_val in enumerate(raw.iloc[5, :]):
        try:
            year = int(float(str(cell_val)))
            if 1960 <= year <= 2030:
                year_to_col[year] = col_idx
        except:
            pass

    # Column 0 contains BEA line numbers; build a row-index map from those
    line_to_row = {}
    for row_idx in range(7, len(raw)):
        try:
            line_num = int(float(str(raw.iloc[row_idx, 0])))
            line_to_row[line_num] = row_idx
        except:
            pass

    def get_bea(line_num, year):
        if line_num not in line_to_row or year not in year_to_col:
            return 0.0
        try:
            return float(raw.iloc[line_to_row[line_num], year_to_col[year]])
        except:
            return 0.0

    return get_bea


def load_usda_cost_column(path):
    """
    Read a USDA FNS program summary (CACFP or SFSP). Column 0 is the fiscal
    year; the last column is total federal cost in $ millions.
    Returns {fiscal_year: $millions}.
    """
    raw = pd.read_excel(path, header=None)
    out = {}
    for _, row in raw.iterrows():
        year  = pd.to_numeric(str(row.iloc[0]).strip(), errors="coerce")
        value = pd.to_numeric(row.iloc[-1], errors="coerce")
        if pd.notna(year) and pd.notna(value) and 1960 <= year <= 2030:
            out[int(year)] = float(value)
    return out


def load_other_child_nutrition():
    """
    CACFP + Summer Food federal cost ($M) by fiscal year (v11).
    Not BEA social benefits: federal grants to states, like school meals.
    """
    cacfp = load_usda_cost_column(cacfp_excel)
    sfsp  = load_usda_cost_column(sfsp_excel)
    return {y: cacfp.get(y, 0.0) + sfsp.get(y, 0.0) for y in set(cacfp) | set(sfsp)}


def load_nslp_data():
    """
    Load USDA NSLP + SBP total federal cost by fiscal year.
    Returns {fiscal_year: $millions}.
    """
    raw = pd.read_excel(nslp_excel, sheet_name=0, header=None)

    # Find the header row by looking for "Fiscal Year" in column 0
    header_row = None
    for idx, val in enumerate(raw.iloc[:, 0].map(str)):
        if "Fiscal Year" in val:
            header_row = idx
            break

    df = pd.read_excel(nslp_excel, sheet_name=0, header=header_row)
    df.columns = [str(c).strip() for c in df.columns]

    year_col  = next(c for c in df.columns if "Fiscal" in c or "Year" in c)
    value_col = next(c for c in df.columns if "Total Federal" in c)

    df = df[[year_col, value_col]].copy()
    df.columns = ["fiscal_year", "cost_millions"]
    df = df[pd.to_numeric(df["fiscal_year"], errors="coerce").notna()].copy()
    df["fiscal_year"]   = df["fiscal_year"].astype(float).astype(int)
    df["cost_millions"] = pd.to_numeric(df["cost_millions"], errors="coerce")

    return dict(zip(df["fiscal_year"], df["cost_millions"]))


# OMB Public Budget Database account codes for rental assistance paid on
# behalf of low-income households (all within Subfunction 604).
# HUD reorganized these accounts over time, so several codes are needed to
# cover 1979-2022:
#   164  Annual contributions for assisted housing (Section 8, through 1999)
#   319  Housing Certificate Fund (Section 8, 1997-2005, then run-off)
#   302  Tenant Based Rental Assistance (Housing Choice Vouchers, 2005+)
#   303  Project-based Rental Assistance (2005+)
#   195  Section 8 moderate rehabilitation, single room occupancy
#   137  USDA Rental Assistance Program (Agency: Department of Agriculture)
#  2002  USDA Rural Housing Voucher Account
# Treasury Emergency Rental Assistance (2021-2022) is NOT included: BEA
# records its current-rent payments as social benefits (already in Table
# 3.12) and its back-rent payments as capital transfers.
# Public housing operating and capital funds are included (listed below).
# Excluded: CDBG, HOME, homeless grants, and administrative accounts
# (services or grants to localities).
RENTAL_ASSISTANCE_ACCOUNTS = {
    ("Department of Housing and Urban Development", 164),
    ("Department of Housing and Urban Development", 319),
    ("Department of Housing and Urban Development", 302),
    ("Department of Housing and Urban Development", 303),
    ("Department of Housing and Urban Development", 195),
    # Public housing, valued at government cost (operating + capital),
    # the same convention CBO uses and HUD's Picture of Subsidized Households
    # uses for "spending per unit". BEA records these payments to public
    # housing authorities as housing subsidies, not social benefits.
    # Pre-1999 public housing capital ran through account 164 (above);
    # 304 replaces it from 1998, and 481 merges 163 + 304 from FY2021.
    ("Department of Housing and Urban Development", 163),  # Public Housing Operating Fund
    ("Department of Housing and Urban Development", 304),  # Public Housing Capital Fund
    ("Department of Housing and Urban Development", 481),  # Public Housing Fund (FY2021+)
    ("Department of Housing and Urban Development", 218),  # HOPE VI revitalization
    # v11: elderly / disabled / older assisted housing (BEA housing subsidies)
    ("Department of Housing and Urban Development", 320),  # Housing for the Elderly (Section 202)
    ("Department of Housing and Urban Development", 237),  # Housing for Persons with Disabilities (Section 811)
    ("Department of Housing and Urban Development", 206),  # Other Assisted Housing Programs (Section 236, rent supplement)
    ("Department of Agriculture", 137),
    ("Department of Agriculture", 2002),
}


def load_housing_604_data():
    """
    Rental assistance outlays ($M) by year, summed from the account-level
    rows of the OMB Public Budget Database (outlays_fy*.xlsx), Subfunction
    604. Only the accounts in RENTAL_ASSISTANCE_ACCOUNTS are counted.
    OMB values are $thousands; converted to $millions here.
    Returns {year: rental_assistance_millions}.
    """
    if not os.path.exists(omb_outlays_excel):
        print(f"  [WARN] {os.path.basename(omb_outlays_excel)} not found — housing omitted from Col 6.")
        return {}

    df = pd.read_excel(omb_outlays_excel)
    sub604 = df[df["Subfunction Code"] == 604]
    keep = [(agency, int(code)) in RENTAL_ASSISTANCE_ACCOUNTS
            for agency, code in zip(sub604["Agency Name"], sub604["Account Code"])]
    rental = sub604[keep]

    out = {}
    for yr in range(1979, 2023):
        col = str(yr)
        if col in rental.columns:
            values = pd.to_numeric(rental[col].astype(str).str.replace(",", ""), errors="coerce")
            out[yr] = round(values.fillna(0).sum() / 1000.0)
    return out


def load_arrears_relief_data():
    """
    Emergency Rental Assistance and Homeowner Assistance Fund payments for
    rent, mortgage, and utility ARREARS ($M). BEA records these as capital
    transfers to persons in 2021Q1 (Table 5.11 footnote 8), so they are not
    in Table 3.12. Current-rent ERA payments are already in Table 3.12.

    Line 14 is otherwise mostly payments that amortize government employee
    health fund liabilities, which are not transfers to households. So only
    the 2021Q1 jump is counted: (2021Q1 - 2020Q4) at annual rates, / 4.
    Returns {2021: arrears_millions}.
    """
    df = pd.read_csv(bea_capital_transfers_csv)
    df["Value"] = pd.to_numeric(df["Value"].astype(str).str.replace(",", ""), errors="coerce")
    q = df.set_index("Period")["Value"]
    arrears = (q["2021Q1"] - q["2020Q4"]) / 4.0
    return {2021: round(arrears)}


def load_usac_lifeline_data():
    """
    Load USAC Universal Service Fund Lifeline disbursements by calendar year.
    Source: USAC_USF_Disbursements_1998_2022.xlsx
    Returns {year: lifeline_disbursements_millions}.

    Coverage is 1998–2022 only. Years outside this range return 0 —
    we don't impute any values. Lifeline launched in 1985 but was negligible
    before the late 1990s, and no confirmed annual totals exist for 1985–1997.

    Only the Lifeline program is included. E-Rate, High Cost, and Rural Health
    Care are not income-conditioned household transfers.

    BEA excludes Lifeline from 3.12 because it treats the Universal Service
    Fund as part of the business sector, outside government. This workflow includes it as a transfer because
    it is income-conditioned and ultimately benefits low-income households.
    """
    if not os.path.exists(usac_lifeline_excel):
        print(f"  [WARN] {os.path.basename(usac_lifeline_excel)} not found — Lifeline omitted from Col 6.")
        return {}

    raw = pd.read_excel(usac_lifeline_excel, sheet_name=0, header=None)

    # Find the header row by looking for "year" in any cell
    header_row = None
    for row_idx, row_data in raw.iterrows():
        if any(str(v).strip().lower() == "year" for v in row_data):
            header_row = row_idx
            break

    if header_row is None:
        print("  [WARN] Could not find header row in USAC xlsx — Lifeline omitted.")
        return {}

    df = pd.read_excel(usac_lifeline_excel, sheet_name=0, header=header_row)
    df.columns = [str(c).strip() for c in df.columns]

    year_col     = next((c for c in df.columns if c.lower() == "year"), None)
    lifeline_col = next((c for c in df.columns if "lifeline" in c.lower()), None)

    if not year_col or not lifeline_col:
        print(f"  [WARN] Expected 'Year' and 'Lifeline' columns — found: {list(df.columns)}")
        return {}

    df = df[[year_col, lifeline_col]].copy()
    df.columns = ["year", "lifeline_millions"]
    df["year"]             = pd.to_numeric(df["year"], errors="coerce")
    df["lifeline_millions"] = pd.to_numeric(df["lifeline_millions"], errors="coerce")
    df = df.dropna()
    df["year"] = df["year"].astype(int)

    result = dict(zip(df["year"], df["lifeline_millions"]))
    print(f"  USAC Lifeline loaded: {len(result)} years ({min(result)}–{max(result)})")
    return result


def load_cbo_tables():
    """Load CBO Tables 05 and 06, normalize column names, and return both DataFrames."""
    table05 = pd.read_csv(cbo_table05_csv)
    table06 = pd.read_csv(cbo_table06_csv)
    table05.columns = [c.strip().lower().replace(" ", "_") for c in table05.columns]
    table06.columns = [c.strip().lower().replace(" ", "_") for c in table06.columns]

    # Tables 05/06 report AVERAGE dollars per household. CBO quintiles hold equal
    # numbers of people, not households (e.g., 2022: 31.0M households in the
    # lowest quintile vs ~25M in the others). Convert averages to quintile
    # totals (average x number of households, CBO Table 01) so that the shares
    # computed later are each quintile's share of program dollars.
    table01 = pd.read_csv(cbo_table01_csv)
    table01.columns = [c.strip().lower().replace(" ", "_") for c in table01.columns]
    keys = ["household_type", "income_group", "year"]
    hh = table01[keys + ["num_households"]]
    table05 = table05.merge(hh, on=keys, how="left")
    table06 = table06.merge(hh, on=keys, how="left")
    for t in (table05, table06):
        value_cols = [c for c in t.columns if c not in keys + ["num_households"]]
        t[value_cols] = t[value_cols].multiply(t["num_households"], axis=0)
    return table05, table06


def load_cbo_household_shares():
    """{year: length-5 array} — each CBO quintile's share of households (Table 01)."""
    t01 = pd.read_csv(cbo_table01_csv)
    t01.columns = [c.strip().lower().replace(" ", "_") for c in t01.columns]
    t01 = t01[(t01["household_type"] == "all_households")
              & (t01["income_group"].isin(cbo_to_quintile_name))]
    shares = {}
    for year, g in t01.groupby("year"):
        counts = g.set_index(g["income_group"].map(cbo_to_quintile_name))["num_households"]
        arr = np.array([float(counts[q]) for q in quintile_names])
        shares[int(year)] = arr / arr.sum()
    return shares


def get_cbo_quintile_shares(cbo_df, year, column_name, household_type="all_households"):
    """
    Extract quintile distribution weights from a CBO table for a given year and column.
    Returns a length-5 array of shares that sum to 1.0.
    Falls back to the nearest available year if an exact match isn't found.
    """
    available_years = sorted(cbo_df["year"].unique())
    lookup_year = year if year in available_years else min(available_years, key=lambda y: abs(y - year))

    subset = cbo_df[
        (cbo_df["year"] == lookup_year) &
        (cbo_df["household_type"] == household_type) &
        (cbo_df["income_group"].isin(cbo_to_quintile_name))
    ].copy()

    subset["quintile"] = subset["income_group"].map(cbo_to_quintile_name)
    subset = subset.set_index("quintile")

    raw_shares = np.array(
        [float(subset.loc[q, column_name]) if q in subset.index else 0.0
         for q in quintile_names],
        dtype=float,
    )

    total = raw_shares.sum()
    return raw_shares / total if total > 0 else np.ones(5) / 5.0


def load_cps_oasi_shape(cps_file_path):
    """
    Compute OASI quintile shares from the full CPS extract, ranking households
    by a broad income ranking key that matches build_earned_income_panel.py:

        ranking_income = labor (INCWAGE + INCBUS + INCFARM)
                       + retirement/pension income (INCRETIR)
                       + capital income (INCDIVID + INCINT + INCRENT)

    This broader ranking prevents retirees with $0 wages from being pushed
    entirely to the bottom quintiles, which causes OASDI to be over-concentrated
    at the bottom of the distribution.
    Employer benefit proxy is not available in the CPS extract and is omitted.
    Capital income columns (INCDIVID, INCINT, INCRENT) were added in 1988;
    for earlier survey years they are set to 0 if absent.

    Uses INCSS (Social Security received) as the transfer amount to distribute.
    Falls back to CBO T05 social_security weights if the file isn't present.
    Returns {survey_year: length-5 share array}.
    """
    if not os.path.exists(cps_file_path):
        print(f"  [INFO] {os.path.basename(cps_file_path)} not found — using CBO social_security shape for OASDI.")
        return {}

    print(f"  Loading CPS INCSS distribution from {os.path.basename(cps_file_path)} ...")
    header_cols = pd.read_csv(cps_file_path, nrows=0).columns.tolist()
    weight_col  = "ASECWTH" if "ASECWTH" in header_cols else "ASECWT"

    # Read additional columns needed for broad ranking income.
    # INCDIVID, INCINT, INCRENT were added in 1988; gracefully request them
    # and fall back to 0 for years/rows where they are absent.
    read_cols = ["YEAR", "RELATE", weight_col, "INCWAGE", "INCBUS", "INCFARM",
                 "INCSS", "INCRETIR", "INCDIVID", "INCINT", "INCRENT"]
    available_cols = [c for c in read_cols if c in header_cols]
    cps = pd.read_csv(
        cps_file_path,
        usecols=available_cols,
    )
    cps.rename(columns={weight_col: "survey_weight"}, inplace=True)

    # Keep only household reference persons (RELATE == 101) to avoid double-counting
    cps = cps[cps["RELATE"] == 101].copy()

    # Coerce all income columns; fill missing columns with 0 for pre-1988 surveys
    for col in ["INCWAGE", "INCBUS", "INCFARM", "INCRETIR", "INCDIVID", "INCINT", "INCRENT"]:
        if col in cps.columns:
            cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0).clip(lower=0)
        else:
            cps[col] = 0

    # Broad ranking income: labor + retirement/pension + capital
    # Matches build_earned_income_panel.py (minus employer benefit proxy, unavailable in CPS)
    cps["ranking_income"] = (
        cps["INCWAGE"] + cps["INCBUS"] + cps["INCFARM"]   # labor income
        + cps["INCRETIR"]                                  # pensions / retirement distributions
        + cps["INCDIVID"] + cps["INCINT"] + cps["INCRENT"] # capital income
    )
    cps["INCSS"] = pd.to_numeric(cps["INCSS"], errors="coerce").fillna(0).clip(lower=0)

    oasi_shapes_by_year = {}
    for survey_year, year_group in cps.groupby("YEAR"):
        year_group = year_group.dropna(subset=["survey_weight"]).sort_values("ranking_income")
        weights     = year_group["survey_weight"].values.astype(float)
        cum_weights = np.cumsum(weights) / weights.sum()

        # Cut points at the 20th, 40th, 60th, and 80th percentiles
        cut_points = [0] + [np.searchsorted(cum_weights, pct, "left")
                            for pct in [0.20, 0.40, 0.60, 0.80]] + [len(year_group)]

        ss_received = year_group["INCSS"].values
        quintile_totals = np.array(
            [(ss_received[int(cut_points[i]):int(cut_points[i+1])]
              * weights[int(cut_points[i]):int(cut_points[i+1])]).sum()
             for i in range(5)],
            dtype=float,
        )

        total_ss = quintile_totals.sum()
        oasi_shapes_by_year[int(survey_year)] = (
            quintile_totals / total_ss if total_ss > 0 else np.ones(5) / 5.0
        )

    print(f"  CPS OASI shapes built for {len(oasi_shapes_by_year)} years.")
    return oasi_shapes_by_year


# ---------------------------------------------------------------------------
# Core computation
# ---------------------------------------------------------------------------

def distribute_to_quintiles(national_total_millions, quintile_shares, households_per_quintile):
    """
    Distribute a national program total ($M) across quintiles using the given
    share weights. Returns per-household dollar amounts (rounded to nearest $).
    """
    return np.round(
        (national_total_millions * 1_000_000.0 * quintile_shares) / households_per_quintile
    ).astype(int)


def build_results_panel(
    oasi_payments, di_payments, get_bea,
    nslp_data, housing_604_data, lifeline_data,
    cbo_t05, cbo_t06, cps_oasi_shapes, medicare_premium_data,
    arrears_data, child_nutrition_data, use_cps_oasi_shape=False
):
    """
    Main loop: for each income year, compute transfer per-HH by program and
    quintile, then assemble into a long-format panel DataFrame.
    """
    all_rows = []

    for year in years_to_run:
        num_households = total_households_by_year[year]
        if year not in cbo_household_shares:
            raise SystemExit(f"ERROR: no CBO Table 01 household counts for {year}.")
        households_per_quintile = num_households * 1000 * cbo_household_shares[year]

        # --- Cols 1 and 3: OASI and SSDI — BEA L5 split by SSA shares ($M) ---
        # BEA L5 is OASDI benefits to US residents (excludes benefits paid
        # abroad and in the territories). SSA trust fund benefit payments
        # give the OASI vs. DI split.
        oasdi_national = get_bea(5, year)
        ssa_oasi = float(oasi_payments.get(year, 0))
        ssa_di   = float(di_payments.get(year, 0))
        oasi_fraction = ssa_oasi / (ssa_oasi + ssa_di)
        oasi_national = oasdi_national * oasi_fraction
        ssdi_national = oasdi_national * (1 - oasi_fraction)

        # --- Col 2: Medicare — BEA L6 net of enrollee premiums ($M) ---
        # BEA records Medicare benefits gross and premiums as contributions,
        # so the Part A (voluntary), B, and D premiums are subtracted here.
        medicare_gross    = get_bea(6, year)
        medicare_premiums = medicare_premium_data.get(year, 0.0)
        medicare_net      = max(medicare_gross - medicare_premiums, 0.0)

        # --- Col 4: Medicaid + CHIP — BEA L32 ($M) ---
        # L32 (S&L medical care) is Medicaid (federal + state shares), CHIP,
        # and state general medical aid.
        medicaid_chip_national = get_bea(32, year)

        # --- Col 5: SNAP — BEA L21 only ($M) ---
        # School meals (NSLP + SBP) are tracked separately in Other Federal.
        snap_national = get_bea(21, year)

        # --- Col 6: Other Federal ($M) ---
        # BEA 3.12 lines:
        #   L7  = Unemployment insurance   L12 = Railroad retirement
        #   L13 = PBGC pension insurance   L14 = Veterans life insurance
        #   L15 = Federal workers comp     L16 = TRICARE / military medical
        #   L17 = Veterans benefits         L22 = Black lung
        #   L23 = SSI
        #   L25 = Refundable tax credits: left out. CBO income tax (Table 7)
        #         already nets the full credits, so adding L25 double counts.
        #   L26 = Other (nonprofits, disaster relief, COBRA, ACA cost-sharing)
        bea_other_lines = sum(get_bea(ln, year) for ln in [7,12,13,14,15,16,17,22,23,26])

        # Rental assistance (vouchers, project-based Section 8, public housing,
        # Section 202/811/236 housing, USDA rental aid)
        # from OMB account-level outlays. BEA records these as housing
        # subsidies (Table 3.13), not social benefits, so they are added here.
        housing_transfer = housing_604_data.get(year, 0.0)

        # USAC Lifeline: 1998–2022; zero outside that range (no imputation).
        # Not in BEA Table 3.12 (BEA puts the Universal Service Fund in the
        # business sector).
        lifeline_national = lifeline_data.get(year, 0.0)

        # School meals (NSLP + SBP): USDA federal cost. Not a BEA social benefit.
        nslp_national = nslp_data.get(year, 0)

        # CACFP + Summer Food (v11): same treatment as school meals.
        child_nutrition_national = child_nutrition_data.get(year, 0.0)

        # ERA + Homeowner Assistance arrears relief (2021 only), BEA Table 5.11.
        arrears_national = arrears_data.get(year, 0.0)

        other_federal_national = (
            bea_other_lines + housing_transfer + lifeline_national + nslp_national
            + child_nutrition_national + arrears_national
        )

        # --- Col 7: State & Local — BEA 3.12 formula ($M) ---
        # BEA 3.12 structure:
        #   L27 = S&L total social benefits (contains L28, L31, L40, L41, L42)
        #   L31 = Public assistance (contains L32 through L39)
        #   L32 = Medical care (state Medicaid + state CHIP = $585B in 2017)
        #
        # FIX: The previous formula (L27 - L32) + L40 + L41 + L42 DOUBLE-COUNTS
        # L40, L41, L42 because those lines are already sub-components of L27.
        # The correct formula is simply: L27 - L32.
        #   - L32 (all S&L medical care) is subtracted because Col 4 uses it.
        #   - TANF/AFDC (L35), LIHEAP (L38), WIC and foster care (L39) stay
        #     in this column; they are not added anywhere else.
        #   - L40 (education transfers), L41 (employment & training), L42 (other)
        #     are NOT added separately — they are already inside L27.
        state_local_national = max(0.0, get_bea(27, year) - get_bea(32, year))

        # --- Distribution weights ---
        # OASI: use CPS earned-income shape when available; otherwise fall back to CBO Table 05
        # OASI quintile shape: use CBO Table 05 social_security column.
        # We previously tried building this from CPS microdata (ranking by
        # earned+pension+capital income), but the CPS sample currently in
        # workspace (cps_00015.csv) is too small for stable per-quintile
        # estimates and produced spurious distributions. CBO T05 publishes
        # the per-HH social_security amount by quintile directly, smoothed
        # across hundreds of thousands of underlying records, so it's the
        # right anchor here. (Pass --use-cps to override and use CPS shape.)
        if use_cps_oasi_shape and year in cps_oasi_shapes:
            oasi_shares = cps_oasi_shapes[year]
        else:
            oasi_shares = get_cbo_quintile_shares(cbo_t05, year, "social_security")
        medicare_shares  = get_cbo_quintile_shares(cbo_t05, year, "medicare")
        medicaid_shares  = get_cbo_quintile_shares(cbo_t06, year, "medicaid_and_chip")
        snap_shares      = get_cbo_quintile_shares(cbo_t06, year, "snap")
        means_tested_shares = get_cbo_quintile_shares(cbo_t06, year, "means_tested_transfers")
        # SSDI is social insurance, not means-tested. CBO's social_security column
        # (Table 05) includes both OASI and DI benefits, so use it for SSDI.
        ssdi_shares      = get_cbo_quintile_shares(cbo_t05, year, "social_security")

        # --- Distribute national totals to per-HH quintile amounts ---
        per_hh_oasi     = distribute_to_quintiles(oasi_national,          oasi_shares,         households_per_quintile)
        per_hh_ssdi     = distribute_to_quintiles(ssdi_national,          ssdi_shares,         households_per_quintile)
        per_hh_medicare = distribute_to_quintiles(medicare_net,           medicare_shares,     households_per_quintile)
        per_hh_medicaid = distribute_to_quintiles(medicaid_chip_national, medicaid_shares,     households_per_quintile)
        per_hh_snap     = distribute_to_quintiles(snap_national,          snap_shares,         households_per_quintile)
        # Split other_federal_national into sub-buckets and apply the correct CBO shape
        # for each sub-program.  UI is NOT bottom-concentrated (CBO Table 05 shows it
        # peaks in the second quintile); routing all of other_federal through
        # means_tested_shares would over-weight the bottom two quintiles.
        ui_shares = get_cbo_quintile_shares(cbo_t05, year, "unemployment_insurance")
        # Fall back to social_insurance_benefits if unemployment_insurance not found
        if ui_shares.sum() == 0 or np.all(ui_shares == ui_shares[0]):
            ui_shares = get_cbo_quintile_shares(cbo_t05, year, "social_insurance_benefits")
        si_shares  = get_cbo_quintile_shares(cbo_t05, year, "social_insurance_benefits")
        ssi_shares = get_cbo_quintile_shares(cbo_t06, year, "ssi")
        mt_shares  = means_tested_shares  # already computed above

        # Decompose other_federal_national into individual program buckets ($M)
        ui_natl          = get_bea(7,  year)                              # L7  = Unemployment insurance
        veterans_natl    = get_bea(17, year) + get_bea(14, year)         # L17 = Vet benefits + L14 = Vet life ins
        ssi_natl         = get_bea(23, year)                             # L23 = Supplemental Security Income
        tricare_natl     = get_bea(16, year)                             # L16 = Military medical (TRICARE/CHAMPVA)
        fed_workers_natl = get_bea(15, year)                             # L15 = Federal workers comp
        # L12 railroad retirement + L13 PBGC + L22 black lung: earned pensions
        # and disability insurance, not income-tested.
        pensions_natl    = get_bea(12, year) + get_bea(13, year) + get_bea(22, year)
        other_misc_natl  = max(0.0,
            other_federal_national
            - ui_natl - veterans_natl - ssi_natl
            - tricare_natl - fed_workers_natl - pensions_natl
        )

        # Distribute each sub-bucket with its appropriate shape
        per_hh_ui      = distribute_to_quintiles(ui_natl,          ui_shares,  households_per_quintile)  # UI peaks in Q2
        per_hh_vet     = distribute_to_quintiles(veterans_natl,    si_shares,  households_per_quintile)  # vets are mid-dist
        per_hh_ssi     = distribute_to_quintiles(ssi_natl,         ssi_shares, households_per_quintile)  # SSI is bottom-heavy
        per_hh_tricare = distribute_to_quintiles(tricare_natl,     si_shares,  households_per_quintile)  # employment-based
        per_hh_fedwc   = distribute_to_quintiles(fed_workers_natl, si_shares,  households_per_quintile)  # employment-based
        per_hh_pension = distribute_to_quintiles(pensions_natl,    si_shares,  households_per_quintile)  # earned pensions / disability
        per_hh_misc    = distribute_to_quintiles(other_misc_natl,  mt_shares,  households_per_quintile)  # remainder

        per_hh_other = (per_hh_ui + per_hh_vet + per_hh_ssi + per_hh_tricare
                        + per_hh_fedwc + per_hh_pension + per_hh_misc)
        per_hh_sl       = distribute_to_quintiles(state_local_national,   means_tested_shares, households_per_quintile)

        # Build one row per quintile, plus an average row
        year_quintile_rows = []
        for i, quintile_name in enumerate(quintile_names):
            total_federal = int(
                per_hh_oasi[i] + per_hh_ssdi[i] + per_hh_medicare[i]
                + per_hh_medicaid[i] + per_hh_snap[i] + per_hh_other[i]
            )
            total_govt = total_federal + int(per_hh_sl[i])

            year_quintile_rows.append(dict(
                income_year       = year,
                quintile          = quintile_name,
                num_households    = num_households,
                hh_per_quintile   = int(households_per_quintile[i]),
                total_govt        = total_govt,
                total_fed         = total_federal,
                oasdi             = int(per_hh_oasi[i]),
                ssdi              = int(per_hh_ssdi[i]),
                medicare          = int(per_hh_medicare[i]),
                medicaid_chip     = int(per_hh_medicaid[i]),
                snap              = int(per_hh_snap[i]),
                other_fed         = int(per_hh_other[i]),
                state_local       = int(per_hh_sl[i]),
                oasi_shape_source = "CPS_earned_income" if (use_cps_oasi_shape and year in cps_oasi_shapes) else "CBO_T05_social_security",
            ))

        all_rows.extend(year_quintile_rows)

        # Append an average row (weighted by households in each quintile)
        average_row = dict(
            income_year       = year,
            quintile          = "average",
            num_households    = num_households,
            hh_per_quintile   = int(households_per_quintile.mean()),
            oasi_shape_source = "",
        )
        for col in ["total_govt", "total_fed", "oasdi", "ssdi", "medicare",
                    "medicaid_chip", "snap", "other_fed", "state_local"]:
            average_row[col] = round(sum(r[col] * h for r, h in zip(year_quintile_rows, households_per_quintile))
                                     / households_per_quintile.sum())

        all_rows.append(average_row)

    return pd.DataFrame(all_rows)



# ---------------------------------------------------------------------------
# Quick summary
# ---------------------------------------------------------------------------

def print_summary_snapshot(results_panel):
    """Print a compact 2017 snapshot for a quick reasonableness check."""
    df_2017 = results_panel[results_panel["income_year"] == 2017].copy()
    if df_2017.empty:
        print("No 2017 rows available for snapshot check.")
        return

    print("=" * 100)
    print("2017 reasonableness check ($/household)")
    print(df_2017[[
        "quintile", "total_govt", "total_fed", "oasdi", "ssdi", "medicare",
        "medicaid_chip", "snap", "other_fed", "state_local"
    ]].to_string(index=False))
    print("=" * 100)



# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Loading transfer data sources...")
    oasi_payments, di_payments = load_trust_fund_data()
    get_bea           = load_bea_lookup()
    nslp_data         = load_nslp_data()
    housing_604_data  = load_housing_604_data()
    lifeline_data     = load_usac_lifeline_data()
    cbo_t05, cbo_t06  = load_cbo_tables()
    cbo_household_shares = load_cbo_household_shares()
    cps_oasi_shapes   = load_cps_oasi_shape(cps_extract_csv)
    medicare_premium_data = load_medicare_premiums()
    arrears_data      = load_arrears_relief_data()
    child_nutrition_data = load_other_child_nutrition()


    print("\nBuilding transfer panel...")
    results_panel = build_results_panel(
        oasi_payments, di_payments, get_bea,
        nslp_data, housing_604_data, lifeline_data,
        cbo_t05, cbo_t06, cps_oasi_shapes, medicare_premium_data,
        arrears_data, child_nutrition_data,
    )

    results_panel.to_csv(output_csv, index=False)
    print(f"Saved panel to {output_csv} (shape: {results_panel.shape})")

    print()
    print_summary_snapshot(results_panel)

    print()
    print("2017 snapshot ($/household):")
    print("-" * 95)
    display_cols = ["quintile", "total_govt", "total_fed", "oasdi", "ssdi", "medicare",
                    "medicaid_chip", "snap", "other_fed", "state_local"]
    print(results_panel[results_panel["income_year"] == 2017][display_cols].to_string(index=False))
