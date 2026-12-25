"""
poverty_after_taxes_transfers_v11.py
===================================

What share of people lived in poverty in 1979-2022?  We compare the
official rate with two estimates based on family resources after taxes
and transfers.  We also report the Supplemental Poverty Measure (SPM)
and an estimate that excludes public health insurance.

Output columns (one row per income year):

    official                         Measure 1: share below the official
                                     threshold based on family cash income
                                     before taxes (Census OFFPOV flag, %).

    after_taxes_transfers            Measure 2: share below the official
                                     threshold after the taxes and
                                     transfers listed below (%).

    after_taxes_transfers_bias_cpi   Measure 3: same resources as measure 2,
                                     with thresholds indexed to an
                                     alternative CPI from 1979 on (%).

    after_taxes_transfers_no_health  The same as measure 2, but without
                                     the amounts assigned for Medicare
                                     and Medicaid coverage (%).

    spm                              Supplemental Poverty Measure (%).
                                     Columbia's historical SPM for 1979-2008
                                     and Census's SPM for 2009-2022 (see
                                     "Supplemental Poverty Measure" below).

    threshold_factor                 alternative CPI / CPI-U (1979 = 1)
    medicare_per_person              Medicare dollars per person covered
    medicaid_per_person              Medicaid dollars per person covered
    taxes_billions                   person-weighted taxes across the
                                     sample, in billions of dollars
    snap_scale, soc_sec_scale,       national total / weighted CPS total
    ssi_scale, welfare_scale,        for each benefit.  unemp_scale is
    unemp_scale                      blank before income year 1987.


Who is poor?
------------
We count people, not families.  Each person has their family's poverty
status and their own survey weight (ASECWT).  Measures 1-3 and the
no-health estimate cover people in the official poverty universe
(OFFPOVUNIV = 1) with positive weights.  The SPM uses its own population.

For measure 1, we use Census's poverty flag.  For the other estimates,
we compare each family's resources with its threshold.  A family includes
people living together who are related by birth, marriage or adoption.
People living with no relatives form families of one.

We find each family with Census's own family number (FAMID) and family
type (FTYPE), the variables Census builds its poverty statistics from
(https://cps.ipums.org/cps-action/variables/FTYPE,
https://cps.ipums.org/cps-action/variables/FAMID):

    FTYPE   Who                        Family
    -----   ------------------------   ---------------------------------
    1       primary family             FAMID
    2       nonfamily householder      FAMID (on their own)
    3       related subfamily          the householder's family (Census
                                       counts related subfamilies as
                                       part of it)
    4       unrelated subfamily        FAMID (its own family)
    5       secondary individual       on their own

Example: a couple, their daughter and her baby (a related subfamily)
are one family.  A lodger and her son (an unrelated subfamily) are a
second family.

Neither family income (OFFTOTVAL) nor the threshold (OFFCUTOFF) identifies
a family.  Two unrelated roommates can each have $0 in income and the
same threshold.  Grouping by those amounts within households would pool
501 people in 222 households in the 2023 Census public-use file (income
year 2022).

For income year 1999 (survey year 2000), some primary-family members
and related subfamilies have a different cutoff from the householder
despite the same family income.  We use the householder's valid cutoff
only when incomes match.  We stop if family incomes or cutoffs still
conflict in 1999 and issue a warning for conflicts in other years.  The
correction leaves Census's official poverty flag unchanged.

We don't use IPUMS's family number (FAMUNIT).  From the 1995 survey on,
it puts an unmarried partner in the householder's family and sometimes
splits the partner's children into families of their own, while Census
keeps the partner and their children as a separate family.  People
outside the poverty universe are each on their own.

Example: a man lives with his son and his girlfriend.  Census
says the man and son are one family (threshold $20,000) and the girlfriend
is another (threshold $15,000).  Her taxes and benefits stay with her.

    https://cps.ipums.org/cps/poverty_notes.shtml

Example: a family of four with a $30,000 threshold and $28,000 of
money income is poor officially.  If it gets $4,000 of SNAP and school
meals and pays $1,000 in payroll tax, its income after taxes and transfers
is $31,000, so it's not poor under measure 2.


Income after taxes and transfers, per family
--------------------------------------------
      money income (OFFTOTVAL, including reported Social Security, SSI,
                    welfare, unemployment insurance and other cash benefits)
    + adjustments to reported cash benefits
    + the full adjusted value of SNAP
    + free and reduced-price school meals
    + rental assistance
    + reported energy assistance (HEATVAL, counted as 0 when blank
      before the 1982 survey)
    + amounts assigned for Medicare and Medicaid coverage
    - federal income tax net of the credits available in each period
      (the refundable EITC can make it negative)
    - state income tax (TAXSIM through 1990, then the Census tax model
      before credits through 2003 and after credits from 2004)
    - the worker's share of payroll tax

Amounts recorded per person (cash benefits, Medicare, Medicaid and taxes)
are added up over the people in each family.  Benefits the CPS asks about once
per household (SNAP, school meals, rental and energy assistance) go to the
householder's family.


How we adjust reported benefits
-------------------------------
Surveys miss a large share of benefit dollars (Meyer, Mok and Sullivan
2015, "Household Surveys in Crisis", Journal of Economic Perspectives
29(4)).  We compare the weighted CPS total for each benefit with the
corresponding national amount in BEA NIPA Table 3.12 (Government Social
Benefits).  We use person weights for cash benefits and household weights
for SNAP.

    Benefit                    CPS variable   Table 3.12 line
    ------------------------   ------------   ---------------
    Social Security            INCSS           5
    Unemployment insurance     INCUNEMP        7  (from income year 1987)
    SNAP                       STAMPVAL       21
    SSI                        INCSSI         23 + 36
    Family assistance          INCWELFR       35

    scale = national total / CPS total (CPS dollars x weight)

Cash benefits already appear in OFFTOTVAL, so we add only the adjustment:
reported cash x (scale - 1).  SNAP is not in OFFTOTVAL.  For SNAP we add
the full reported amount times the scale.

Example: if BEA says $20 billion of SSI was paid and CPS people
report $16 billion, the scale is 1.25.  Someone reporting $8,000 of SSI
gets $2,000 more.

SSI is line 23 (federal SSI) plus line 36 (state supplements to SSI),
because people report both in INCSSI.

    https://forum.ipums.org/t/does-ssi-include-state-supplements/5021/2

The CPS asks about unemployment insurance on its own only from the 1988
survey (income year 1987) on.  Before that it's grouped with other income,
so it isn't scaled up.

INCWELFR includes general assistance, but we scale it to family
assistance (line 35) alone.  BEA line 37 combines general assistance
with direct payments to providers for services such as child care and
weatherization.  Including the whole line would treat those services
as cash.  Excluding it also omits the cash portion, which we cannot
separate here.


In-kind benefits
----------------
Each program's national total is split evenly across the people or
households the CPS says get it:

    Benefit          National total                   Split across
    --------------   ------------------------------   ------------------------
    School meals     USDA federal cost (cncost.xlsx)   children getting free or
                                                      reduced-price lunch
                                                      (FRELUNCH)

    Rental           OMB outlays, budget subfunction  households in public
    assistance       604, the same accounts the       housing or paying lower
                     transfer script uses (fiscal     rent because of
                     years, treated as calendar       government (PUBHOUS = 2
                     years)                           or RENTSUB = 2)

    Medicare         Medicare net of premiums, from   people covered by
                     the transfer script's output     Medicare last year
                                                      (HIMCARELY = 2)

    Medicaid         Medicaid, CHIP and state         people covered by
                     medical aid (medicaid_chip)      Medicaid last year
                                                      (HIMCAIDLY = 2)

Example: if Medicaid costs $500 billion and the CPS says 70 million
people were covered, each covered person gets about $7,100.


Taxes
-----
IPUMS has the Census tax model's variables only from the 1992 survey
(income year 1991) on:

    Income years   Federal income tax                State tax   Payroll tax
    ------------   -------------------------------   ---------   -----------
    1979-1990      TAXSIM fiitax                     TAXSIM      TAXSIM
                                                     siitax      tfica
    1991-2003      FEDTAX - EITCRED                  STATETAX    FICA
    2004-2022      FEDTAXAC                          STATAXAC    FICA

    TAXSIM:   We use NBER's TAXSIM.  The script taxsim_poverty_taxes_v5.py
              assigns each return's taxes to its primary filer.
              We count a dependent on a parent's return but put the
              dependent's own income, such as wages from a summer job,
              on a separate return (TAXSIM mstat 8).
              This includes the payroll tax on that income.  The poverty
              tax calculation uses reported unemployment benefits for
              1987-1990, before we scale them here.  The state share
              calculation in state_income_tax_taxsim_v6.py omits them.
    FEDTAX:   federal income tax before the EITC and the additional child
              tax credit.  We subtract the EITC (EITCRED).  IPUMS has no
              separate additional child tax credit before the 2005 survey.
              We therefore overstate taxes for families entitled to
              that refundable credit in income years 1998-2003.
    FEDTAXAC: federal income tax after all credits (2005 survey on).
    STATETAX: state income tax before state credits.
    STATAXAC: state income tax after state credits such as state EITCs
              (2005 survey on).  It can be negative.

    https://cps.ipums.org/cps-action/variables/FEDTAX
    https://cps.ipums.org/cps-action/variables/FEDTAXAC
    https://cps.ipums.org/cps-action/variables/STATAXAC


What measure 2 leaves out
-------------------------
Measure 2 counts only what the CPS can place on a family, so it's
narrower than the paper's income after taxes and transfers on both sides.

    Transfers left out     WIC and foster care
                           donated food
                           child care subsidies
                           child care meals and summer meals
                           VA and Indian Health Service medical care
                           state and local hospitals
                           public college subsidies
                           federal loan subsidies (student, housing and
                             other loans)
                           Job Corps
                           Lifeline and internet discounts
                           flood insurance
                           FEMA home repair grants
                           transit subsidies
                           charitable giving to the poor
                           The CPS doesn't record who gets most of these.
                           It asks about WIC only from the 2001 survey on.

    Transfers not scaled   Veterans' benefits, workers' compensation,
    up                     child support, alimony, help from outside the
                           household and (before income year 1987)
                           unemployment insurance are in money income
                           only as reported.  Energy assistance (HEATVAL)
                           is also counted only as reported.

    Taxes left out         Sales, excise, property and corporate taxes,
                           and the employer's share of payroll tax.
                           Measure 2 subtracts only federal and state
                           income tax and the worker's share of payroll
                           tax.

    Underreporting         Only people or households reporting a benefit
                           receive an adjustment.  Scaling cannot identify
                           recipients who reported nothing.

Including additional benefits could lower measured poverty.  Subtracting
additional taxes could raise it.  We cannot infer the net effect from
the program totals alone.


Bias-adjusted thresholds
------------------------
For measure 3 we multiply each official threshold by the alternative
price index divided by the CPI-U.  Both indexes in the output of
cpi_bias_adjusted_v8_dbpi.py equal 100 in 1979, so the ratio starts at 1
and measures 2 and 3 agree that year.  The adjustment is a scenario,
not an estimate of the true cost of living.

Example: if the CPI-U rose 300% since 1979 and the bias-adjusted CPI
rose 240%, the factor is 3.4 / 4.0 = 0.85, so a $30,000 threshold becomes
$25,500.


Supplemental Poverty Measure (SPM)
----------------------------------
The SPM column is for comparison in the chart only.  We don't rebuild it.
We take each person's SPM poverty flag (IPUMS SPMPOV) and weight it with
their person weight (ASECWT).  IPUMS says the SPM weight (SPMWT) is a
family weight, and person rates should use ASECWT
(https://cps.ipums.org/cps-action/variables/SPMWT).  For 2022 this gives
12.39%, which matches Census's published 12.4%.  The flag comes from two
sources:

    Income years   Source
    ------------   ------------------------------------------------------
    1979-2008      Columbia University's Center on Poverty and Social
                   Policy, "historical SPM" (Fox, Wimer, Garfinkel,
                   Kaushal and Waldfogel 2015, Journal of Policy Analysis
                   and Management 34(3)).  Built later from the same CPS
                   ASEC, with some pieces imputed where the old surveys
                   didn't ask (for example WIC before 2001, and child care
                   and medical spending from the Consumer Expenditure
                   Survey).
    2009-2022      Census's own SPM, published since 2011.

Columbia's series leaves out people living in group quarters (dorms,
barracks, nursing homes).  IPUMS codes them SPMPOV = 9, so we keep only
SPMPOV = 0 (not poor) or 1 (poor).  From 2009 on there are no 9s.

Census changed its processing system in the 2019 survey (income year 2018)
and its treatment of WIC and thresholds in the 2021 survey (income year
2020).  Changes in the series at those dates may partly reflect the method.

    https://cps.ipums.org/cps/historical_spm.shtml
    https://povertycenter.columbia.edu/historical-spm-data-portal

The SPM counts some of the transfers in measure 2, but not all:

    Counted        SNAP, school lunch, WIC, housing subsidies, energy
                   assistance (LIHEAP), and refundable tax credits (EITC,
                   additional child tax credit), on top of cash benefits.
                   Income is after federal and state income tax and
                   payroll tax.

    Not counted    Medicare, Medicaid and ACA premium subsidies.  The SPM
                   instead subtracts what families spend out of pocket on
                   health care (premiums, co-pays, deductibles).
                   We do not apply our benefit adjustments to the SPM.

    Also           Work expenses, child care and child support paid are
    subtracted     subtracted.

The SPM also uses its own thresholds (based on what families spend on
food, clothing, shelter, utilities, phone and internet, and adjusted for
local housing costs) and its own family unit (unmarried partners and
foster children count as family).  So it differs from measure 2 in its
thresholds and family unit, not only in which transfers it counts.

    https://www.census.gov/library/stories/2024/09/supplemental-poverty-measure.html
    https://www2.census.gov/programs-surveys/supplemental-poverty-measure/technical-documentation/spm_techdoc.pdf
    https://cps.ipums.org/cps-action/variables/SPMPOV


The 2014 survey
---------------
The 2014 survey asked about 2013 income with two questionnaires (old and
new income questions).  We keep only the 3/8 of people who got the
redesigned questions (HFLAG == 1), so income year 2013 lines up with later
years.  Each group was weighted to the full population on its own, so one
group is enough and the weights stay as they are.  The earned income, tax
and income scripts do the same.


Data
----
data/raw/cps_poverty_1980_2023.csv.gz    IPUMS CPS ASEC, survey years
    1980-2023, person records (IPUMS extract cps_00024, renamed, and not
    stored in the repo under IPUMS terms of use).  Variables:
    YEAR SERIAL ASECWTH ASECWT ASECFLAG HFLAG PERNUM RELATE AGE FAMSIZE
    FTYPE FAMID
    OFFPOV OFFPOVUNIV OFFTOTVAL OFFCUTOFF INCSS INCSSI INCWELFR
    INCUNEMP STAMPVAL FRELUNCH HEATVAL PUBHOUS RENTSUB HIMCAIDLY HIMCARELY
    FEDTAX FEDTAXAC EITCRED ACTCCRD FICA STATETAX STATAXAC SPMPOV
data/raw/.../Table-1.xlsx                BEA NIPA Table 3.12
data/raw/.../cncost.xlsx                 USDA child nutrition program costs
data/raw/.../outlays_fy*.xlsx            OMB outlays by account
output/transfer_distribution_panel.csv   medicare and medicaid_chip
                                         (transfer_distribution_panel_v30.py)
output/cpi_adjusted_v3_dbpi_1979_2022.csv  bias-adjusted CPI and CPI-U
                                         (cpi_bias_adjusted_v8_dbpi.py)
output/taxsim_poverty_taxes_1979_1990.csv  taxes for 1979-1990
                                         (taxsim_poverty_taxes_v5.py)

Output: output/poverty_rates.csv (the chart is made by
fig_inflation_and_poverty_v5.py)
"""

import os, glob
import warnings
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs can be anywhere under
# <repo>/data/raw/.  Other scripts' outputs, and this script's output, are
# in <repo>/output/.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in (src)
REPO = os.path.dirname(HERE)                       # One folder up: the project folder
RAW = os.path.join(REPO, "data", "raw")            # Raw inputs
OUT = os.path.join(REPO, "output")                 # Other scripts' outputs, and ours
print(f"Running {os.path.abspath(__file__)}")


def find_file(pattern):
    # Search data/raw and every subfolder for files matching the pattern.
    hits = sorted(glob.glob(os.path.join(RAW, "**", pattern), recursive=True))

    # No match: stop and say what we looked for and where.
    if not hits:
        raise SystemExit(f"ERROR: no file matching {pattern} under {RAW}")

    # We use the last matching path in alphabetical order, not file date.
    return hits[-1]


# ----------------------------------------------------------------------------
# Step 1: National totals ($ millions)
# ----------------------------------------------------------------------------

# In BEA NIPA Table 3.12, row index 5 holds the years and column index 0
# holds the line numbers.  We use both to look up each program total.
with warnings.catch_warnings():
    warnings.filterwarnings("ignore", category=UserWarning, module=r"^openpyxl\.styles\.stylesheet$",
                            message=r"^Workbook contains no default style, apply openpyxl's default$")
    bea_raw = pd.read_excel(find_file("Table-1.xlsx"), header=None)
bea_years = pd.to_numeric(bea_raw.iloc[5, :], errors="coerce")   # The year in each column
bea_lines = pd.to_numeric(bea_raw.iloc[:, 0], errors="coerce")   # The line number in each row
bea_col = {int(y): c for c, y in bea_years.items() if pd.notna(y)}               # {year: column}
bea_row = {int(n): r for r, n in bea_lines.items() if pd.notna(n) and r >= 7}    # {line: row}, skipping the header rows


def bea(line, year):
    # Example: bea(23, 2022) is federal SSI paid in 2022, in $ millions.
    return float(pd.to_numeric(bea_raw.iloc[bea_row[line], bea_col[year]], errors="coerce"))


# School meals: USDA federal cost.  Rows whose first cell starts with a
# year hold that year's cost in the last column.
raw = pd.read_excel(find_file("cncost.xlsx"), sheet_name=0, header=None)
school_meals = {}  # {year: $ millions}
for label, value in zip(raw.iloc[:, 0], pd.to_numeric(raw.iloc[:, -1], errors="coerce")):
    s = str(label).strip()
    if s[:4].isdigit() and pd.notna(value):
        school_meals[int(s[:4])] = float(value)

# Rental assistance: OMB outlays for the same housing accounts the transfer
# script uses.  Each account is an (agency, account code) pair.
HUD = "Department of Housing and Urban Development"
USDA = "Department of Agriculture"
HOUSING_ACCOUNTS = {(HUD, 164), (HUD, 319), (HUD, 302), (HUD, 303), (HUD, 195), (HUD, 163),
                    (HUD, 304), (HUD, 481), (HUD, 218), (HUD, 320), (HUD, 237), (HUD, 206),
                    (USDA, 137), (USDA, 2002)}
omb = pd.read_excel(find_file("outlays_fy*.xlsx"))
omb = omb[omb["Subfunction Code"] == 604]   # Keep only housing assistance (subfunction 604)
omb = omb[[(a, int(c)) in HOUSING_ACCOUNTS for a, c in zip(omb["Agency Name"], omb["Account Code"])]]

# Add up the accounts for each year.  OMB reports $ thousands with commas,
# so we strip the commas and divide by 1,000 to get $ millions.
housing = {y: pd.to_numeric(omb[str(y)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000
           for y in range(1979, 2023)}

# We reconstruct national totals from rounded dollars per household times
# the household count in each quintile.  Medicare is net of premiums.
# The medicaid_chip column also covers state medical aid.
panel = pd.read_csv(os.path.join(OUT, "transfer_distribution_panel.csv"))
panel = panel[panel["quintile"].isin(["bottom", "second", "middle", "fourth", "top"])]
medicare_total = (panel["medicare"] * panel["hh_per_quintile"]).groupby(panel["income_year"]).sum() / 1e6
medicaid_total = (panel["medicaid_chip"] * panel["hh_per_quintile"]).groupby(panel["income_year"]).sum() / 1e6

# Both indexes start at 100 in 1979, so their ratio starts at 1.
cpi = pd.read_csv(os.path.join(OUT, "cpi_adjusted_v3_dbpi_1979_2022.csv")).set_index("year")
threshold_factor = cpi["True_CPI_idx"] / cpi["CPI_U_idx"]


# ----------------------------------------------------------------------------
# Step 2: Load the CPS extract
# ----------------------------------------------------------------------------

cps_file = find_file("cps_poverty_1980_2023.csv*")
print(f"Reading {cps_file}")
cps = pd.read_csv(cps_file)
cps = cps[cps["ASECFLAG"] == 1]   # Keep the annual ASEC rows (drops monthly survey rows)

# 2014: keep only the redesigned questionnaire (HFLAG == 1).  Other survey
# years are unchanged.
cps = cps[(cps["YEAR"] != 2014) | (cps["HFLAG"] == 1)]

# The SPM needs SPMPOV in the IPUMS extract.  If it's missing, we warn
# and leave the spm column blank.  Everything else still runs.
has_spm = "SPMPOV" in cps.columns
if not has_spm:
    print("WARNING: the CPS extract has no SPMPOV, so the spm column is blank.")
    print("  Add SPMPOV to the IPUMS extract and rerun.")

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
NIU_CODES = {"INCSS": 999999, "INCSSI": 999999, "INCWELFR": 999999, "INCUNEMP": 999999,
             "EITCRED": 9999, "ACTCCRD": 99999, "FEDTAX": 99999999, "FEDTAXAC": 99999999,
             "FICA": 99999, "STATETAX": 9999999, "STATAXAC": 9999999, "FRELUNCH": 98}
for col, code in NIU_CODES.items():
    cps[col] = cps[col].where(cps[col] < code, 0)

# Families come from FTYPE and FAMID (see "Who is poor?").  Stop if the
# extract doesn't have them.
missing = [c for c in ["FTYPE", "FAMID"] if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: the CPS extract has no {missing}.  Add FTYPE and FAMID to the IPUMS extract and rerun.")

# All remaining blanks become zero, including any blank in a supplied
# SPMPOV column.  A missing column is handled separately above.
cps = cps.fillna(0)

# Taxes for 1979-1990, one row per person a return is named after.
taxsim = pd.read_csv(os.path.join(OUT, "taxsim_poverty_taxes_1979_1990.csv"))


# ----------------------------------------------------------------------------
# Step 3: Poverty rates, year by year
# ----------------------------------------------------------------------------
# The ASEC asks about the previous calendar year, so survey year Y gives
# income year Y - 1.

results = []
for survey_year in range(1980, 2024):
    year = survey_year - 1                     # Income year
    df = cps[(cps["YEAR"] == survey_year) & (cps["ASECWT"] > 0)].copy()
    df["hh_id"] = df["SERIAL"]                 # Household ID
    # Census family: household + Census's family number (FAMID).
    # Example: "1" is the householder's family, "2" an unrelated subfamily.
    df["fam_pos"] = df["FAMID"].astype(int).astype(str)
    # Related subfamilies (FTYPE 3) belong to the householder's family, so they
    # get the householder's family number.
    # Example: a daughter and her baby living with her parents -> the parents' family.
    householder_famid = df[df["RELATE"] == 101].set_index("SERIAL")["FAMID"]
    related = df["FTYPE"] == 3
    df.loc[related, "fam_pos"] = df.loc[related, "SERIAL"].map(householder_famid).astype(int).astype(str)
    # Secondary individuals (FTYPE 5) are each on their own ("sec_4" is person 4).
    secondary = df["FTYPE"] == 5
    df.loc[secondary, "fam_pos"] = "sec_" + df.loc[secondary, "PERNUM"].astype(str)
    # People outside the poverty universe get their own label ("out_3" is
    # person 3), so they aren't added to anyone's family.
    outside = df["OFFPOVUNIV"] != 1
    df.loc[outside, "fam_pos"] = "out_" + df.loc[outside, "PERNUM"].astype(str)
    df["weight"] = df["ASECWT"]                # Person weight

    # Keep the original threshold for comparison.  In 1999 only, use
    # the householder's cutoff for a primary-family member or related
    # subfamily member if the family income matches and the cutoff is
    # valid.  This does not change OFFPOV or combine different families.
    df["family_cutoff"] = df["OFFCUTOFF"]
    if year == 1999:
        keys = ["hh_id", "fam_pos"]
        primary = df.loc[~outside & df["FTYPE"].isin([1, 3]),
                         keys + ["RELATE", "OFFTOTVAL", "OFFCUTOFF"]]
        heads = primary.loc[primary["RELATE"] == 101].set_index(keys)[["OFFTOTVAL", "OFFCUTOFF"]]
        members = primary.join(heads.add_suffix("_head"), on=keys, validate="many_to_one")
        fix = (members["OFFTOTVAL"].eq(members["OFFTOTVAL_head"])
               & members["OFFCUTOFF_head"].between(1, 999998)
               & members["OFFCUTOFF"].ne(members["OFFCUTOFF_head"]))
        corrected = members.loc[fix, "OFFCUTOFF_head"]
        df.loc[corrected.index, "family_cutoff"] = corrected
        families_fixed = members.loc[fix, keys].drop_duplicates().shape[0]

    # Count everyone in a family with conflicting income or thresholds.
    # An unresolved conflict stops the 1999 calculation.  For other
    # years we report a warning and continue.
    in_univ = df[~outside]
    n_income = in_univ.groupby(["hh_id", "fam_pos"])["OFFTOTVAL"].transform("nunique")
    n_cutoff = in_univ.groupby(["hh_id", "fam_pos"])["family_cutoff"].transform("nunique")
    mismatched = int(((n_income > 1) | (n_cutoff > 1)).sum())
    if year == 1999:
        if mismatched:
            examples = in_univ.loc[(n_income > 1) | (n_cutoff > 1), "SERIAL"].unique()[:5].tolist()
            raise SystemExit(f"ERROR: 1999: {mismatched:,} people still have family conflicts "
                             f"({(n_income > 1).sum():,} with conflicting incomes, "
                             f"{(n_cutoff > 1).sum():,} with conflicting thresholds). "
                             f"Check survey year 2000, SERIAL examples: {examples}. No CSV written.")
        print(f"1999: corrected {len(corrected):,} thresholds in {families_fixed:,} families; "
              f"{mismatched:,} people with unresolved income or threshold conflicts.")
    elif mismatched > 0:
        print(f"WARNING: {year}: {mismatched} people are in a family whose members have different "
              "family income or thresholds.")

    # ---- Taxes ----
    if survey_year < 1992:
        # Match TAXSIM by survey year, household and person.  Unmatched
        # people get zero.  For a joint return, this counts the tax once,
        # on the primary filer rather than on both spouses.
        t = taxsim[taxsim["YEAR"] == survey_year].set_index(["SERIAL", "PERNUM"])
        key = pd.MultiIndex.from_arrays([df["SERIAL"], df["PERNUM"]])
        df["fed_net"]   = t["fed_tax"].reindex(key).fillna(0).values
        df["state_tax"] = t["state_tax"].reindex(key).fillna(0).values
        df["payroll"]   = t["payroll_tax"].reindex(key).fillna(0).values
    else:
        # Income years 1991-2022: the Census tax model, as reported in the CPS.
        if survey_year < 2005:
            # FEDTAX is before the EITC, so we subtract it.  There's no
            # additional child tax credit variable before 2005.
            df["fed_net"] = df["FEDTAX"] - df["EITCRED"]
        else:
            # FEDTAXAC is after all credits.
            df["fed_net"] = df["FEDTAXAC"]
        if survey_year < 2005:
            df["state_tax"] = df["STATETAX"]   # Before state credits
        else:
            df["state_tax"] = df["STATAXAC"]   # After state credits
        df["payroll"] = df["FICA"]

    # ---- Match reported benefits to national totals ----
    def cps_total(col):
        # CPS dollars x person weight, in $ millions.
        return (df[col] * df["weight"]).sum() / 1e6

    hh = df[df["RELATE"] == 101]               # Householders: one row per household
    hh_weight = hh["ASECWTH"]                  # Household weight

    # scale = national total / CPS total, for each cash benefit.
    scale = {"INCSS": bea(5, year) / cps_total("INCSS"),
             "INCSSI": (bea(23, year) + bea(36, year)) / cps_total("INCSSI"),   # Federal SSI + state supplements
             "INCWELFR": bea(35, year) / cps_total("INCWELFR")}
    if survey_year >= 1988:                    # Unemployment insurance is its own variable from 1988 on
        scale["INCUNEMP"] = bea(7, year) / cps_total("INCUNEMP")

    # SNAP is asked once per household, so its CPS total uses the household weight.
    snap_scale = bea(21, year) / ((hh["STAMPVAL"] * hh_weight).sum() / 1e6)

    # ---- In-kind benefits: national total / number getting it ----
    meal_value = school_meals[year] * 1e6 / (hh["FRELUNCH"] * hh_weight).sum()    # $ per child getting meals
    subsidized = (hh["PUBHOUS"] == 2) | (hh["RENTSUB"] == 2)                      # Public housing or lower rent
    rent_value = housing[year] * 1e6 / hh_weight[subsidized].sum()                # $ per subsidized household
    medicare_value = medicare_total[year] * 1e6 / df.loc[df["HIMCARELY"] == 2, "weight"].sum()  # $ per person covered
    medicaid_value = medicaid_total[year] * 1e6 / df.loc[df["HIMCAIDLY"] == 2, "weight"].sum()  # $ per person covered

    # ---- Person amounts, added up to families ----
    # OFFTOTVAL already counts the reported benefit.  Add only the
    # difference.  Example: $8,000 of SSI at 1.25 adds $8,000 x 0.25 = $2,000.
    df["extra_cash"] = sum((scale[c] - 1) * df[c] for c in scale)
    df["health"] = medicare_value * (df["HIMCARELY"] == 2) + medicaid_value * (df["HIMCAIDLY"] == 2)
    df["taxes"] = df["fed_net"] + df["state_tax"] + df["payroll"]
    fam = df.groupby(["hh_id", "fam_pos"])[["extra_cash", "health", "taxes"]].sum()
    fam.columns = ["extra_cash_fam", "health_fam", "taxes_fam"]

    # ---- Household amounts go to the householder's family ----
    hh_kind = pd.DataFrame({
        "hh_id": hh["hh_id"],
        "fam_pos": hh["fam_pos"],
        "in_kind": snap_scale * hh["STAMPVAL"] + meal_value * hh["FRELUNCH"]
                   + rent_value * subsidized + hh["HEATVAL"],
    }).set_index(["hh_id", "fam_pos"])
    fam = fam.join(hh_kind, how="left").fillna(0)   # Families other than the householder's get 0

    # ---- Compare each person's family income to the threshold ----
    people = df[df["OFFPOVUNIV"] == 1].join(fam, on=["hh_id", "fam_pos"])
    resources = (people["OFFTOTVAL"] + people["extra_cash_fam"] + people["health_fam"]
                 + people["in_kind"] - people["taxes_fam"])
    w = people["weight"]
    official = (w * (people["OFFPOV"] == 1)).sum() / w.sum()                    # Census's own poverty flag
    cutoff = people["family_cutoff"]
    after = (w * (resources < cutoff)).sum() / w.sum()                         # Measure 2
    after_bias = (w * (resources < cutoff * threshold_factor[year])).sum() / w.sum()  # Measure 3
    no_health = (w * (resources - people["health_fam"] < cutoff)).sum() / w.sum()      # Measure 2 without Medicare and Medicaid

    # Use the full positive-ASECWT sample here, not just OFFPOVUNIV = 1.
    # SPMPOV = 1 means poor and 0 means not poor.  Code 9 (group quarters
    # in the historical series) is outside the denominator.  SPMWT is a
    # family weight, so we do not use it for this person rate.
    spm = float("nan")
    if has_spm:
        spm_people = df[df["SPMPOV"].isin([0, 1])]
        spm = 100 * (spm_people["weight"] * (spm_people["SPMPOV"] == 1)).sum() / spm_people["weight"].sum()

    results.append({"year": year,
                    "official": round(100 * official, 2),
                    "after_taxes_transfers": round(100 * after, 2),
                    "after_taxes_transfers_bias_cpi": round(100 * after_bias, 2),
                    "after_taxes_transfers_no_health": round(100 * no_health, 2),
                    "spm": round(spm, 2),
                    "threshold_factor": round(threshold_factor[year], 3),
                    "medicaid_per_person": round(medicaid_value),
                    "medicare_per_person": round(medicare_value),
                    "taxes_billions": round((df["taxes"] * df["weight"]).sum() / 1e9, 1),
                    "snap_scale": round(snap_scale, 2),
                    "soc_sec_scale": round(scale["INCSS"], 2),
                    "ssi_scale": round(scale["INCSSI"], 2),
                    "welfare_scale": round(scale["INCWELFR"], 2),
                    "unemp_scale": round(scale.get("INCUNEMP", float("nan")), 2)})

    # Print the year, the four rates and taxes so progress shows on screen.
    r = results[-1]
    print(year, r["official"], r["after_taxes_transfers"], r["after_taxes_transfers_bias_cpi"],
          r["after_taxes_transfers_no_health"], r["taxes_billions"])

out = pd.DataFrame(results)
out.to_csv(os.path.join(OUT, "poverty_rates.csv"), index=False)
print("Saved output/poverty_rates.csv")
