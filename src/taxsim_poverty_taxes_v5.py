"""
taxsim_poverty_taxes_v5.py
==========================

We estimate taxes for the poverty calculation, one return at a time.
The poverty script then combines returns that belong to the same family.

Why stop at 1990?  The 1992 CPS survey covers income year 1991 and is
the first with FEDTAX, EITCRED, STATETAX and FICA.  For income years
1979-1990 we build returns from the CPS and ask NBER's TAXSIM for
three amounts:

    fed_tax      Federal income tax after credits (fiitax).  The refundable
                 earned income tax credit (EITC) can make this negative.
    state_tax    State income tax after credits (siitax).
    payroll_tax  The worker's share (tfica).  TAXSIM's fica includes the
                 employer's share as well.

We save each return once.  In poverty_after_taxes_transfers_v11.py
we subtract the family's combined taxes from its resources before
comparing those resources with its poverty threshold.

    Feenberg and Coutts (1993), "An Introduction to the TAXSIM Model",
    Journal of Policy Analysis and Management 12(1): 189-194.
    https://taxsim.nber.org/taxsim35/

Who goes on each return
-----------------------
As in state_income_tax_taxsim_v6.py, we use household relationships to
infer who files together and who claims each child.  We do not see the
actual returns.

  - We put spouses living together on a joint return.  Other people
    aged 15 or older file individually unless we count them as dependents.

  - A dependent is under 19, lives with a parent aged 15 or older and
    has neither a spouse nor a child of their own in the household.
    We use age at the survey, not at year-end.  We assume parental
    support and do not make a separate exception for older students.

  - We count each dependent on a parent's return.  If both parents
    have separate returns, we choose the one with higher estimated
    adjusted gross income (AGI), using the mother's in a tie.  This
    approximates the tie-breaker in IRS Publication 501.  It does not
    reconstruct each year's rules.
    https://www.irs.gov/publications/p501

  - We also create a separate return (TAXSIM mstat 8) if a dependent has
    any nonzero TAXSIM income entry.  A business or rental loss counts,
    as do unemployment benefits.
    We do not apply a minimum filing threshold.  For an example of the
    actual thresholds, see the 1991 Form 1040 instructions, Chart B.
    https://www.irs.gov/pub/irs-prior/i1040--1991.pdf

    Example: a 17-year-old with a $6,000 summer job is on the
    parents' return and also files a dependent return with $6,000 of wages.

  - We count all dependents in depx, with no cap.  The three age fields
    describe the youngest three.

Which income we use
-------------------
Each return includes wages, self-employment income, interest, dividends,
rent, pensions and Social Security.  Before the 1988 survey, dividends,
rent and trust income appear together in INCDRT.  We put that amount in
otherprop only.  The extract has no capital gains or itemized deductions.

For 1987-1990 we also use reported unemployment benefits (INCUNEMP).
We assign them to the primary filer (pui), spouse (sui) or dependent's
own return (pui).  These amounts enter the tax calculation, not wages
or the AGI proxy.  We do not add them to family income a second time.

For 1979-1986 the CPS combines unemployment benefits with other payments.
We cannot isolate the amount, so taxes may be understated.  The state
share script omits unemployment benefits throughout 1979-1991 to keep
its inputs comparable.  The two scripts can therefore produce different
tax estimates and different numbers of dependent returns in 1987-1990.

    https://cps.ipums.org/cps-action/variables/INCUNEMP
    https://cps.ipums.org/cps-action/variables/GOTUNEMP
    https://taxsim.nber.org/taxsim35/

Files and execution
-------------------
Input: data/raw/cps_taxsim_1980_1992.csv (IPUMS CPS ASEC).  We use
       survey years 1980-1991 from the state script's 1980-1992 extract.
       Include ASECFLAG.  If the INCUNEMP column is absent, we match
       the 1988-1991 surveys to cps_poverty_1980_2023.csv.gz by YEAR,
       SERIAL and PERNUM.  We check age and, if present in both files,
       CPSIDP.  This script alone accepts .csv or .csv.gz for either file.

Output: output/taxsim_poverty_taxes_1979_1990.csv
        One row per return: YEAR (survey year), SERIAL, PERNUM,
        fed_tax, state_tax, payroll_tax.  For a joint return we use the
        lower of the spouses' person numbers.  A dependent's return
        carries the dependent's own person number.

For local calculations, run run_taxsim_local.py with one uncompressed
TAXSIM extract.  It sets TAXSIM_EXE for both tax scripts.  Running this
file directly without TAXSIM_EXE sends the modeled returns to NBER over
SSH.  Allow about ten minutes for that run, depending on the server.
"""

import os
import glob
import subprocess
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  Inputs are under <repo>/data/raw/ and the
# output goes to <repo>/output/.  The DATA_ROOT and OUTPUT_DIR settings can
# point elsewhere.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in
REPO = os.path.dirname(HERE)                       # Project folder (one up from src/)
RAW = os.environ.get("DATA_ROOT") or os.path.join(REPO, "data", "raw")  # Input folder
OUT = os.environ.get("OUTPUT_DIR") or os.path.join(REPO, "output")      # Output folder

# Find the CPS extract anywhere under data/raw (.csv or .csv.gz).
hits = sorted(glob.glob(os.path.join(RAW, "**", "cps_taxsim_1980_1992.csv*"), recursive=True))
if not hits:
    raise SystemExit("ERROR: no cps_taxsim_1980_1992.csv under data/raw. See the top of this script.")
CPS_FILE = hits[0]


# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCSS":      999999,
    "INCDRT":      99999,
}

# TAXSIM numbers the states 1-51 in alphabetical order (DC after Delaware).
# The CPS uses FIPS codes, so we translate.  Example: FIPS 6
# (California) is the 5th state alphabetically -> TAXSIM state 5.
FIPS_CODES = [1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26,
              27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48,
              49, 50, 51, 53, 54, 55, 56]
TAXSIM_STATE = {fips: i + 1 for i, fips in enumerate(FIPS_CODES)}  # FIPS code -> TAXSIM number

# How to reach TAXSIM: NBER's ssh server, or a local copy if TAXSIM_EXE is set.
SSH = ["ssh", "-T", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
       "taxsim35@taxsimssh.nber.org"]
TAXSIM_EXE = os.environ.get("TAXSIM_EXE")     # optional: a local copy of TAXSIM


def run_taxsim(returns):
    """Match each row of TAXSIM output to its return number (taxsimid)."""
    result = subprocess.run([TAXSIM_EXE] if TAXSIM_EXE else SSH,
                            input=returns.to_csv(index=False),
                            capture_output=True, text=True, timeout=1800)
    lines = result.stdout.strip().splitlines()

    # Stop if the count is off (one header line + one line per return).
    if len(lines) != len(returns) + 1:
        raise SystemExit("ERROR: TAXSIM did not return one line per tax return. Its last lines:\n"
                         + "\n".join(lines[-5:]) + "\n" + result.stderr[-500:])

    # Turn the CSV text into a table, indexed by TAXSIM's return id (taxsimid).
    out = pd.DataFrame([line.split(",") for line in lines[1:]], columns=lines[0].split(","))
    out = out.astype(float)
    out["taxsimid"] = out["taxsimid"].astype(int)
    return out.set_index("taxsimid")


# ----------------------------------------------------------------------------
# Step 1: Load the CPS extract
# ----------------------------------------------------------------------------

print(f"Loading {CPS_FILE} ...")
cps = pd.read_csv(CPS_FILE, low_memory=False)
cps = cps[cps["ASECFLAG"] == 1].copy()  # Keep only the annual ASEC rows (the income survey)

# The 1988-1991 surveys report unemployment benefits for 1987-1990.
ui_years = cps["YEAR"].between(1988, 1991)
if "INCUNEMP" not in cps:
    # Only a missing column triggers this lookup, not a blank on one row.
    # Match by person so a spouse's benefits stay on that spouse's return.
    files = sorted(glob.glob(os.path.join(RAW, "**", "cps_poverty_1980_2023.csv*"), recursive=True))
    if not files:
        raise SystemExit("Missing unemployment amounts. Supply the poverty extract or include INCUNEMP in the TAXSIM extract.")
    keys = ["YEAR", "SERIAL", "PERNUM"]
    cols = keys + ["AGE", "INCUNEMP", "ASECFLAG"]
    if "CPSIDP" in cps:
        cols.append("CPSIDP")

    # Read only the columns we need and keep only the four survey years.
    parts = []
    for chunk in pd.read_csv(files[0], usecols=lambda name: name in cols, chunksize=200000):
        keep = chunk["YEAR"].between(1988, 1991) & (chunk["ASECFLAG"] == 1)
        if keep.any():
            parts.append(chunk.loc[keep].copy())
    if not parts:
        raise SystemExit("No 1988-1991 ASEC records in the poverty extract.")
    ui = pd.concat(parts, ignore_index=True)
    check = ["AGE"]
    if "CPSIDP" in ui:
        check.append("CPSIDP")
    matched = cps.loc[ui_years, keys + check].merge(
        ui, on=keys, how="left", validate="one_to_one", indicator=True, sort=False)
    if not matched["_merge"].eq("both").all():
        raise SystemExit("Unmatched people in the poverty extract. Check YEAR, SERIAL and PERNUM.")
    for col in check:
        if not matched[col + "_x"].eq(matched[col + "_y"]).all():
            raise SystemExit(f"Person mismatch between extracts: {col}. Check the ASEC samples.")
    cps.loc[ui_years, "INCUNEMP"] = matched["INCUNEMP"].to_numpy()

# A zero before income year 1987 means the amount is inseparable from
# other payments.  It does not imply that no one received benefits.
cps.loc[~ui_years, "INCUNEMP"] = 0
NIU_CODES["INCUNEMP"] = 999999

# Blank values and "not in universe" codes become 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0


# ----------------------------------------------------------------------------
# Step 2: Build each year's tax returns and run TAXSIM
# ----------------------------------------------------------------------------
# Each survey year asks about the year before (the 1980 survey = 1979 income).

rows = []  # One table of taxes per year, stacked at the end
for survey_year in range(1980, 1992):           # income years 1979-1990
    income_year = survey_year - 1
    people = cps[cps["YEAR"] == survey_year].copy()  # Everyone in this survey year

    # ID, age, family-link and state columns as whole numbers (blank -> 0).
    # SPLOC, MOMLOC, POPLOC = person number of the spouse, mother, father (0 = none here).
    for col in ["SERIAL", "PERNUM", "AGE", "SPLOC", "MOMLOC", "POPLOC", "STATEFIP"]:
        people[col] = people[col].fillna(0).astype(int)

    # ---- income on each person ----
    # Before the 1988 survey we use INCDRT once, in otherprop.  Dividends
    # were taxed as ordinary income before 2003.  In later surveys we put
    # INCDIVID in dividends and INCRENT in otherprop.  We keep losses in
    # otherprop and self-employment, but floor the other amounts at zero.
    pre_1988 = survey_year < 1988
    people["wages"]     = people["INCWAGE"].clip(lower=0)
    people["selfemp"]   = people["INCBUS"] + people["INCFARM"]      # Business + farm income
    people["dividends"] = 0.0 if pre_1988 else people["INCDIVID"].clip(lower=0)
    people["interest"]  = people["INCINT"].clip(lower=0)
    people["otherprop"] = people["INCDRT"] if pre_1988 else people["INCRENT"]
    people["pensions"]  = people["INCRETIR"].clip(lower=0)
    people["socsec"]    = people["INCSS"].clip(lower=0)
    # The AGI proxy is for assigning dependents only.  It excludes
    # unemployment benefits and Social Security, which was mostly
    # untaxed in these years.  TAXSIM calculates AGI separately.
    people["agi"] = (people["wages"] + people["selfemp"] + people["dividends"]
                     + people["interest"] + people["otherprop"] + people["pensions"])

    # ---- who is a dependent, and whose return each person is on ----
    # Under our rule a teenage parent cannot be a dependent if their
    # child lives here.  MOMLOC and POPLOC identify the child's parents.
    mothers = people.loc[people["MOMLOC"] > 0, ["SERIAL", "MOMLOC"]].rename(columns={"MOMLOC": "PERNUM"})
    fathers = people.loc[people["POPLOC"] > 0, ["SERIAL", "POPLOC"]].rename(columns={"POPLOC": "PERNUM"})
    parents = pd.concat([mothers, fathers]).drop_duplicates()  # Each parent once per household
    parents["has_child_here"] = True
    people = people.merge(parents, on=["SERIAL", "PERNUM"], how="left")
    people["has_child_here"] = people["has_child_here"].eq(True)  # Blank (not a parent) -> False

    # The spouse with the lower person number identifies a joint return.
    # Example: husband is person 1 and wife is person 2 -> both on return 1.
    # We add the two spouses' AGI proxies before comparing returns.
    people["own_return"] = np.where(people["SPLOC"] > 0,
                                    np.minimum(people["PERNUM"], people["SPLOC"]),
                                    people["PERNUM"])
    people["return_agi"] = people.groupby(["SERIAL", "own_return"])["agi"].transform("sum")
    people["age_15_up"]  = people["AGE"] >= 15   # Our cutoff for nondependent filers

    # Look up each parent's return, its AGI proxy and the age indicator.
    mom = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "MOMLOC", "own_return": "mom_return", "return_agi": "mom_agi", "age_15_up": "mom_files"})
    dad = people[["SERIAL", "PERNUM", "own_return", "return_agi", "age_15_up"]].rename(columns={
        "PERNUM": "POPLOC", "own_return": "dad_return", "return_agi": "dad_agi", "age_15_up": "dad_files"})
    people = people.merge(mom, on=["SERIAL", "MOMLOC"], how="left")
    people = people.merge(dad, on=["SERIAL", "POPLOC"], how="left")
    mom_files = people["mom_files"].eq(True)   # True if the mother is here and files
    dad_files = people["dad_files"].eq(True)   # True if the father is here and files

    # Use the only filing parent or the parents' joint return.  For two
    # separate returns we choose the higher AGI proxy, with ties going
    # to the mother.
    # Example: mother's AGI $20,000, father's $35,000, not married ->
    # the child goes on the father's return.
    use_dad = dad_files & (~mom_files | (people["dad_agi"] > people["mom_agi"]))
    people["parent_return"] = np.where(use_dad, people["dad_return"], people["mom_return"])

    # A zero in SPLOC means no spouse in the household.  We do not infer
    # marital status beyond what the household links show.
    people["dependent"] = ((people["AGE"] < 19) & (people["SPLOC"] == 0)
                           & (mom_files | dad_files) & ~people["has_child_here"])
    people["filer"] = ~people["dependent"] & (people["AGE"] >= 15)
    # return_id = the return each person is on (dependents: the parent's).
    people["return_id"] = np.where(people["dependent"], people["parent_return"], people["own_return"])

    # Split filers into the person the return is named after ("first") and
    # their spouse, and add up the income TAXSIM takes per return, not per person.
    filers = people[people["filer"]]
    first  = filers[filers["PERNUM"] == filers["return_id"]].set_index(["SERIAL", "return_id"])
    spouse = filers[filers["PERNUM"] != filers["return_id"]].set_index(["SERIAL", "return_id"])
    summed = filers.groupby(["SERIAL", "return_id"])[["dividends", "interest", "otherprop", "pensions", "socsec"]].sum()

    # Dependents on each return: how many, and the ages of the youngest three
    # (TAXSIM's age1-age3 boxes).
    kids = people[people["dependent"]].copy()
    kids["age"] = kids["AGE"].clip(lower=1)                    # TAXSIM: code infants as 1
    kids = kids.sort_values("age")                             # Youngest first
    kids["order"] = kids.groupby(["SERIAL", "return_id"]).cumcount() + 1  # 1 = youngest on the return
    kid_count = kids.groupby(["SERIAL", "return_id"]).size()
    kid_ages  = kids[kids["order"] <= 3].pivot_table(index=["SERIAL", "return_id"], columns="order", values="age")

    # ---- one row per return, in TAXSIM's input format ----
    # TAXSIM column names:
    #   mstat        1 = single or head of household, 2 = joint, 8 = dependent
    #   page, sage   ages of the primary filer and spouse
    #   depx         number of dependents
    #   p-, s-       primary filer, spouse
    #   intrec       interest
    #   gssi         Social Security
    returns = pd.DataFrame(index=first.index)
    returns["year"]      = income_year
    returns["state"]     = first["STATEFIP"].map(TAXSIM_STATE)
    returns["mstat"]     = np.where(returns.index.isin(spouse.index), 2, 1)  # Joint if a spouse is on it
    returns["page"]      = first["AGE"]
    returns["sage"]      = spouse["AGE"].reindex(returns.index).fillna(0)
    returns["depx"]      = kid_count.reindex(returns.index).fillna(0)
    for n in [1, 2, 3]:
        # Age of the nth youngest dependent (0 if there isn't one).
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
    # TAXSIM expects gross unemployment benefits separately for each filer.
    # Example: if only the spouse received $800, pui is 0 and sui is 800.
    returns["pui"]       = first["INCUNEMP"]
    returns["sui"]       = spouse["INCUNEMP"].reindex(returns.index).fillna(0)
    returns = returns.round(2).reset_index()   # Round to cents.  SERIAL and return_id become columns

    # ---- dependents' own returns ----
    # The parent still counts the child in depx.  The child's own tax goes
    # under the child's person number so the family pays it only once in
    # our calculation.  Unlike the state share script, we include children
    # whose only income was unemployment compensation.
    # Example: a 17-year-old with $6,000 of wages -> one mstat 8 return
    # with pwages = 6,000.
    dep_rows = []
    for _, kid in people[people["dependent"]].iterrows():
        # A loss also qualifies as a nonzero amount.
        has_income = (kid["wages"] != 0 or kid["selfemp"] != 0 or kid["dividends"] != 0
                      or kid["interest"] != 0 or kid["otherprop"] != 0
                      or kid["pensions"] != 0 or kid["socsec"] != 0 or kid["INCUNEMP"] != 0)
        if not has_income:
            continue
        dep_rows.append({
            "SERIAL":    kid["SERIAL"],
            "return_id": kid["PERNUM"],      # their own person number
            "year":      income_year,
            "state":     TAXSIM_STATE[kid["STATEFIP"]],
            "mstat":     8,                  # 8 = dependent taxpayer
            "page":      kid["AGE"],
            "sage":      0, "depx": 0, "age1": 0, "age2": 0, "age3": 0,  # No spouse or dependents
            "pwages":    kid["wages"],    "swages": 0,
            "psemp":     kid["selfemp"],  "ssemp":  0,
            "dividends": kid["dividends"],
            "intrec":    kid["interest"],
            "otherprop": kid["otherprop"],
            "pensions":  kid["pensions"],
            "gssi":      kid["socsec"],
            # A dependent's benefits belong on their own return, not the parent's.
            "pui":       kid["INCUNEMP"], "sui": 0,
        })
    # Add the dependents' returns below the regular ones, same columns.
    if dep_rows:
        returns = pd.concat([returns, pd.DataFrame(dep_rows)[returns.columns].round(2)], ignore_index=True)
    # TAXSIM wants whole numbers in these columns.
    for col in ["year", "state", "mstat", "page", "sage", "depx", "age1", "age2", "age3"]:
        returns[col] = returns[col].astype(int)
    returns.insert(0, "taxsimid", np.arange(1, len(returns) + 1))  # Return id: 1, 2, 3, ...

    # Every dollar of unemployment benefits reported by filers and
    # dependents should appear once across the two TAXSIM fields.
    reported = people.loc[people["filer"] | people["dependent"], "INCUNEMP"].sum()
    if reported != returns["pui"].sum() + returns["sui"].sum():
        raise SystemExit(f"Unemployment benefits do not reconcile in {income_year}.")

    # ---- TAXSIM ----
    # Send the returns (without our own ID columns) and match the taxes back by taxsimid.
    tax = run_taxsim(returns.drop(columns=["SERIAL", "return_id"]))
    returns["fed_tax"]     = returns["taxsimid"].map(tax["fiitax"])
    returns["state_tax"]   = returns["taxsimid"].map(tax["siitax"])
    returns["payroll_tax"] = returns["taxsimid"].map(tax["tfica"])
    if returns[["fed_tax", "state_tax", "payroll_tax"]].isna().any().any():
        raise SystemExit(f"ERROR: TAXSIM returned no tax for some {income_year} returns.")

    # Label each return by survey year and the person it's named after, so the
    # poverty script can match it to CPS people (YEAR, SERIAL, PERNUM).
    returns["YEAR"] = survey_year
    returns = returns.rename(columns={"return_id": "PERNUM"})
    rows.append(returns[["YEAR", "SERIAL", "PERNUM", "fed_tax", "state_tax", "payroll_tax"]])
    print(f"  {income_year}: {len(returns):,} returns, average federal tax ${returns['fed_tax'].mean():,.0f}, "
          f"returns with negative federal tax {(returns['fed_tax'] < 0).mean():.1%}")


# ----------------------------------------------------------------------------
# Step 3: Save
# ----------------------------------------------------------------------------

out = pd.concat(rows)  # All years in one table
out.to_csv(os.path.join(OUT, "taxsim_poverty_taxes_1979_1990.csv"), index=False)
print(f"Saved {len(out):,} returns to output/taxsim_poverty_taxes_1979_1990.csv")
