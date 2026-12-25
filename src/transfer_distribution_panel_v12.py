"""
transfer_distribution_panel_v12.py
==================================

Average government transfers per household by quintile, 1979-2022.

Output columns (dollars per household, current dollars):

    oasi           old-age and survivors Social Security
    ssdi           Social Security Disability Insurance
    medicare       Medicare, net of the premiums enrollees pay
    medicaid_chip  Medicaid + CHIP
    snap           food stamps
    other_fed      unemployment insurance, SSI, veterans, housing aid,
                   school meals, Lifeline and other federal benefits
    state_local    state and local benefits other than Medicaid (TANF,
                   LIHEAP, WIC, foster care, general assistance ...)
    total_fed      sum of the six federal columns
    total_govt     total_fed + state_local

Where the national totals come from
-----------------------------------
Every program that BEA records as a government social benefit to persons
comes from BEA NIPA Table 3.12.  Other sources are used only for:
  (a) transfers BEA does not record as social benefits: rental assistance,
      public housing and elderly/disabled housing (OMB outlays), school
      meals, child care meals and summer meals (USDA), Lifeline (USAC), and
      2021 rent/mortgage arrears relief (BEA Table 5.11);
  (b) the split of Social Security into OASI and DI (SSA trust funds);
  (c) Medicare premiums paid by enrollees (Medicare Trustees).

Not counted: in-kind services (Head Start, child care, TANF services),
VA-run medical care, student loan relief, FEMA housing aid, and the
Emergency Broadband / Affordable Connectivity programs.  Pandemic EBT is
already inside BEA's SNAP line.

Refundable tax credits (BEA line 25: EITC, child credit, ACA premium
credits, 2008 stimulus, 2020-21 recovery rebates) are left out here.  CBO's
individual income tax already subtracts them, so they are counted once, as
lower federal taxes, in tax_distribution_panel.

How totals are split across quintiles
-------------------------------------
quintile share of a program = (CBO average per household x CBO households
in the quintile) / the same summed over the five quintiles.  CBO Tables 5
and 6 give the averages and CBO Table 1 the household counts; households
are ranked by market income.

    per household = national total x quintile share / quintile households

Households per quintile come from CBO Table 1.  CBO quintiles hold equal
numbers of people, so the bottom quintile has more households than the top.

Timing: USDA and OMB figures are for fiscal years and are used as if they
were calendar years.

v12 changes (vs v11)
--------------------
1. Households per quintile now come straight from CBO Table 1.  The
   hand-typed Census HH-1 totals had three wrong years (1996, 2008, 2018
   repeated a neighbouring year).
2. Summer Food costs for 1997 and 2002 were read as zero because USDA
   prints those years with a footnote mark ("1997 4]").  Fixed.
3. The script stops if a source is missing a year or a number, instead of
   using zero, the nearest year, or equal shares.
4. Removed the unused CPS-based Social Security option and other dead code.
5. Column oasdi renamed oasi (it holds OASI only).  Dropped num_households
   and oasi_shape_source.

Output: output/transfer_distribution_panel.csv
"""

import os
import re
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


def need(table, year, what):
    """table[year], or stop with a clear message.  No silent zeros."""
    if year not in table or pd.isna(table[year]):
        raise SystemExit(f"ERROR: {what} has no value for {year}.")
    return float(table[year])


YEARS     = range(1979, 2023)
QUINTILES = ["bottom", "second", "middle", "fourth", "top"]

CBO_GROUPS = ["lowest_quintile", "second_quintile", "middle_quintile",
              "fourth_quintile", "highest_quintile"]


# ----------------------------------------------------------------------------
# BEA NIPA Table 3.12, Government Social Benefits ($ millions)
# ----------------------------------------------------------------------------
# Lines used:
#    5  Social Security (US residents)      6  Medicare (gross)
#    7  Unemployment insurance             12  Railroad retirement
#   13  Pension Benefit Guaranty Corp.     14  Veterans life insurance
#   15  Federal workers' compensation      16  Military medical insurance
#   17  Veterans benefits                  21  SNAP
#   22  Black lung                         23  SSI
#   26  Other federal benefits (student aid, payments to nonprofits that
#       serve households, disaster relief, COBRA and ACA cost sharing)
#   27  State and local social benefits, total
#   32  State and local medical care (Medicaid + CHIP + state medical aid)
# Line 25 (refundable tax credits, which is also where BEA puts the 2020-21
# recovery rebates) is not used; see the note at the top.
# Lines 35, 38 and 39 (family assistance, energy assistance, other public
# assistance) are inside line 27 and are not added again.
# In the file, row 5 holds the years and column 0 holds the line numbers.

bea_raw   = pd.read_excel(find_file("Table-1.xlsx"), header=None)
bea_years = pd.to_numeric(bea_raw.iloc[5, :], errors="coerce")
bea_lines = pd.to_numeric(bea_raw.iloc[:, 0], errors="coerce")
bea_col   = {int(y): c for c, y in bea_years.items() if pd.notna(y)}
bea_row   = {int(n): r for r, n in bea_lines.items() if pd.notna(n) and r >= 7}


def bea(line, year):
    """BEA Table 3.12 value in $ millions.  Stops if it is missing."""
    value = pd.to_numeric(bea_raw.iloc[bea_row[line], bea_col[year]], errors="coerce")
    if pd.isna(value):
        raise SystemExit(f"ERROR: BEA Table 3.12 line {line} is blank for {year}.")
    return float(value)


# ----------------------------------------------------------------------------
# Social Security: OASI and DI benefit payments (SSA trust funds, $ millions)
# ----------------------------------------------------------------------------
# Used only to split BEA line 5 between old-age/survivors and disability.

oasi_paid = pd.read_csv(find_file("OASI_Trust_Fund_Cost_*.csv")).set_index("Year")["Benefit_Payments"]
di_paid   = pd.read_csv(find_file("DI_Trust_Fund_Cost_*.csv")).set_index("Year")["Benefit_Payments"]


# ----------------------------------------------------------------------------
# Medicare premiums paid by enrollees ($ millions, calendar years)
# ----------------------------------------------------------------------------
# BEA line 6 is gross Medicare spending.  Enrollees pay part of it themselves
# through Part A (voluntary enrollees), Part B and Part D premiums, so those
# are subtracted.  Deductibles and coinsurance are not subtracted: line 6
# only counts what the program pays.
# Source: 2025 Medicare Trustees Report, Expanded and Supplementary Tables,
# "Operations of the HI Trust Fund" (column 5), "Operations of the Part B
# Account" and "Operations of the Part D Account" (column 1).
# https://www.cms.gov/files/zip/2025-expanded-and-supplementary-tables-and-figures.zip

def read_premiums(pattern, column):
    """{year: premiums in $ millions}.  Each year's first row is the
    historical one; later rows for the same year are projections."""
    raw = pd.read_excel(find_file(pattern), sheet_name=0, header=None)
    out = {}
    for year, value in zip(pd.to_numeric(raw.iloc[:, 0], errors="coerce"),
                           pd.to_numeric(raw.iloc[:, column], errors="coerce")):
        if pd.notna(year) and 1966 <= year <= 2024 and int(year) not in out:
            out[int(year)] = value
    return out


premiums_a = read_premiums("Operations of the Hospital Insurance (HI) Trust Fund*.xlsx", 5)
premiums_b = read_premiums("Operations of the Part B Account*.xlsx", 1)
premiums_d = read_premiums("Operations of the Part D Account*.xlsx", 1)   # starts 2006


# ----------------------------------------------------------------------------
# Housing assistance (OMB Public Budget Database, outlays, $ thousands)
# ----------------------------------------------------------------------------
# BEA records these as housing subsidies (Table 3.13), not social benefits,
# so they are not in Table 3.12.  All are in budget subfunction 604.  HUD
# reorganized its accounts over time, so several codes are needed.
# Not included: Treasury Emergency Rental Assistance (current rent is in
# BEA Table 3.12; back rent is the arrears item below), CDBG, HOME,
# homeless grants and administrative accounts.

HUD  = "Department of Housing and Urban Development"
USDA = "Department of Agriculture"

HOUSING_ACCOUNTS = {
    (HUD, 164),    # Annual contributions for assisted housing (Section 8, to 1999)
    (HUD, 319),    # Housing Certificate Fund (Section 8, 1997-2005)
    (HUD, 302),    # Tenant-based rental assistance (vouchers, 2005 on)
    (HUD, 303),    # Project-based rental assistance (2005 on)
    (HUD, 195),    # Section 8 moderate rehabilitation
    (HUD, 163),    # Public Housing Operating Fund
    (HUD, 304),    # Public Housing Capital Fund (1998 on)
    (HUD, 481),    # Public Housing Fund (2021 on; merges 163 and 304)
    (HUD, 218),    # HOPE VI
    (HUD, 320),    # Housing for the Elderly (Section 202)
    (HUD, 237),    # Housing for Persons with Disabilities (Section 811)
    (HUD, 206),    # Other assisted housing (Section 236, rent supplement)
    (USDA, 137),   # Rural rental assistance
    (USDA, 2002),  # Rural housing vouchers
}

omb = pd.read_excel(find_file("outlays_fy*.xlsx"))
omb = omb[omb["Subfunction Code"] == 604]
omb = omb[[(agency, int(code)) in HOUSING_ACCOUNTS
           for agency, code in zip(omb["Agency Name"], omb["Account Code"])]]

housing = {}   # {year: $ millions}
for year in YEARS:
    if str(year) not in omb.columns:
        raise SystemExit(f"ERROR: OMB outlays file has no column for {year}.")
    # a blank cell means the account had no outlays that year
    values = pd.to_numeric(omb[str(year)].astype(str).str.replace(",", ""), errors="coerce")
    housing[year] = values.fillna(0).sum() / 1000.0


# ----------------------------------------------------------------------------
# School meals, child care meals and summer meals (USDA, $ millions)
# ----------------------------------------------------------------------------
# BEA records these as grants to states, not social benefits.
# cncost.xlsx   school lunch + school breakfast + special milk
# ccsummar.xlsx Child and Adult Care Food Program
# sfsummar.xlsx Summer Food Service Program
# In each file column 0 is the fiscal year and the last column is total
# federal cost.  USDA prints some years with a footnote mark ("1997 4]"),
# so the year is read from the first four characters.

def read_usda_cost(pattern):
    raw = pd.read_excel(find_file(pattern), sheet_name=0, header=None)
    out = {}
    for label, value in zip(raw.iloc[:, 0], pd.to_numeric(raw.iloc[:, -1], errors="coerce")):
        match = re.match(r"\s*(19|20)\d\d\b", str(label))
        if match and pd.notna(value):
            out[int(match.group())] = float(value)
    return out


school_meals = read_usda_cost("cncost.xlsx")
care_meals   = read_usda_cost("ccsummar.xlsx")
summer_meals = read_usda_cost("sfsummar.xlsx")


# ----------------------------------------------------------------------------
# Lifeline phone/internet discounts (USAC, $ millions, 1998-2022)
# ----------------------------------------------------------------------------
# BEA treats the Universal Service Fund as part of the business sector, so
# Lifeline is not in Table 3.12.  No annual totals exist before 1998 and the
# program was small, so earlier years are zero.  High Cost, E-Rate and Rural
# Health Care are not paid to households and are not used.

usac = pd.read_excel(find_file("USAC_USF_Disbursements*.xlsx"), sheet_name=0, header=None)
usac_header = next(i for i, row in usac.iterrows()
                   if any(str(v).strip().lower() == "year" for v in row))
usac.columns = [str(c).strip() for c in usac.iloc[usac_header]]
usac = usac.iloc[usac_header + 1:]
usac_year = pd.to_numeric(usac["Year"], errors="coerce")
lifeline  = dict(zip(usac_year[usac_year.notna()].astype(int),
                     pd.to_numeric(usac.loc[usac_year.notna(), "Lifeline ($M)"], errors="coerce")))


# ----------------------------------------------------------------------------
# 2021 rent, mortgage and utility arrears relief (BEA Table 5.11, $ millions)
# ----------------------------------------------------------------------------
# Emergency Rental Assistance and Homeowner Assistance Fund payments for
# back rent, mortgages and utilities.  BEA records them as capital transfers
# to persons in 2021Q1 (Table 5.11 footnote 8), so they are not in Table
# 3.12.  The rest of that line is mostly government employee health fund
# payments, which are not household transfers, so only the 2021Q1 jump is
# counted: (2021Q1 - 2020Q4) at annual rates, divided by 4.
# Series W027RC, from https://apps.bea.gov/national/Release/TXT/NipaDataQ.txt

w027 = pd.read_csv(find_file("NipaDataQ_W027RC*.csv"))
w027 = pd.to_numeric(w027.set_index("Period")["Value"].astype(str).str.replace(",", ""))
arrears_2021 = (w027["2021Q1"] - w027["2020Q4"]) / 4.0


# ----------------------------------------------------------------------------
# CBO tables: household counts and quintile shares
# ----------------------------------------------------------------------------

def read_cbo(table_number):
    path = find_file(f"households_ranked_by_market_inc_table_{table_number:02d}_*_1979_*.csv")
    df = pd.read_csv(path)
    df = df[(df["household_type"] == "all_households") & (df["income_group"].isin(CBO_GROUPS))]
    return df.set_index(["year", "income_group"])


cbo_t01 = read_cbo(1)   # num_households, millions
cbo_t05 = read_cbo(5)   # social insurance, average $ per household
cbo_t06 = read_cbo(6)   # means-tested transfers, average $ per household


def quintile_shares(table, year, column):
    """Each quintile's share of a program's dollars (five numbers, sum 1)."""
    dollars = np.array([table.loc[(year, g), column] * cbo_t01.loc[(year, g), "num_households"]
                        for g in CBO_GROUPS], dtype=float)
    if np.isnan(dollars).any() or dollars.sum() <= 0:
        raise SystemExit(f"ERROR: CBO column '{column}' unusable for {year}.")
    return dollars / dollars.sum()


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

DOLLAR_COLS = ["total_govt", "total_fed", "oasi", "ssdi", "medicare",
               "medicaid_chip", "snap", "other_fed", "state_local"]

rows = []

for year in YEARS:
    households = np.array([cbo_t01.loc[(year, g), "num_households"] for g in CBO_GROUPS]) * 1e6

    def per_household(total_millions, shares):
        return np.round(total_millions * 1e6 * shares / households).astype(int)

    # Quintile shares
    social_security = quintile_shares(cbo_t05, year, "social_security")     # OASI and DI together
    medicare_share  = quintile_shares(cbo_t05, year, "medicare")
    ui_share        = quintile_shares(cbo_t05, year, "unemployment_insurance")
    social_ins      = quintile_shares(cbo_t05, year, "social_insurance_benefits")
    medicaid_share  = quintile_shares(cbo_t06, year, "medicaid_and_chip")
    snap_share      = quintile_shares(cbo_t06, year, "snap")
    ssi_share       = quintile_shares(cbo_t06, year, "ssi")
    means_tested    = quintile_shares(cbo_t06, year, "means_tested_transfers")

    # National totals ($ millions)
    oasi_fraction = need(oasi_paid, year, "OASI benefits") / (
        need(oasi_paid, year, "OASI benefits") + need(di_paid, year, "DI benefits"))
    oasi = bea(5, year) * oasi_fraction
    ssdi = bea(5, year) * (1 - oasi_fraction)

    premiums = need(premiums_a, year, "Part A premiums") + need(premiums_b, year, "Part B premiums")
    if year >= 2006:
        premiums += need(premiums_d, year, "Part D premiums")
    medicare = bea(6, year) - premiums

    medicaid = bea(32, year)
    snap     = bea(21, year)

    unemployment = bea(7, year)
    ssi          = bea(23, year)
    # Earnings-based or service-based benefits: veterans (17, 14), military
    # medical (16), federal workers' comp (15), railroad retirement (12),
    # PBGC (13), black lung (22).  Split like social insurance.
    work_based = sum(bea(line, year) for line in [12, 13, 14, 15, 16, 17, 22])
    # Everything else is split like means-tested transfers.
    low_income = (bea(26, year)
                  + housing[year]
                  + need(school_meals, year, "USDA school meals")
                  + need(care_meals, year, "USDA child and adult care meals")
                  + need(summer_meals, year, "USDA summer meals")
                  + (need(lifeline, year, "USAC Lifeline") if year >= 1998 else 0.0)
                  + (arrears_2021 if year == 2021 else 0.0))

    # State and local benefits other than medical care.  Line 32 is taken
    # out because it is the medicaid_chip column.
    state_local = bea(27, year) - bea(32, year)

    for name, value in [("Medicare net of premiums", medicare), ("state and local", state_local)]:
        if value < 0:
            raise SystemExit(f"ERROR: {name} is negative in {year}.")

    # Dollars per household
    hh_oasi     = per_household(oasi,     social_security)
    hh_ssdi     = per_household(ssdi,     social_security)
    hh_medicare = per_household(medicare, medicare_share)
    hh_medicaid = per_household(medicaid, medicaid_share)
    hh_snap     = per_household(snap,     snap_share)
    hh_other    = (per_household(unemployment, ui_share)
                   + per_household(ssi,        ssi_share)
                   + per_household(work_based, social_ins)
                   + per_household(low_income, means_tested))
    hh_state    = per_household(state_local, means_tested)

    year_rows = []
    for i, quintile in enumerate(QUINTILES):
        total_fed = int(hh_oasi[i] + hh_ssdi[i] + hh_medicare[i]
                        + hh_medicaid[i] + hh_snap[i] + hh_other[i])
        year_rows.append({
            "income_year":     year,
            "quintile":        quintile,
            "hh_per_quintile": int(round(households[i])),
            "total_govt":      total_fed + int(hh_state[i]),
            "total_fed":       total_fed,
            "oasi":            int(hh_oasi[i]),
            "ssdi":            int(hh_ssdi[i]),
            "medicare":        int(hh_medicare[i]),
            "medicaid_chip":   int(hh_medicaid[i]),
            "snap":            int(hh_snap[i]),
            "other_fed":       int(hh_other[i]),
            "state_local":     int(hh_state[i]),
        })

    # Average over all households (each quintile weighted by its households)
    average = {"income_year": year, "quintile": "average",
               "hh_per_quintile": int(round(households.mean()))}
    for col in DOLLAR_COLS:
        average[col] = round(sum(r[col] * h for r, h in zip(year_rows, households))
                             / households.sum())

    rows.extend(year_rows)
    rows.append(average)


panel = pd.DataFrame(rows)
output_csv = os.path.join(OUTPUT_DIR, "transfer_distribution_panel.csv")
panel.to_csv(output_csv, index=False)
print(f"Saved {len(panel)} rows to {output_csv}")

print("\n2022, dollars per household:")
print(panel[panel["income_year"] == 2022][["quintile"] + DOLLAR_COLS].to_string(index=False))
