"""
state_income_tax_taxsim_v6.py
=============================

Who paid state income tax in 1979-1991, by quintile.

What this script does, in plain terms
-------------------------------------
The CPS is a household survey.  It tells us who lives in each household,
how old they are, how they are related and what each person earned, but
for 1979-1990 it doesn't say how much state income tax anyone paid.  So
we work it out ourselves:

  1. Group the people in each household into the tax returns they would
     file: married couples together, children as dependents on a parent's
     return, and every other adult on their own return.
  2. Send those returns to TAXSIM, NBER's tax calculator, which applies
     that year's tax law for the household's state and sends back the
     state income tax owed on each return.
  3. Add the returns back up to households, sort households into five
     income quintiles, and record what share of all state income tax each
     quintile paid.

The result is one share per quintile per year, which the tax panel uses
to fill in the years the CPS doesn't cover.

Why we need this script
-----------------------
The CPS only has a state income tax variable (STATETAX, from the Census
Bureau's tax model) from income year 1991 on.  For 1979-1990 there is no
state income tax in the CPS at all.  So we work it out ourselves with NBER
TAXSIM, a free tax calculator that knows every state's income tax law back
to 1977.  We save each quintile's share of the total, and
tax_distribution_panel_v15.py reads it.

    Feenberg and Coutts (1993), "An Introduction to the TAXSIM Model",
    Journal of Policy Analysis and Management 12(1): 189-194.
    https://taxsim.nber.org/taxsim35/

How the tax panel uses the output
---------------------------------
The tax panel does not use these shares as they are.  The CPS STATETAX
share in 1991 (the one year both exist) sets the level, and TAXSIM only
sets the change in percentage points from 1991.
Example: STATETAX gives the top quintile 60% in 1991.  TAXSIM gives
55% in 1991 and 52% in 1985, 3 points lower.  The panel uses 60% - 3 = 57%
for 1985.

Input: a separate IPUMS CPS extract
-----------------------------------
This script needs its own IPUMS CPS extract.  Save it as
data/raw/cps_taxsim_1980_1992.csv.

    Samples    ASEC 1980 through 1992 (income years 1979-1991, since each
               survey asks about the year before)
    Variables  YEAR SERIAL PERNUM ASECWTH STATEFIP AGE SPLOC MOMLOC POPLOC
               INCWAGE INCBUS INCFARM INCSS INCRETIR INCINT INCDIVID INCRENT
               INCDRT

    SERIAL     household number          PERNUM   person number in household
    ASECWTH    household weight          STATEFIP state
    SPLOC      spouse's person number    MOMLOC / POPLOC  mother's / father's
               (0 = no spouse here)                 person number (0 = none)
    INCWAGE    wages                     INCBUS / INCFARM  business / farm income
    INCSS      Social Security           INCRETIR  pensions
    INCINT     interest                  INCDIVID / INCRENT  dividends / rent
    INCDRT     dividends, rent and trusts in one number (surveys before 1988)

Methodology
-----------
1. Build tax returns.  We don't see real tax returns in the CPS, so we make
   them from who lives with whom.  For dependents we follow two IRS rules
   from Publication 501 (https://www.irs.gov/publications/p501):
   "Age Test" (a dependent child must be under 19, or under 24 and a
   full-time student) and "Tiebreaker rules" (if the parents don't file a
   joint return, the child goes on the return of the parent with the
   higher AGI).

     - A married couple living together files one joint return.
     - Everyone else aged 15 or older files alone.
     - A dependent is a person under 19 with no spouse in the household,
       who lives with a parent aged 15 or older and has no child of their
       own there.  If they have income of their own, it goes on a second
       return they file themselves, as a dependent (TAXSIM mstat 8).  A
       dependent with enough income had to file their own return, even
       though a parent claimed them (1991 Form 1040 instructions, Chart B,
       https://www.irs.gov/pub/irs-prior/i1040--1991.pdf).  We file one
       for every dependent with any income, whether or not they had to.
       Example: a 17-year-old with a $6,000 summer job is on the
       parents' return as a dependent and also files a dependent return
       with $6,000 of wages.
     - If both parents live there and file separately, the dependent goes
       on the return of the parent with the higher AGI.  If only one
       parent lives there, the dependent goes on that parent's return.
     - Children under 15 with no parent in the household are on no return.

   Example: a household with a married couple, their 10-year-old and
   the wife's 70-year-old mother makes two returns: a joint return with one
   dependent, and a single return for the grandmother.

   What the CPS can't show us:
     - Full-time students aged 19-23.  The IRS counts them as dependents,
       but the ASEC only asks about school (SCHLCOLL) from the 1986 survey
       on, not 1980-1985
       (https://cps.ipums.org/cps-action/variables/SCHLCOLL).  Using it
       only from 1986 would make a jump in the middle of the series, so we
       leave them out in every year.
       Example: a 21-year-old full-time student living at home files
       their own return here, even though the IRS would let the parents
       claim them.
     - Children who live with grandparents or other relatives.  IPUMS only
       links mothers and fathers (MOMLOC, POPLOC), so these children are
       on no return.
     - Who paid for the child's support.  In 1979-1991 the parent claiming
       a dependent generally had to pay more than half of their support
       (1991 Form 1040 instructions, "Test 5-Support").  The CPS doesn't
       ask about support, so we assume the parent the child lives with
       paid it.  The higher-AGI rule above only matters when both parents
       live there and aren't married to each other.  In the 1980-1992
       CPS, IPUMS links a child to both parents only when the parents are
       married to each other (0.0% of dependents otherwise), so that rule
       never comes into play.
     - Age on December 31.  The IRS and TAXSIM use age at the end of the
       tax year, but the CPS gives age at the March interview the
       following year, and the public CPS has no birth month.  So someone
       with a January-March birthday is one year older here than on
       December 31.
       Example: someone who turns 19 in February 1986 was 18 at the end
       of 1985, so the parents could claim them as a dependent, but the 1986 CPS
       says 19 and they file alone here.

2. Fill in each return.  Wages, self-employment (business + farm),
   interest, dividends, rent, pensions and Social Security, plus the state,
   year, ages and number of dependents.  We use the TAXSIM boxes as the
   TAXSIM documentation describes them (https://taxsim.nber.org/taxsim35/,
   archived copy: https://web.archive.org/web/20260929201627/https://taxsim.nber.org/taxsim35/):
     - Before the 1988 survey, dividends, rent and trust income are one
       variable (INCDRT).  It goes in otherprop, the box for rent, trust
       income and (before 2003) dividends.  From the 1988 survey on,
       dividends (INCDIVID) and rent (INCRENT) go in their own boxes.  This
       is the same split the other scripts use.  TAXSIM says never to put
       the same income in more than one box.
     - The CPS has no capital gains or itemized deductions, so both are 0.
       The TAXSIM documentation says CPS users have to impute deductions,
       "perhaps just a zero".
     - Unemployment benefits are left out in every year.  Before the 1988
       survey the CPS lumps them in with other government payments
       (IPUMS INCUNEMP, https://cps.ipums.org/cps-action/variables/INCUNEMP),
       so we can't see them.  Leaving them out everywhere keeps 1979-1991
       consistent.
     - All dependents are counted.  TAXSIM sets no limit and asks for all
       of them.  The ages of the youngest three go in age1-age3.

3. Run TAXSIM.  We send each year's returns to the NBER TAXSIM server
   (version 35).  It sends back each return's state income tax (siitax).
   Refundable credits come back as negative tax, and we keep them.

4. Rank households.  We add returns up to households and rank them the
   same way as the other scripts: income divided by the square root of
   household size, with 20% of people in each quintile.

5. Save each quintile's share of state income tax, 1979-1991.

Running it
----------
Needs an internet connection and ssh (built into macOS).  Each year has
about 100,000 returns and takes about 40 seconds, so the whole script takes
about ten minutes.  To run TAXSIM on your own computer instead, download it
from https://taxsim.nber.org/taxsim35/low-level-local.html and set the
environment variable TAXSIM_EXE to its path.

Output: output/state_income_tax_shares_taxsim.csv
    income_year, quintile, taxsim_share (share of the year's total),
    taxsim_billions (dollars, billions), tax_returns (returns that year)
"""

import os
import glob
import subprocess
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start):
    # We walk up from this script's folder until we find data/raw (up to 8 levels).
    # If none is found, we use the script's folder.
    # Example: src/ -> the repo folder, which holds data/raw.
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

# We look for the TAXSIM extract anywhere under data/raw.
matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", "cps_taxsim*.csv"), recursive=True))
if not matches:
    raise SystemExit("ERROR: no cps_taxsim*.csv under data/raw. See the top of this script "
                     "for the IPUMS extract to make.")
CPS_FILE = matches[-1]      # if there are several, we use the last one alphabetically

INCOME_YEARS = range(1979, 1992)     # 1979-1991 (range stops before 1992)
QUINTILES    = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# IPUMS "not in universe" codes: IPUMS fills these in when a question doesn't
# apply to the person.  We set values at or above the code to 0.
# Example: INCWAGE = 99999999 means "not asked", not $99,999,999.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCSS":      999999,
    "INCDRT":      99999,
}

# Employer benefits (health insurance, retirement) as a share of total pay,
# the same rate the other scripts use to rank households.  We add them to
# wages so households are ranked the same way everywhere.
# Example: $50,000 wages -> $50,000 x 0.216 / (1 - 0.216) = $13,776 benefits.
ECEC_RATE = 0.216

# TAXSIM numbers the states 1-51 in alphabetical order (DC after Delaware).
# The CPS uses Census FIPS codes, which are in the same alphabetical order
# but skip some numbers (3, 7, 14, 43, 52).  So a state's TAXSIM code is
# its position in this list.

# Example: Arizona is FIPS 4, the 3rd code in the list -> TAXSIM 3.
#                California is FIPS 6, the 5th code in the list -> TAXSIM 5.
FIPS_CODES = [1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26,
              27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48,
              49, 50, 51, 53, 54, 55, 56]
TAXSIM_STATE = {}
position = 1
for fips in FIPS_CODES:
    TAXSIM_STATE[fips] = position
    position += 1

# ----------------------------------------------------------------------------
# Step 1: Load the CPS extract
# ----------------------------------------------------------------------------

print(f"Loading {CPS_FILE} ...")
cps = pd.read_csv(CPS_FILE, low_memory=False)

# We stop if the extract is missing a variable we need.
NEEDED = ["YEAR", "SERIAL", "PERNUM", "ASECWTH", "STATEFIP", "AGE", "SPLOC", "MOMLOC", "POPLOC"]
missing = [c for c in NEEDED + list(NIU_CODES) if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: the TAXSIM extract is missing {missing}.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()

# A blank means the variable was not collected that year, so it becomes 0.
# Example: INCDIVID is blank before the 1988 survey (INCDRT is used instead).
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
for col in NEEDED:
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)

# We stop if a state code isn't one of the 50 states or DC.
unknown_states = sorted(set(cps["STATEFIP"].astype(int)) - set(TAXSIM_STATE))
if unknown_states:
    raise SystemExit(f"ERROR: STATEFIP codes {unknown_states} are not states.")


# ----------------------------------------------------------------------------
# Step 2: TAXSIM helper
# ----------------------------------------------------------------------------

# There are two ways to run TAXSIM:
#   1. On your own computer, if you downloaded TAXSIM and set the environment
#      variable TAXSIM_EXE to where you saved it.
#   2. Otherwise, on NBER's computer.  We connect with ssh (a program built
#      into macOS that runs commands on another computer).  NBER has a public
#      account, taxsim35, that anyone can use with no password or key.
TAXSIM_EXE = os.environ.get("TAXSIM_EXE")      # None if not set -> use NBER

# The ssh command we run, split into pieces:
#   ssh -T                            connect without opening a terminal window
#   -o StrictHostKeyChecking=no       don't ask "do you trust this server?"
#   -o UserKnownHostsFile=/dev/null   don't save NBER's server to a list on your computer
#   taxsim35@taxsimssh.nber.org       the public account @ NBER's server
SSH = ["ssh", "-T", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
       "taxsim35@taxsimssh.nber.org"]


def run_taxsim(returns):
    """Send a table of tax returns to TAXSIM and get back each return's
    state income tax.

    We send TAXSIM a CSV: one header line with the column names, then one
    line per return.  TAXSIM sends back a CSV the same way: one header line,
    then one line per return with its taxes.

    Example: we send 3 returns (taxsimid 1, 2, 3).  TAXSIM sends back
        taxsimid,year,state,fiitax,siitax,...
        1,1985,5,2100.00,412.50,...
        2,1985,5,0.00,0.00,...
        3,1985,5,5300.00,980.10,...
    and we keep siitax (state income tax): return 1 owes $412.50."""

    # Run TAXSIM (on this computer or NBER's), hand it our returns as CSV
    # text, and capture what it prints back.  We give up after 30 minutes.
    result = subprocess.run([TAXSIM_EXE] if TAXSIM_EXE else SSH,
                            input=returns.to_csv(index=False),
                            capture_output=True, text=True, timeout=1800)

    # Split TAXSIM's answer into lines.
    lines = result.stdout.strip().splitlines()

    # We should get one header line + one line per return.  If not, something
    # went wrong (e.g. TAXSIM rejected a return), so we stop and show the
    # last few lines of TAXSIM's answer and any error message.
    # Example: 1,000 returns sent -> we expect 1,001 lines back.
    if len(lines) != len(returns) + 1:
        raise SystemExit("ERROR: TAXSIM did not return one line per tax return. Its last lines:\n"
                         + "\n".join(lines[-5:]) + "\n" + result.stderr[-500:])

    # Turn the lines into a table: the first line gives the column names,
    # the rest are the rows, split at the commas.
    out = pd.DataFrame([line.split(",") for line in lines[1:]], columns=lines[0].split(","))

    # Keep just the state income tax, labeled by return number (taxsimid),
    # so the main loop can match each tax back to its return.
    # Example: taxsimid 1 -> 412.50.
    return pd.Series(out["siitax"].astype(float).values,
                     index=out["taxsimid"].astype(float).astype(int).values)


# ----------------------------------------------------------------------------
# Step 3: Build tax returns, run TAXSIM and rank households, year by year
# ----------------------------------------------------------------------------

rows = []

for income_year in INCOME_YEARS:
    survey_year = income_year + 1          # the ASEC asks about last year
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")
    for col in ["SERIAL", "PERNUM", "AGE", "SPLOC", "MOMLOC", "POPLOC", "STATEFIP"]:
        people[col] = people[col].astype(int)

    # ---- income on each person ----
    # We fill in income first, because we need each parent's income to decide
    # whose return a child goes on.
    # Before the 1988 survey, dividends, rent and trust income are one number
    # (INCDRT).  TAXSIM's otherprop box takes all three (dividends were taxed
    # like other income before 2003), so INCDRT goes there.  From the 1988
    # survey on, dividends (INCDIVID) go in the dividends box and rent
    # (INCRENT) in otherprop.  Rent and INCDRT can be negative (a rental loss).
    # Negative wages, interest, dividends, pensions and Social Security are set to 0.
    # Self-employment can be negative (a business loss).
    pre_1988 = survey_year < 1988
    people["wages"]     = people["INCWAGE"].clip(lower=0)
    people["selfemp"]   = people["INCBUS"] + people["INCFARM"]
    people["dividends"] = 0.0 if pre_1988 else people["INCDIVID"].clip(lower=0)
    people["interest"]  = people["INCINT"].clip(lower=0)
    people["otherprop"] = people["INCDRT"] if pre_1988 else people["INCRENT"]
    people["pensions"]  = people["INCRETIR"].clip(lower=0)
    people["socsec"]    = people["INCSS"].clip(lower=0)
    # A stand-in for adjusted gross income (AGI): everything above except
    # Social Security, which was mostly untaxed in these years.  We use it
    # only for the tie-breaker below.  TAXSIM works out the real AGI itself.
    people["agi"] = (people["wages"] + people["selfemp"] + people["dividends"]
                     + people["interest"] + people["otherprop"] + people["pensions"])

    # ---- who is a dependent, and whose return each person is on ----
    # First we mark everyone who has a child living in the household, so a
    # teenage mother isn't counted as someone else's dependent.
    mothers = people.loc[people["MOMLOC"] > 0, ["SERIAL", "MOMLOC"]].rename(columns={"MOMLOC": "PERNUM"})
    fathers = people.loc[people["POPLOC"] > 0, ["SERIAL", "POPLOC"]].rename(columns={"POPLOC": "PERNUM"})
    parents = pd.concat([mothers, fathers]).drop_duplicates()
    parents["has_child_here"] = True
    people = people.merge(parents, on=["SERIAL", "PERNUM"], how="left")
    people["has_child_here"] = people["has_child_here"].eq(True)

    # A return is named after the person on it with the lowest person number.
    # Example: husband is person 1 and wife is person 2 -> both on return 1.
    # A return's AGI is the AGI of the person plus their spouse.
    people["own_return"] = np.where(people["SPLOC"] > 0,
                                    np.minimum(people["PERNUM"], people["SPLOC"]),
                                    people["PERNUM"])
    people["return_agi"] = people.groupby(["SERIAL", "own_return"])["agi"].transform("sum")
    people["age_15_up"]  = people["AGE"] >= 15

    # We look up the mother's and the father's return, its AGI, and whether
    # they are 15 or older (old enough to file).
    mom = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "MOMLOC", "own_return": "mom_return", "return_agi": "mom_agi", "age_15_up": "mom_files"})
    dad = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "POPLOC", "own_return": "dad_return", "return_agi": "dad_agi", "age_15_up": "dad_files"})
    people = people.merge(mom, on=["SERIAL", "MOMLOC"], how="left")
    people = people.merge(dad, on=["SERIAL", "POPLOC"], how="left")
    mom_files = people["mom_files"].eq(True)
    dad_files = people["dad_files"].eq(True)

    # Whose return: if only one parent files, that parent.  If both file and
    # are married, it's the same joint return.  If both file separately, the
    # IRS tie-breaker gives the child to the parent with the higher AGI
    # (IRS Publication 501).  If their AGI is exactly equal, the mother.
    # Example: mother's AGI $20,000, father's $35,000, not married ->
    # the child goes on the father's return.
    use_dad = dad_files & (~mom_files | (people["dad_agi"] > people["mom_agi"]))
    people["parent_return"] = np.where(use_dad, people["dad_return"], people["mom_return"])

    # A dependent: under 19, no spouse in the household, lives with a parent
    # who files, and has no child here.  Everyone else 15 or older files
    # their own return.
    people["dependent"] = ((people["AGE"] < 19) & (people["SPLOC"] == 0)
                           & (mom_files | dad_files) & ~people["has_child_here"])
    people["filer"] = ~people["dependent"] & (people["AGE"] >= 15)
    people["return_id"] = np.where(people["dependent"], people["parent_return"], people["own_return"])

    # Wages and self-employment go in separately for each spouse (first filer
    # and spouse).  Everything else is added up for the whole return.
    filers  = people[people["filer"]]
    first   = filers[filers["PERNUM"] == filers["return_id"]].set_index(["SERIAL", "return_id"])
    spouse  = filers[filers["PERNUM"] != filers["return_id"]].set_index(["SERIAL", "return_id"])
    summed  = filers.groupby(["SERIAL", "return_id"])[["dividends", "interest", "otherprop", "pensions", "socsec"]].sum()

    # Dependents: how many per return, and the ages of the youngest three
    # (TAXSIM uses the ages for child credits).
    kids = people[people["dependent"]].copy()
    kids["age"] = kids["AGE"].clip(lower=1)                    # TAXSIM: code infants as 1
    kids = kids.sort_values("age")
    kids["order"] = kids.groupby(["SERIAL", "return_id"]).cumcount() + 1
    kid_count = kids.groupby(["SERIAL", "return_id"]).size()
    kid_ages  = kids[kids["order"] <= 3].pivot_table(index=["SERIAL", "return_id"], columns="order", values="age")

    # One row per return, in TAXSIM's column names:
    #   mstat     filing status       page / sage    filer's / spouse's age
    #   depx      dependents          age1-age3      ages of three dependents
    #   pwages / swages   filer's / spouse's wages
    #   psemp  / ssemp    filer's / spouse's self-employment income
    #   intrec    interest            otherprop      rent (before 1988: INCDRT)
    #   gssi      Social Security     dividends, pensions  same names as ours
    returns = pd.DataFrame(index=first.index)
    returns["year"]      = income_year
    returns["state"]     = first["STATEFIP"].map(TAXSIM_STATE)
    returns["mstat"]     = np.where(returns.index.isin(spouse.index), 2, 1)   # 2 = joint, 1 = single or head of household
    returns["page"]      = first["AGE"]
    returns["sage"]      = spouse["AGE"].reindex(returns.index).fillna(0)
    returns["depx"]      = kid_count.reindex(returns.index).fillna(0)
    for n in [1, 2, 3]:
        ages = kid_ages[n] if n in kid_ages.columns else pd.Series(dtype=float)
        returns[f"age{n}"] = ages.reindex(returns.index).fillna(0)
    returns["pwages"]    = first["wages"]
    returns["swages"]    = spouse["wages"].reindex(returns.index).fillna(0)
    returns["psemp"]     = first["selfemp"]
    returns["ssemp"]     = spouse["selfemp"].reindex(returns.index).fillna(0)
    returns["dividends"] = summed["dividends"]
    returns["intrec"]    = summed["interest"]
    returns["otherprop"] = summed["otherprop"]
    returns["pensions"]  = summed["pensions"]
    returns["gssi"]      = summed["socsec"]
    returns = returns.round(2).reset_index()

    # ---- dependents' own returns ----
    # A dependent with income of their own also files a return of their
    # own as a dependent (TAXSIM mstat 8).  They stay on the parent's
    # return too (in depx above).  Dependents with no income owe nothing,
    # so we skip them.
    # Example: a 17-year-old with $6,000 of wages -> one mstat 8 return
    # with pwages = 6,000.
    dep_rows = []
    for _, kid in people[people["dependent"]].iterrows():
        has_income = (kid["wages"] != 0 or kid["selfemp"] != 0 or kid["dividends"] != 0
                      or kid["interest"] != 0 or kid["otherprop"] != 0
                      or kid["pensions"] != 0 or kid["socsec"] != 0)
        if not has_income:
            continue
        dep_rows.append({
            "SERIAL":    kid["SERIAL"],
            "return_id": kid["PERNUM"],      # their own person number
            "year":      income_year,
            "state":     TAXSIM_STATE[kid["STATEFIP"]],
            "mstat":     8,                  # 8 = dependent taxpayer
            "page":      kid["AGE"],
            "sage":      0, "depx": 0, "age1": 0, "age2": 0, "age3": 0,
            "pwages":    kid["wages"],    "swages": 0,
            "psemp":     kid["selfemp"],  "ssemp":  0,
            "dividends": kid["dividends"],
            "intrec":    kid["interest"],
            "otherprop": kid["otherprop"],
            "pensions":  kid["pensions"],
            "gssi":      kid["socsec"],
        })
    if dep_rows:
        returns = pd.concat([returns, pd.DataFrame(dep_rows)[returns.columns].round(2)], ignore_index=True)
    for col in ["year", "state", "mstat", "page", "sage", "depx", "age1", "age2", "age3"]:
        returns[col] = returns[col].astype(int)
    returns.insert(0, "taxsimid", np.arange(1, len(returns) + 1))   # 1, 2, 3, ... so we can match the answers back

    # ---- TAXSIM ----
    # We send the returns (without our own household and return IDs) and stop
    # if any return comes back without a tax.
    state_tax = run_taxsim(returns.drop(columns=["SERIAL", "return_id"]))
    returns["state_tax"] = returns["taxsimid"].map(state_tax)
    if returns["state_tax"].isna().any():
        raise SystemExit(f"ERROR: TAXSIM returned no tax for some {income_year} returns.")

    # ---- households: same ranking as the other scripts ----
    # Ranking income = wages + business + farm + employer benefits + pensions
    # + interest, dividends and rent.  We add it up for each household and
    # add up each household's state income tax from its returns.
    capital = (people["INCDRT"] if pre_1988 else people["INCDIVID"] + people["INCRENT"]) + people["INCINT"]
    people["rank_income"] = (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
                             + people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
                             + people["INCRETIR"] + capital)
    hh = people.groupby("SERIAL").agg(
        rank_income = ("rank_income", "sum"),
        n_persons   = ("YEAR",        "size"),
        weight      = ("ASECWTH",     "first"),
    )
    hh["state_tax"] = returns.groupby("SERIAL")["state_tax"].sum().reindex(hh.index).fillna(0)
    hh = hh[hh["weight"] > 0].copy()

    # Rank by income / square root of household size.
    # Example: $100,000 for 4 people -> $100,000 / 2 = $50,000.
    # Then we line up households from lowest to highest and find where each
    # household's people sit (its midpoint) in the share of all people.
    hh["size_adjusted"] = hh["rank_income"] / np.sqrt(hh["n_persons"])
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # Midpoint 0-0.2 sorts into quintile 0 (bottom), 0.2-0.4 -> 1, ..., 0.8-1 -> 4 (top).
    # Same pd.cut as the earned income script; numbered 0-4 to match the five slots below.
    hh["quintile"] = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[0, 1, 2, 3, 4],              # group numbers
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)

    # Each quintile's state income tax in dollars (tax x household weight), then
    # its share of the total.
    # Example: Top $30B of $50B total -> 60%.
    dollars = (hh["state_tax"] * hh["weight"]).groupby(hh["quintile"]).sum().reindex(range(5)).fillna(0).values
    if dollars.sum() <= 0:
        raise SystemExit(f"ERROR: TAXSIM state income tax adds to zero in {income_year}.")
    for i, quintile in enumerate(QUINTILES):
        rows.append({"income_year":       income_year,
                     "quintile":          quintile,
                     "taxsim_share":      round(dollars[i] / dollars.sum(), 5),
                     "taxsim_billions":   round(dollars[i] / 1e9, 3),
                     "tax_returns":       len(returns)})
    print(f"  {income_year}: {len(returns):,} returns, state income tax ${dollars.sum() / 1e9:,.1f} billion, "
          f"top quintile share {dollars[4] / dollars.sum():.1%}")


# ----------------------------------------------------------------------------
# Step 4: Save
# ----------------------------------------------------------------------------

panel = pd.DataFrame(rows)
output_csv = os.path.join(OUTPUT_DIR, "state_income_tax_shares_taxsim.csv")
panel.to_csv(output_csv, index=False)
print(f"\nSaved {len(panel)} rows to {output_csv}")

print("\nShare of state income tax by quintile (percent):")
print((panel.pivot(index="income_year", columns="quintile", values="taxsim_share")[QUINTILES] * 100)
      .round(1).to_string())
print("\nCheck: compare the dollar totals above with Census state and local individual income tax "
      "collections for the same years (the tax panel prints them).")
