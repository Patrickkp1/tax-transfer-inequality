"""
state_income_tax_taxsim_v3.py
=============================

v3 changes (vs v2)
------------------
1. Quintiles are assigned with pd.cut, as in the earned income script.
   No change to the output.

v2 changes (vs v1)
------------------
1. Dependents per return are capped at 15, the most TAXSIM accepts.  A few
   large CPS households (one 1983 return had 18) made TAXSIM stop.  The
   cap changes the tax on only those few returns.
2. Removes the pandas FutureWarning messages; results are unchanged.

Who paid state income tax in 1979-1991, by quintile.

Why this script exists
----------------------
The CPS has a state income tax variable (STATETAX, from the Census Bureau's
tax model) only from income year 1991 on.  For 1979-1990 this script
computes each household's state income tax with NBER TAXSIM, which holds
every state's income tax law back to 1977, and saves each quintile's share
of the total.  tax_distribution_panel_v13.py reads the result.

    Feenberg and Coutts (1993), "An Introduction to the TAXSIM Model",
    Journal of Policy Analysis and Management 12(1): 189-194.
    https://taxsim.nber.org/taxsim35/

Input: a second IPUMS CPS extract
---------------------------------
Save it as data/raw/cps_taxsim_1980_1992.csv.

    Samples    ASEC 1980 through 1992 (income years 1979-1991)
    Variables  YEAR SERIAL PERNUM ASECWTH STATEFIP AGE SPLOC MOMLOC POPLOC
               INCWAGE INCBUS INCFARM INCSS INCRETIR INCINT INCDIVID INCRENT
               INCDRT

Method
------
1. Tax units.  A married couple living together (SPLOC) files one joint
   return.  Every other person aged 15 or older files alone.  A dependent is
   an unmarried person under 19 who lives with a parent (MOMLOC / POPLOC)
   and has no child of their own in the household; dependents go on the
   mother's return (the father's if there is no mother).  Dependents' own
   income is left out.  Children under 15 with no parent in the household
   are on no return.
2. TAXSIM inputs.  Wages, self-employment (business + farm), interest,
   dividends, rent, pensions and Social Security, plus the state, year,
   ages and number of dependents.  Before the 1988 survey dividends, rent
   and trust income are one variable (INCDRT) and go in as dividends.
   The CPS has no capital gains or itemized deductions, so those are zero.
   Unemployment benefits are left out in every year because the CPS did not
   report them separately before 1988.
3. Each return is sent to the NBER TAXSIM server (version 35), which sends
   back the state income tax (siitax).  Refundable credits come back as
   negative tax and are kept.
4. Returns are added up to households.  Households are ranked the same way
   as in the other scripts (income divided by the square root of household
   size, 20% of people in each quintile).
5. Output: each quintile's share of state income tax, 1979-1991.

The tax panel does not use these shares directly.  It uses how they change
from year to year and ties them to the CPS STATETAX shares in 1991, the one
year both exist (see tax_distribution_panel_v13.py).

Running it
----------
Needs an internet connection and ssh (built into macOS).  About 100,000
returns per year take roughly 40 seconds each, so the script runs for
about ten minutes.  To run TAXSIM on your own computer instead, download
the program from https://taxsim.nber.org/taxsim35/low-level-local.html and
set the environment variable TAXSIM_EXE to its path.

Output: output/state_income_tax_shares_taxsim.csv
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

matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", "cps_taxsim*.csv"), recursive=True))
if not matches:
    raise SystemExit("ERROR: no cps_taxsim*.csv under data/raw. See the top of this script "
                     "for the IPUMS extract to make.")
CPS_FILE = matches[-1]

INCOME_YEARS = range(1979, 1992)
QUINTILES    = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCSS":      999999,
    "INCDRT":      99999,
}

# Same benefit rate the other scripts use to rank households.
ECEC_RATE = 0.216

# TAXSIM numbers the states 1-51 in alphabetical order (DC after Delaware).
# FIPS codes are in the same order with gaps, so the TAXSIM code is the
# position of the FIPS code in this list.
FIPS_CODES = [1, 2, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26,
              27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 44, 45, 46, 47, 48,
              49, 50, 51, 53, 54, 55, 56]
TAXSIM_STATE = {fips: i + 1 for i, fips in enumerate(FIPS_CODES)}


# ----------------------------------------------------------------------------
# Step 1: Load the CPS extract
# ----------------------------------------------------------------------------

print(f"Loading {CPS_FILE} ...")
cps = pd.read_csv(CPS_FILE, low_memory=False)

NEEDED = ["YEAR", "SERIAL", "PERNUM", "ASECWTH", "STATEFIP", "AGE", "SPLOC", "MOMLOC", "POPLOC"]
missing = [c for c in NEEDED + list(NIU_CODES) if c not in cps.columns]
if missing:
    raise SystemExit(f"ERROR: the TAXSIM extract is missing {missing}.")

if "ASECFLAG" in cps.columns:           # keep ASEC records only
    cps = cps[cps["ASECFLAG"] == 1].copy()

# A blank means the variable was not collected that year, so it becomes 0.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
for col in NEEDED:
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)

unknown_states = sorted(set(cps["STATEFIP"].astype(int)) - set(TAXSIM_STATE))
if unknown_states:
    raise SystemExit(f"ERROR: STATEFIP codes {unknown_states} are not states.")


# ----------------------------------------------------------------------------
# Step 2: TAXSIM helper
# ----------------------------------------------------------------------------

TAXSIM_EXE = os.environ.get("TAXSIM_EXE")
SSH = ["ssh", "-T", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
       "taxsim35@taxsimssh.nber.org"]


def run_taxsim(returns):
    """Send a table of tax returns to TAXSIM; get back state tax by taxsimid."""
    result = subprocess.run([TAXSIM_EXE] if TAXSIM_EXE else SSH,
                            input=returns.to_csv(index=False),
                            capture_output=True, text=True, timeout=1800)
    lines = result.stdout.strip().splitlines()
    if len(lines) != len(returns) + 1:
        raise SystemExit("ERROR: TAXSIM did not return one line per tax return. Its last lines:\n"
                         + "\n".join(lines[-5:]) + "\n" + result.stderr[-500:])
    out = pd.DataFrame([line.split(",") for line in lines[1:]], columns=lines[0].split(","))
    return pd.Series(out["siitax"].astype(float).values,
                     index=out["taxsimid"].astype(float).astype(int).values)


# ----------------------------------------------------------------------------
# Step 3: Build tax returns, run TAXSIM, rank households -- year by year
# ----------------------------------------------------------------------------

rows = []

for income_year in INCOME_YEARS:
    survey_year = income_year + 1          # the ASEC asks about last year
    people = cps[cps["YEAR"] == survey_year].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {survey_year}.")
    for col in ["SERIAL", "PERNUM", "AGE", "SPLOC", "MOMLOC", "POPLOC", "STATEFIP"]:
        people[col] = people[col].astype(int)

    # ---- who is a dependent, and whose return each person is on ----
    mothers = people.loc[people["MOMLOC"] > 0, ["SERIAL", "MOMLOC"]].rename(columns={"MOMLOC": "PERNUM"})
    fathers = people.loc[people["POPLOC"] > 0, ["SERIAL", "POPLOC"]].rename(columns={"POPLOC": "PERNUM"})
    parents = pd.concat([mothers, fathers]).drop_duplicates()
    parents["has_child_here"] = True
    people = people.merge(parents, on=["SERIAL", "PERNUM"], how="left")
    people["has_child_here"] = people["has_child_here"].eq(True)

    people["parent"] = np.where(people["MOMLOC"] > 0, people["MOMLOC"], people["POPLOC"])
    people["dependent"] = ((people["AGE"] < 19) & (people["SPLOC"] == 0)
                           & (people["parent"] > 0) & ~people["has_child_here"])
    people["filer"] = ~people["dependent"] & (people["AGE"] >= 15)

    # A return is named after the person on it with the lowest person number.
    people["own_return"] = np.where(people["SPLOC"] > 0,
                                    np.minimum(people["PERNUM"], people["SPLOC"]),
                                    people["PERNUM"])
    parent_return = people[["SERIAL", "PERNUM", "own_return", "filer"]].rename(
        columns={"PERNUM": "parent", "own_return": "parent_return", "filer": "parent_files"})
    people = people.merge(parent_return, on=["SERIAL", "parent"], how="left")
    people["dependent"] &= people["parent_files"].eq(True)
    people["return_id"] = np.where(people["dependent"], people["parent_return"], people["own_return"])

    # ---- income on each return ----
    pre_1988 = survey_year < 1988
    people["wages"]     = people["INCWAGE"].clip(lower=0)
    people["selfemp"]   = people["INCBUS"] + people["INCFARM"]
    people["dividends"] = (people["INCDRT"] if pre_1988 else people["INCDIVID"]).clip(lower=0)
    people["interest"]  = people["INCINT"].clip(lower=0)
    people["rent"]      = 0.0 if pre_1988 else people["INCRENT"]
    people["pensions"]  = people["INCRETIR"].clip(lower=0)
    people["socsec"]    = people["INCSS"].clip(lower=0)

    filers  = people[people["filer"]]
    first   = filers[filers["PERNUM"] == filers["return_id"]].set_index(["SERIAL", "return_id"])
    spouse  = filers[filers["PERNUM"] != filers["return_id"]].set_index(["SERIAL", "return_id"])
    summed  = filers.groupby(["SERIAL", "return_id"])[["dividends", "interest", "rent", "pensions", "socsec"]].sum()

    kids = people[people["dependent"]].copy()
    kids["age"] = kids["AGE"].clip(lower=1)                    # TAXSIM: code infants as 1
    kids = kids.sort_values("age")
    kids["order"] = kids.groupby(["SERIAL", "return_id"]).cumcount() + 1
    kid_count = kids.groupby(["SERIAL", "return_id"]).size()
    kid_ages  = kids[kids["order"] <= 3].pivot_table(index=["SERIAL", "return_id"], columns="order", values="age")

    returns = pd.DataFrame(index=first.index)
    returns["year"]      = income_year
    returns["state"]     = first["STATEFIP"].map(TAXSIM_STATE)
    returns["mstat"]     = np.where(returns.index.isin(spouse.index), 2, 1)   # 2 = joint, 1 = single or head of household
    returns["page"]      = first["AGE"]
    returns["sage"]      = spouse["AGE"].reindex(returns.index).fillna(0)
    returns["depx"]      = kid_count.reindex(returns.index).fillna(0).clip(upper=15)   # TAXSIM maximum
    for n in [1, 2, 3]:
        ages = kid_ages[n] if n in kid_ages.columns else pd.Series(dtype=float)
        returns[f"age{n}"] = ages.reindex(returns.index).fillna(0)
    returns["pwages"]    = first["wages"]
    returns["swages"]    = spouse["wages"].reindex(returns.index).fillna(0)
    returns["psemp"]     = first["selfemp"]
    returns["ssemp"]     = spouse["selfemp"].reindex(returns.index).fillna(0)
    returns["dividends"] = summed["dividends"]
    returns["intrec"]    = summed["interest"]
    returns["otherprop"] = summed["rent"]
    returns["pensions"]  = summed["pensions"]
    returns["gssi"]      = summed["socsec"]
    returns = returns.round(2).reset_index()
    for col in ["year", "state", "mstat", "page", "sage", "depx", "age1", "age2", "age3"]:
        returns[col] = returns[col].astype(int)
    returns.insert(0, "taxsimid", np.arange(1, len(returns) + 1))

    # ---- TAXSIM ----
    state_tax = run_taxsim(returns.drop(columns=["SERIAL", "return_id"]))
    returns["state_tax"] = returns["taxsimid"].map(state_tax)
    if returns["state_tax"].isna().any():
        raise SystemExit(f"ERROR: TAXSIM returned no tax for some {income_year} returns.")

    # ---- households: same ranking as the other scripts ----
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
