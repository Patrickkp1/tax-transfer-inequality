"""
transfer_distribution_panel_v16.py
==================================

Average government transfers per household by quintile, 1979-2022.

Output columns (dollars per household, current dollars):

    oasi           old-age and survivors Social Security
    ssdi           Social Security Disability Insurance
    medicare       Medicare, net of the premiums enrollees pay
    medicaid_chip  Medicaid + CHIP
    snap           food stamps
    student_loans  federal student loan subsidy (see below)
    other_fed      unemployment insurance, SSI, veterans, housing aid,
                   school meals, Lifeline, donated food, flood insurance,
                   loans other than student loans and other federal
                   benefits
    state_local    state and local benefits other than Medicaid (TANF,
                   LIHEAP, WIC, foster care, general assistance ...)
    total_fed      sum of the seven federal columns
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

Not counted: services government provides itself (public schools,
VA-run medical care, Head Start, TANF services) and FEMA trailers and
other direct housing, for which there are no yearly totals.  Pandemic EBT
is already inside BEA's SNAP line.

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

v16 additions
-------------
1. Public transit and passenger rail: the yearly operating loss of
   money-losing government transit, the same idea as flood insurance.
   BEA treats city bus and rail agencies as government enterprises, so
   their losses are not social benefits.  Cost =
     (a) state and local public transit current deficit, BEA NIPA Table
         3.8 line 14 (series L31224, sign flipped).  BEA counts subsidies
         from other governments as enterprise revenue, so this is the loss
         left after federal operating aid; plus
     (b) federal operating subsidies to transit and rail (mainly Amtrak
         and transit operating aid): federal transportation subsidies,
         NIPA Table 3.17 line 92 (G17096), less air carriers (Table 3.13
         line 6, L31207) and maritime (line 5, L31206).  In 2020-21 BEA's
         air carrier line is larger than its transportation line, so for
         those years (b) is OMB account 021-2812 outlays (Transit
         Infrastructure Grants, which carried the CARES, CRRSAA and ARP
         transit relief) plus the 2019 value of (b) for Amtrak and regular
         aid.  In 2022 the two sources agree ($24.6 vs $24.5 billion); plus
     (c) state and local transportation subsidies, Table 3.17 line 102
         (G17102).
   Capital grants are not counted; they pay for assets the government
   keeps.  Split across quintiles by each quintile's spending on
   intracity mass transit fares in the BLS Consumer Expenditure Survey
   (series CXU530311LB0102M-06M, 2010 on; 2010 shares are used for earlier
   years).  CE quintiles have equal numbers of consumer units, so the
   share is each quintile's mean over the sum of the five means.  (a) and
   (c) go in state_local, (b) in other_fed.
   https://apps.bea.gov/national/Release/TXT/NipaDataA.txt
   https://download.bls.gov/pub/time.series/cx/
   Files: data/raw/bea/NipaDataA_transit.csv (the five BEA series, taken
   from NipaDataA.txt) and data/raw/bls_ce/
   cx_530311_intracity_transit_quintiles.csv (taken from cx.data.1.AllData).
2. All v14-v16 additions by year are in output/v16_additions.csv.

v15 additions
-------------
1. Donated food: USDA food distribution programs (TEFAP food bank food,
   Commodity Supplemental Food Program boxes for low-income seniors, food
   on Indian reservations, elderly meal commodities, charitable
   institutions), USDA FNS "Cost of Food Distribution Programs" table,
   fdfoodcosts-sum.xlsx, columns 1-5 (the total column is not used because
   it also has food sent to prisons and VA hospitals).  The figures include
   the federal share of state administrative costs, which cannot be
   separated.  Plus the 2020-21 Farmers to Families Food Box (USDA AMS),
   purchases by round from GAO-21-353, Figure 1: rounds 1-4 (May-Dec 2020)
   $4.09 billion, round 5 (Jan-May 2021) $1.38 billion.  BEA records all of
   this as government purchases of food, not social benefits.  Split like
   means-tested transfers.
   https://www.fns.usda.gov/pd/food-distribution-program-tables
   https://www.gao.gov/assets/gao-21-353.pdf
2. Flood insurance: the National Flood Insurance Program's yearly net
   cost, the same idea as a loan program that loses money.  BEA treats the
   NFIP as a government enterprise, so its losses are not social benefits.
   Net cost = outlays of the National Flood Insurance Fund (OMB 024-4236:
   claims and operating costs less premiums) + the Reserve Fund (024-5701)
   + the policyholder surcharges and investment earnings paid into it
   (024-570110, 024-570120, negative) + interest the NFIP pays the
   Treasury (015-143300, negative, taken out because it is a payment
   between two parts of the government).  Years when premiums exceed
   costs enter with a minus sign.  Only the home part is counted: the net
   cost is multiplied by the residential share of claim dollars by year of
   loss (OpenFEMA FIMA NFIP Redacted Claims v3; occupancy types 1, 2, 3
   and 11-16 are residential, 4, 6 and 17-19 are not).  Split by SCF
   homeowner shares.
   https://www.fema.gov/openfema-data-page/fima-nfip-redacted-claims-v2

v14 additions
-------------
1. Internet discounts: Emergency Broadband Benefit (2021) and Affordable
   Connectivity Program (2022), OMB account 356-1911, Affordable
   Connectivity Fund.  BEA does not record them as social benefits.
   Split like means-tested transfers.
2. FEMA home repair and replacement grants (OpenFEMA, Housing Assistance
   Program Data - Owners, 2002-2022, by year the disaster was declared).
   BEA records disaster damage payments as capital transfers, not social
   benefits.  FEMA rental help and other-needs grants are already in BEA.
   Before 2002 there are no data, so zero.  Split by each quintile's share
   of homeowners in the SCF.
3. Other federal loans to households, valued like student loans
   (current subsidy rate x dollars lent, Federal Credit Supplement,
   FY1992-2022; zero before 1992):
   - USDA Section 502 home loans and Section 504 repair loans (direct
     loans to low-income rural buyers).  Split like means-tested transfers.
   - SBA disaster loans, home part only.  The FCS mixes home and business
     loans, so the cost is scaled by the home share of approved dollars in
     SBA's Disaster Loan Data (FY2000, 2004-2022; 2001-03 interpolated,
     1992-99 use FY2000).  Split by SCF homeowner shares.
   - FHA, VA and USDA mortgage guarantees.  On the official (FCRA) basis
     most recent cohorts make money (fees exceed expected losses), so
     they enter with a minus sign, the same way student loan cohorts
     that make money do; the 2005-2009 cohorts lost money and enter as a
     plus.  Split by each quintile's share of SCF families with a
     mortgage.
4. Set CREDIT_BASIS=fair_value to value every loan program at fair value
   (FCRA rate plus CBO's fair-value gap for the agency, from CBO,
   "Fair-Value Estimates of the Cost of Federal Credit Programs in 2019",
   Table 1: Education 20.3, HUD 6.4, VA 2.1, Agriculture 6.5, SBA 9.7
   percentage points).  That run writes
   output/transfer_distribution_panel_fair_value.csv.  The default run
   (FCRA) writes output/transfer_distribution_panel.csv.
All credit programs are listed by year in output/credit_subsidy.csv.

Student loans (new in v13)
--------------------------
BEA treats student loans as financial transactions and records no subsidy
cost, so the subsidy is added here.  The value for a year is the expected
lifetime cost to the government of the loans made that year:

    cohort subsidy = current reestimated subsidy rate x total disbursements

for Direct Loans (Federal Credit Supplement Table 7) and FFEL guaranteed
loans (Table 8), FY1992-2022, Budget of the U.S. Government FY2027,
https://www.govinfo.gov/content/pkg/BUDGET-2027-FCS/xls/BUDGET-2027-FCS.xlsx
The current reestimated rate is OMB's latest estimate of each cohort's
lifetime cost.  It already includes later policy changes that hit old
loans (2020-23 payment pause, income-driven repayment, PSLF).  The 2022
mass cancellation plan was struck down and is not in the rates.  The
subsidy is FCRA-basis (discounted at Treasury rates); a fair-value
version is in output/student_loan_subsidy.csv as robustness only.
Before credit reform (1979-1991) the cost is the cash outlay of the
guaranteed loan program, OMB account 018-0230 (FFEL liquidating account).
Left out: FFEL loan purchases of 2008-10 (a deal with lenders), TEACH
grants, Perkins and HEAL (small).

Split across quintiles by each quintile's share of education debt in the
Federal Reserve Survey of Consumer Finances (summary extract, EDN_INST,
families grouped by INCCAT; 1989-2022 triennial, linear in between, 1989
shares held for 1979-88).  https://www.federalreserve.gov/econres/scfindex.htm
SCF groups are equal-sized groups of families ranked by total income, not
CBO's market-income quintiles; the difference is ignored.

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

Output: output/transfer_distribution_panel.csv (or _fair_value.csv),
        output/student_loan_subsidy.csv, output/credit_subsidy.csv,
        output/v16_additions.csv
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
    # Stop if the year isn't in the table at all, or it's there but blank (NaN).
    if year not in table or pd.isna(table[year]):
        # The `what` argument tells us which data is missing.
        raise SystemExit(f"ERROR: {what} has no value for {year}.")
    # Otherwise, return the value as a regular number.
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
# Internet discounts: Emergency Broadband Benefit and Affordable
# Connectivity Program (OMB account 356-1911, outlays, $ millions)
# ----------------------------------------------------------------------------
# Paid to internet providers for discounts given to low-income households.
# The Emergency Connectivity Fund (356-1913) goes to schools and libraries
# and is not used.

omb_all = pd.read_excel(find_file("outlays_fy*.xlsx"))
acp_rows = omb_all[(omb_all["Agency Code"] == 356) & (omb_all["Account Code"] == 1911)]
if acp_rows.empty:
    raise SystemExit("ERROR: OMB account 356-1911 not found.")
internet = {}
for year in YEARS:
    values = pd.to_numeric(acp_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce")
    internet[year] = values.fillna(0).sum() / 1000.0


# ----------------------------------------------------------------------------
# FEMA home repair and replacement grants (OpenFEMA, $ millions)
# ----------------------------------------------------------------------------
# HousingAssistanceOwners.csv: one row per disaster and zip code, column
# repairReplaceAmount.  DisasterDeclarationsSummaries.csv gives each
# disaster's declaration date; a disaster is dated by its first
# declaration.  A few rows (about $2 million in total) carry FEMA test or
# administrative numbers with no declaration and are dropped.
# https://www.fema.gov/openfema-data-page/housing-assistance-program-data-owners-v2
# https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2

fema_owners = pd.read_csv(find_file("HousingAssistanceOwners*.csv"))
fema_decl   = pd.read_csv(find_file("DisasterDeclarationsSummaries*.csv"))
declared    = fema_decl.groupby("disasterNumber")["declarationDate"].min().str[:4].astype(int)
fema_owners["year"] = fema_owners["disasterNumber"].map(declared)
dropped = fema_owners.loc[fema_owners["year"].isna(), "repairReplaceAmount"].sum() / 1e6
print(f"FEMA rows with no declaration dropped: ${dropped:.1f} million")
fema_by_year = fema_owners.dropna(subset=["year"]).groupby("year")["repairReplaceAmount"].sum() / 1e6
fema_repair = {year: float(fema_by_year.get(year, 0.0)) if year >= 2002 else 0.0 for year in YEARS}
for year in range(2002, 2023):
    if year not in fema_by_year.index:
        raise SystemExit(f"ERROR: OpenFEMA has no repair grants for {year}.")


# ----------------------------------------------------------------------------
# Donated food (USDA FNS food distribution programs, $ millions, FY)
# ----------------------------------------------------------------------------
# fdfoodcosts-sum.xlsx: column 0 fiscal year; columns 1-5 NSIP, FDPIR,
# charitable institutions, CSFP, TEFAP; "--" means the program did not
# exist and is read as zero.

fd_raw = pd.read_excel(find_file("fdfoodcosts-sum*.xlsx"), header=None)
fd_year = pd.to_numeric(fd_raw[0].astype(str).str[:4], errors="coerce")
fd_cost = fd_raw[[1, 2, 3, 4, 5]].replace("--", 0).apply(pd.to_numeric, errors="coerce")
donated_food = {}
for year in YEARS:
    match = fd_cost[fd_year == year]
    if match.empty or match.isna().any(axis=None):
        raise SystemExit(f"ERROR: USDA food distribution cost missing for {year}.")
    donated_food[year] = float(match.iloc[0].sum())
# Farmers to Families Food Box, GAO-21-353 Figure 1, purchases ($ millions)
FOOD_BOX = {2020: 950 + 1790 + 870 + 480, 2021: 1380}
for year, value in FOOD_BOX.items():
    donated_food[year] += value


# ----------------------------------------------------------------------------
# Flood insurance net cost, home part (OMB outlays and OpenFEMA, $ millions)
# ----------------------------------------------------------------------------

NFIP_ACCOUNTS = [(24, 4236), (24, 5701), (24, 570110), (24, 570120), (15, 143300)]
nfip_net = {}
for year in YEARS:
    total = 0.0
    for agency, account in NFIP_ACCOUNTS:
        rows_ = omb_all[(omb_all["Agency Code"] == agency) & (omb_all["Account Code"] == account)]
        total += pd.to_numeric(rows_[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
    nfip_net[year] = total
if omb_all[(omb_all["Agency Code"] == 24) & (omb_all["Account Code"] == 4236)].empty:
    raise SystemExit("ERROR: OMB account 024-4236 not found.")

claims = pd.read_csv(find_file("NfipClaims_v3_selected_columns*.csv*"))
claims["paid"] = claims[["amountPaidOnBuildingClaim", "amountPaidOnContentsClaim",
                         "amountPaidOnIncreasedCostOfComplianceClaim"]].fillna(0).sum(axis=1)
claims["home"] = claims["occupancyType"].isin([1, 2, 3, 11, 12, 13, 14, 15, 16])
by_year = claims.groupby(["yearOfLoss", "home"])["paid"].sum().unstack(fill_value=0)
nfip_home_share = (by_year[True] / by_year.sum(axis=1)).to_dict()
nfip_home = {}
for year in YEARS:
    if year not in nfip_home_share:
        raise SystemExit(f"ERROR: no NFIP claims for {year}.")
    nfip_home[year] = nfip_net[year] * nfip_home_share[year]


# ----------------------------------------------------------------------------
# Student loan subsidy ($ millions)
# ----------------------------------------------------------------------------
# See the note at the top.  In the Federal Credit Supplement, column 0 is
# the cohort label ("FY 2019...."), column 1 the original subsidy rate (%),
# column 2 the current reestimated rate (%), column 8 total disbursements
# to date ($ thousands).

FCS = find_file("BUDGET-*-FCS.xlsx")


def read_cohorts(sheet, header):
    raw = pd.read_excel(FCS, sheet_name=sheet, header=None)
    labels = raw[0].astype(str)
    start = labels[labels.str.strip() == header].index[0]
    out = {}
    for j in range(start + 1, len(raw)):
        match = re.match(r"\s*FY (\d{4})", labels[j])
        if not match:
            break
        row = pd.to_numeric(raw.iloc[j], errors="coerce")
        out[int(match.group(1))] = {"original_rate": row[1], "current_rate": row[2],
                                    "disbursed": row[8] / 1000.0}
    return out


direct_loans = read_cohorts("Table7", "Federal Direct Student Loans:")
ffel_loans   = read_cohorts("Table8", "FFEL Guarantees:")

ffel_cash = omb_all[(omb_all["Agency Code"] == 18) & (omb_all["Account Code"] == 230)]

# CBO fair-value gap for student loans: -4.1% FCRA vs +16.2% fair value
# for 2019 loans (CBO, "Fair-Value Estimates of the Cost of Federal Credit
# Programs in 2019", Table 1).  Robustness only.
FAIR_VALUE_GAP = 0.203
CREDIT_BASIS = os.environ.get("CREDIT_BASIS", "fcra")
if CREDIT_BASIS not in ("fcra", "fair_value"):
    raise SystemExit("ERROR: CREDIT_BASIS must be fcra or fair_value.")

student_loans = {}
loan_rows = []
for year in YEARS:
    if year < 1992:
        cash = pd.to_numeric(ffel_cash[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
        student_loans[year] = cash
        loan_rows.append({"year": year, "basis": "cash outlays (OMB 018-0230)",
                          "disbursed": np.nan, "fcra_original": np.nan,
                          "fcra_current": round(cash), "fair_value": np.nan})
        continue
    cohorts = [c[year] for c in (direct_loans, ffel_loans) if year in c]
    if not cohorts:
        raise SystemExit(f"ERROR: no student loan cohort for {year}.")
    disbursed = sum(c["disbursed"] for c in cohorts)
    original  = sum(c["original_rate"] / 100 * c["disbursed"] for c in cohorts)
    current   = sum(c["current_rate"]  / 100 * c["disbursed"] for c in cohorts)
    student_loans[year] = current
    loan_rows.append({"year": year, "basis": "cohort subsidy (FCS)",
                      "disbursed": round(disbursed), "fcra_original": round(original),
                      "fcra_current": round(current),
                      "fair_value": round(current + FAIR_VALUE_GAP * disbursed)})

# Education debt shares by income quintile, SCF survey years
SCF_YEARS = [1989, 1992, 1995, 1998, 2001, 2004, 2007, 2010, 2013, 2016, 2019, 2022]
scf_share = {}
for y in SCF_YEARS:
    scf = pd.read_csv(find_file(f"scfp{y}excel.zip"),
                      usecols=["WGT", "INCCAT", "EDN_INST", "HOUSES", "NH_MORT"])
    group = scf["INCCAT"].clip(upper=5)          # 5 = 80-89.9, 6 = 90-100 -> top quintile
    for key, weight in [("edu_debt",  scf["WGT"] * scf["EDN_INST"]),
                        ("owners",    scf["WGT"] * (scf["HOUSES"] > 0)),
                        ("mortgages", scf["WGT"] * (scf["NH_MORT"] > 0))]:
        total = weight.groupby(group).sum()
        scf_share[(key, y)] = (total / total.sum()).reindex([1, 2, 3, 4, 5]).to_numpy()


def scf_shares(key, year):
    """SCF quintile shares for `key`, linear between survey years,
    1989 shares held for earlier years."""
    if year <= SCF_YEARS[0]:
        return scf_share[(key, SCF_YEARS[0])]
    later = next(y for y in SCF_YEARS if y >= year)
    if later == year:
        return scf_share[(key, year)]
    earlier = max(y for y in SCF_YEARS if y < year)
    w = (year - earlier) / (later - earlier)
    return (1 - w) * scf_share[(key, earlier)] + w * scf_share[(key, later)]


def student_loan_shares(year):
    return scf_shares("edu_debt", year)


loan_table = pd.DataFrame(loan_rows)
if CREDIT_BASIS == "fair_value":
    for year in range(1992, 2023):
        row = next(r for r in loan_rows if r["year"] == year)
        student_loans[year] = row["fair_value"]


# ----------------------------------------------------------------------------
# Other federal loans to households ($ millions)
# ----------------------------------------------------------------------------
# Same method as student loans: current subsidy rate x dollars lent, by
# cohort, from the Federal Credit Supplement.  fair value adds CBO's
# agency gap (see the note at the top).

# SBA disaster loans: home share of approved dollars, SBA Disaster Loan Data
# https://data.sba.gov/dataset/disaster-loan-data
sba_home_share = {}
for path in sorted(glob.glob(os.path.join(DATA_ROOT, "**", "*isaster_Loan_Data_FY*.xlsx"), recursive=True)
                + glob.glob(os.path.join(DATA_ROOT, "**", "sba_disaster_loan_data_fy*.xlsx"), recursive=True)):
    fy = 2000 + int(re.search(r"(?i)fy(\d\d)", os.path.basename(path)).group(1))
    if fy in sba_home_share:
        continue
    book = pd.ExcelFile(path)
    dollars = {}
    for kind in ("Home", "Business"):
        sheet = next(n for n in book.sheet_names if kind.lower() in n.lower() and "menu" not in n.lower())
        raw = pd.read_excel(book, sheet_name=sheet, header=None)
        header = next(i for i in range(15) if any("Approved" in str(v) for v in raw.iloc[i]))
        cols = [str(c) for c in raw.iloc[header]]
        data = raw.iloc[header + 1:]
        data.columns = cols
        # approved real estate + contents (+ economic injury for businesses)
        dollars[kind] = sum(pd.to_numeric(data[c], errors="coerce").fillna(0).sum()
                            for c in cols if c.startswith("Approved Amount"))
    sba_home_share[fy] = dollars["Home"] / (dollars["Home"] + dollars["Business"])
for fy in range(2004, 2023):
    if fy not in sba_home_share or 2000 not in sba_home_share:
        raise SystemExit(f"ERROR: SBA Disaster Loan Data missing for FY{fy} or FY2000.")
for fy in (2001, 2002, 2003):
    w = (fy - 2000) / 4
    sba_home_share[fy] = (1 - w) * sba_home_share[2000] + w * sba_home_share[2004]
for fy in range(1992, 2000):
    sba_home_share[fy] = sba_home_share[2000]

# (name, sheet, FCS header, CBO fair-value gap, split key)
CREDIT_PROGRAMS = [
    ("usda_502_direct",     "Table7", "Section 502 Single Family Housing:",           0.065, "means_tested"),
    ("usda_504_repair",     "Table7", "Section 504 Housing Repair:",                  0.065, "means_tested"),
    ("sba_disaster_home",   "Table7", "Disaster Assistance Loans:",                   0.097, "owners"),
    ("fha_mmi",             "Table8", "MMI Fund:",                                    0.064, "mortgages"),
    ("fha_hecm",            "Table8", "MMI HECM:",                                    0.064, "mortgages"),
    ("va_guaranty",         "Table8", "Housing Guaranteed Loans:",                    0.021, "mortgages"),
    ("usda_502_guar_pre11", "Table8", "Guaranteed 502 Single Family Housing, Purchase:", 0.065, "mortgages"),
    ("usda_502_guar_refi",  "Table8", "Guaranteed 502, Refinance:",                   0.065, "mortgages"),
    ("usda_502_guar",       "Table8", "Guaranteed 502 Single Family Housing:",        0.065, "mortgages"),
]

credit = {key: {year: 0.0 for year in YEARS} for key in ("means_tested", "owners", "mortgages")}
credit_rows = []
for name, sheet, header, gap, key in CREDIT_PROGRAMS:
    cohorts = read_cohorts(sheet, header)
    for year in range(1992, 2023):
        if year not in cohorts:
            continue
        c = cohorts[year]
        scale = sba_home_share[year] if name == "sba_disaster_home" else 1.0
        disbursed = c["disbursed"] * scale
        fcra = c["current_rate"] / 100 * disbursed
        fair = fcra + gap * disbursed
        counted = fair if CREDIT_BASIS == "fair_value" else fcra
        credit[key][year] += counted
        credit_rows.append({"year": year, "program": name, "disbursed": round(disbursed),
                            "fcra": round(fcra), "fair_value": round(fair),
                            "counted": round(counted), "split_by": key})
for name, *_ in CREDIT_PROGRAMS:
    years = {r["year"] for r in credit_rows if r["program"] == name}
    print(f"  {name}: cohorts {min(years)}-{max(years)}")
for i, q in enumerate(QUINTILES):
    loan_table[f"share_{q}"] = [round(student_loan_shares(y)[i], 3) for y in YEARS]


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
# Public transit and passenger rail operating losses (BEA, OMB, $ millions)
# ----------------------------------------------------------------------------

nipa = pd.read_csv(find_file("NipaDataA_transit.csv"))
nipa["Value"] = pd.to_numeric(nipa["Value"].astype(str).str.replace(",", ""), errors="coerce")
nipa = nipa.pivot(index="Period", columns="SeriesCode", values="Value")
transit_sl = {}
transit_fed = {}
for year in YEARS:
    for code in ["L31224", "G17096", "L31207", "L31206", "G17102"]:
        if year not in nipa.index or pd.isna(nipa.loc[year, code]):
            raise SystemExit(f"ERROR: BEA series {code} missing for {year}.")
    transit_sl[year] = -nipa.loc[year, "L31224"] + nipa.loc[year, "G17102"]
    transit_fed[year] = nipa.loc[year, "G17096"] - nipa.loc[year, "L31207"] - nipa.loc[year, "L31206"]
relief_rows = omb_all[(omb_all["Agency Code"] == 21) & (omb_all["Account Code"] == 2812)]
if relief_rows.empty:
    raise SystemExit("ERROR: OMB account 021-2812 not found.")
for year in [2020, 2021]:
    relief = pd.to_numeric(relief_rows[str(year)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000.0
    transit_fed[year] = relief + transit_fed[2019]

cx = pd.read_csv(find_file("cx_530311_intracity_transit_quintiles.csv"))
cx = cx[cx["series_id"].str.match(r"CXU530311LB010[2-6]M")]
cx["value"] = pd.to_numeric(cx["value"], errors="coerce")
cx_means = cx.pivot(index="year", columns="series_id", values="value").sort_index(axis=1)
if cx_means.isna().any().any() or cx_means.shape[1] != 5:
    raise SystemExit("ERROR: CE transit fare series incomplete.")
transit_share = {}
for year in YEARS:
    source_year = max(year, int(cx_means.index.min()))
    if source_year not in cx_means.index:
        raise SystemExit(f"ERROR: no CE transit fares for {source_year}.")
    means = cx_means.loc[source_year].to_numpy(dtype=float)
    transit_share[year] = means / means.sum()


# ----------------------------------------------------------------------------
# Build the panel
# ----------------------------------------------------------------------------

DOLLAR_COLS = ["total_govt", "total_fed", "oasi", "ssdi", "medicare",
               "medicaid_chip", "snap", "student_loans", "other_fed", "state_local"]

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
                  + (arrears_2021 if year == 2021 else 0.0)
                  + internet[year]
                  + donated_food[year]
                  + credit["means_tested"][year])
    # Homeowner programs: FEMA repair grants, SBA home disaster loans and
    # flood insurance
    homeowner = fema_repair[year] + credit["owners"][year] + nfip_home[year]
    mortgage  = credit["mortgages"][year]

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
                   + per_household(low_income, means_tested)
                   + per_household(homeowner,  scf_shares("owners", year))
                   + per_household(mortgage,   scf_shares("mortgages", year)))
    hh_other    = hh_other + per_household(transit_fed[year], transit_share[year])
    hh_state    = (per_household(state_local, means_tested)
                   + per_household(transit_sl[year], transit_share[year]))
    hh_loans    = per_household(student_loans[year], student_loan_shares(year))

    year_rows = []
    for i, quintile in enumerate(QUINTILES):
        total_fed = int(hh_oasi[i] + hh_ssdi[i] + hh_medicare[i]
                        + hh_medicaid[i] + hh_snap[i] + hh_loans[i] + hh_other[i])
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
            "student_loans":   int(hh_loans[i]),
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
suffix = "" if CREDIT_BASIS == "fcra" else "_fair_value"
output_csv = os.path.join(OUTPUT_DIR, f"transfer_distribution_panel{suffix}.csv")
panel.to_csv(output_csv, index=False)
print(f"Saved {len(panel)} rows to {output_csv}")

loan_csv = os.path.join(OUTPUT_DIR, "student_loan_subsidy.csv")
loan_table.to_csv(loan_csv, index=False)
print(f"Saved {loan_csv}  ($ millions; shares are SCF education-debt shares)")

print("\n2022, dollars per household:")
print(panel[panel["income_year"] == 2022][["quintile"] + DOLLAR_COLS].to_string(index=False))

credit_csv = os.path.join(OUTPUT_DIR, "credit_subsidy.csv")
pd.DataFrame(credit_rows).to_csv(credit_csv, index=False)
extras = pd.DataFrame({"year": list(YEARS),
                       "internet_discounts": [round(internet[y]) for y in YEARS],
                       "fema_repair_grants": [round(fema_repair[y]) for y in YEARS],
                       "donated_food": [round(donated_food[y]) for y in YEARS],
                       "flood_insurance_net": [round(nfip_net[y]) for y in YEARS],
                       "flood_insurance_home_share": [round(nfip_home_share[y], 3) for y in YEARS],
                       "flood_insurance_home": [round(nfip_home[y]) for y in YEARS],
                       "transit_state_local": [round(transit_sl[y]) for y in YEARS],
                       "transit_rail_federal": [round(transit_fed[y]) for y in YEARS],
                       "transit_bottom_share": [round(transit_share[y][0], 3) for y in YEARS],
                       "transit_top_share": [round(transit_share[y][4], 3) for y in YEARS]})
extras.to_csv(os.path.join(OUTPUT_DIR, "v16_additions.csv"), index=False)
print(f"Saved {credit_csv} and v16_additions.csv ($ millions)")
