"""
state_income_tax_taxsim_v6.py
=============================

What share of state income tax did each quintile pay in 1979-1991?

The Census tax model first gives us state income tax (STATETAX) for
1991.  We need estimates back to 1979.  Using ages, family relationships
and income from the CPS, we build tax returns for 1979-1990 and repeat
the calculation for 1991.  That overlap lets us compare the two sources.

NBER's TAXSIM covers state income taxes back to 1977.  It estimates
what each return owes under the law in that state and year.  A household
can file several returns, so we add the taxes within each household
before calculating each quintile's share of the national total.

    Feenberg and Coutts (1993), "An Introduction to the TAXSIM Model",
    Journal of Policy Analysis and Management 12(1): 189-194.
    https://taxsim.nber.org/taxsim35/

How the tax panel uses the output
---------------------------------
This file saves the TAXSIM shares as calculated.  The adjustment happens
in tax_distribution_panel_v16.py.  It starts with the 1991 CPS share for
each quintile and adds the percentage-point change in its TAXSIM share
from 1991 to the earlier year.  It sets any negative shares to zero and
rescales the five shares to add up to 1.

Example: the top quintile's 1991 share is 60% in the CPS and 55% in
TAXSIM.  If TAXSIM puts it at 52% in 1985, the panel starts with
60% + (52% - 55%) = 57% for 1985.

Input: a separate IPUMS CPS extract
-----------------------------------
Save the IPUMS extract as data/raw/cps_taxsim_1980_1992.csv.  Include
ASECFLAG if the file also contains monthly survey records.  The poverty
tax script requires ASECFLAG even in an ASEC-only extract.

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
1. Build tax returns.  The CPS does not tell us who filed or whom they
   claimed.  We use the following approximations in every year.  The age
   and tie-breaking rules draw on IRS Publication 501 ("Age Test" and
   "Tiebreaker rules"), not a reconstruction of each year's filing law.
   https://www.irs.gov/publications/p501

     - We treat a person under 19 as a dependent if they live with a
       parent aged 15 or older and have neither a spouse nor a child of
       their own in the household.
     - Among nondependents aged 15 or older, we pair spouses living
       together on a joint return.  Everyone else in this group files
       individually.  A child under 15 with no parent here has no return.
     - We count each dependent on a parent's return.  If the parents
       have separate returns, we use the one with higher estimated
       adjusted gross income (AGI), choosing the mother's in a tie.
     - We also create a return for a dependent with any nonzero TAXSIM
       income entry, including a business or rental loss (mstat 8).
       We do not apply a minimum filing threshold.  For the historical
       thresholds, see the 1991 Form 1040 instructions, Chart B:
       https://www.irs.gov/pub/irs-prior/i1040--1991.pdf
       Example: we count a 17-year-old on the parents' return and put
       $6,000 in summer wages on the teenager's own return.

   Example: a household with a married couple, their 10-year-old and
   the wife's 70-year-old mother makes two returns: a joint return with one
   dependent, and a single return for the grandmother.

   Where these assumptions matter:
     - Students.  Full-time students aged 19-23 may qualify as dependents.
       The ASEC school variable (SCHLCOLL) starts in the 1986 survey and
       is missing in 1980-1985.  We use the same under-19 cutoff throughout
       rather than change it in 1986.
       https://cps.ipums.org/cps-action/variables/SCHLCOLL
       Example: a 21-year-old full-time student living at home files
       separately here even if the parents could claim them.
     - Other relatives.  MOMLOC and POPLOC link children to parents.
       Without a parent link we do not assign the child to a grandparent
       or another relative, even if that relative provided support.
     - Support.  The 1991 Form 1040 instructions (Test 5 on support)
       generally required the taxpayer to provide more than half the
       dependent's support.  We cannot measure that contribution, so we
       assume the parent we identify met the test.  The higher-AGI rule
       matters only when two parents have distinct returns.  We found
       no such cases in the 1980-1992 extract (0.0% of dependents).
     - Age.  The CPS reports age at the following March interview, not
       on December 31 of the tax year.  We do not know the birth month.
       A birthday between January 1 and the interview can put a child
       on the other side of the age cutoff.
       Example: someone who turns 19 in February 1986 was 18 at the end
       of 1985.  The parents might have claimed them, but we see age 19
       in the 1986 CPS and assign an individual return.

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
     - This extract has no capital gains or itemized deductions, so we
       enter neither.
       The TAXSIM documentation says CPS users have to impute deductions,
       "perhaps just a zero".
     - We omit unemployment benefits for all of 1979-1991.  The CPS
       first reports a separate amount in the 1988 survey.  Leaving it
       out keeps the inputs comparable across years, including the 1991
       comparison year.  In contrast, taxsim_poverty_taxes_v5.py uses
       the reported amounts for 1987-1990 to estimate family taxes.
       https://cps.ipums.org/cps-action/variables/INCUNEMP
     - We count all dependents in depx, with no cap.  Only the ages
       of the youngest three go in age1-age3.

3. Calculate state income tax (siitax) for each return.  We keep negative
   amounts when refundable credits exceed the tax due.

4. Add the taxes on all returns in a household.  Rank households by
   market income divided by the square root of household size.  We keep
   households together, so each quintile contains about 20% of people.
   We weight each household's tax by ASECWTH and divide each quintile's
   total by the national total.

Running it
----------
For the local run, use run_taxsim_local.py.  It sets TAXSIM_EXE to the
project's calculator and keeps the returns on this computer.  A separate
local executable can also be supplied through TAXSIM_EXE:
https://taxsim.nber.org/taxsim35/low-level-local.html

Running this file directly without TAXSIM_EXE sends the modeled returns
to NBER's TAXSIM 35 server over SSH.  This requires internet access and
an SSH client, included with macOS.  At about 40 seconds per year for
roughly 100,000 returns, allow about ten minutes, depending on the server.

Output: output/state_income_tax_shares_taxsim.csv
    One row per income_year and quintile.  taxsim_share is a fraction,
    taxsim_billions is the group's weighted tax in billions of dollars,
    and tax_returns is the unweighted count of returns for the whole
    year.  That count repeats across all five rows.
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
    # Look for data/raw in the script's folder and its parents (up to
    # 8 folders in all).  If no folder matches, use the script's folder.
    # Example: from src/ we normally find data/raw one level up.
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

# We set blanks and nonnumeric entries to zero.  Some fields cover only
# part of the period.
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

# The local runner sets TAXSIM_EXE.  Otherwise we use NBER's public
# TAXSIM 35 service over SSH.
TAXSIM_EXE = os.environ.get("TAXSIM_EXE")      # None if not set -> use NBER

# The remote call uses no interactive terminal and does not save the
# server's host key to the user's known-hosts file.
SSH = ["ssh", "-T", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
       "taxsim35@taxsimssh.nber.org"]


def run_taxsim(returns):
    """Match each state tax estimate (siitax) to the return that produced it.

    Both CSVs have a header and one row per return.  We use taxsimid to
    match them, so the order of the results does not matter here.

    Example: we send 3 returns (taxsimid 1, 2, 3).  TAXSIM sends back
        taxsimid,year,state,fiitax,siitax,...
        1,1985,5,2100.00,412.50,...
        2,1985,5,0.00,0.00,...
        3,1985,5,5300.00,980.10,...
    and we keep siitax (state income tax): return 1 owes $412.50."""

    # Allow up to 30 minutes for a year's returns.
    result = subprocess.run([TAXSIM_EXE] if TAXSIM_EXE else SSH,
                            input=returns.to_csv(index=False),
                            capture_output=True, text=True, timeout=1800)

    lines = result.stdout.strip().splitlines()

    # Stop on a row-count mismatch and show the end of the response.
    # Example: 1,000 returns sent -> we expect 1,001 lines back.
    if len(lines) != len(returns) + 1:
        raise SystemExit("ERROR: TAXSIM did not return one line per tax return. Its last lines:\n"
                         + "\n".join(lines[-5:]) + "\n" + result.stderr[-500:])

    # The first line names the columns.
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
    # We need each parent's income before assigning dependents.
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
    # This AGI proxy excludes Social Security, which was mostly untaxed
    # in these years.  We use it only to choose between parents' returns.
    # TAXSIM calculates AGI separately.
    people["agi"] = (people["wages"] + people["selfemp"] + people["dividends"]
                     + people["interest"] + people["otherprop"] + people["pensions"])

    # ---- who is a dependent, and whose return each person is on ----
    # A teenage parent living with their own child cannot be a dependent
    # under our rule.
    mothers = people.loc[people["MOMLOC"] > 0, ["SERIAL", "MOMLOC"]].rename(columns={"MOMLOC": "PERNUM"})
    fathers = people.loc[people["POPLOC"] > 0, ["SERIAL", "POPLOC"]].rename(columns={"POPLOC": "PERNUM"})
    parents = pd.concat([mothers, fathers]).drop_duplicates()
    parents["has_child_here"] = True
    people = people.merge(parents, on=["SERIAL", "PERNUM"], how="left")
    people["has_child_here"] = people["has_child_here"].eq(True)

    # The spouse with the lower person number identifies a joint return.
    # Example: husband is person 1 and wife is person 2 -> both on return 1.
    # We add the two spouses' AGI proxies before comparing returns.
    people["own_return"] = np.where(people["SPLOC"] > 0,
                                    np.minimum(people["PERNUM"], people["SPLOC"]),
                                    people["PERNUM"])
    people["return_agi"] = people.groupby(["SERIAL", "own_return"])["agi"].transform("sum")
    people["age_15_up"]  = people["AGE"] >= 15

    # Match each parent to a return, its AGI proxy and the age-15 cutoff
    # we use to identify filers.
    mom = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "MOMLOC", "own_return": "mom_return", "return_agi": "mom_agi", "age_15_up": "mom_files"})
    dad = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "POPLOC", "own_return": "dad_return", "return_agi": "dad_agi", "age_15_up": "dad_files"})
    people = people.merge(mom, on=["SERIAL", "MOMLOC"], how="left")
    people = people.merge(dad, on=["SERIAL", "POPLOC"], how="left")
    mom_files = people["mom_files"].eq(True)
    dad_files = people["dad_files"].eq(True)

    # Use the only filing parent or the parents' joint return.  For two
    # separate returns we choose the higher AGI proxy, with ties going
    # to the mother.  This is our approximation, not an observed claim.
    # Example: mother's AGI $20,000, father's $35,000, not married ->
    # the child goes on the father's return.
    use_dad = dad_files & (~mom_files | (people["dad_agi"] > people["mom_agi"]))
    people["parent_return"] = np.where(use_dad, people["dad_return"], people["mom_return"])

    # Claiming a child and reporting the child's earnings are separate
    # steps.  The parent claims the child here.  Any income the child
    # reports goes on a separate return below.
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
    # Count the dependent in the parent's depx, but put their income on
    # a separate return (mstat 8).  Losses count.  Unemployment benefits
    # alone do not trigger a return in this state tax series.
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
    # Only taxsimid needs to travel with the return.  Keep our household
    # and person IDs here and stop if any return lacks a state tax amount.
    state_tax = run_taxsim(returns.drop(columns=["SERIAL", "return_id"]))
    returns["state_tax"] = returns["taxsimid"].map(state_tax)
    if returns["state_tax"].isna().any():
        raise SystemExit(f"ERROR: TAXSIM returned no tax for some {income_year} returns.")

    # ---- households: same ranking as the other scripts ----
    # Ranking uses the survey amounts, not the amounts clipped for TAXSIM.
    # We add employer benefits to positive wages for ranking only.  The
    # household's tax is the sum across all its returns, zero if none.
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
    # As in the earned income panel, each quintile includes its lower bound.
    # Example: a midpoint of 0.4 puts the household in group 2 (middle).
    # Group 0 is the bottom fifth and group 4 starts at 0.8.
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
