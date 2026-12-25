"""
download_cps_october.py
=======================

Downloads the CPS October School Enrollment Supplement (1994-2022) from
the Census API and saves two small summary files used by
transfer_distribution_panel_v21.py to split the public college subsidy
by income group.

  data/raw/cps_oct/cps_oct_households.csv
      year, income_code, households   (weighted count of households in
                                       each family income bracket)
  data/raw/cps_oct/cps_oct_public_college.csv
      year, income_code, students     (weighted count of people attending
                                       a public college or graduate school,
                                       by their household's income bracket)

Variables (Census API, cps/school/oct):
  PULINENO = 1        household reference person (one row per household)
  HRINTSTA = 1        interviewed household
  HWHHWGT             household weight
  HUFAMINC / HEFAMINC household family income bracket (1 = lowest)
  PEGRADE 13-18       attending college (13-16) or graduate school (17-18)
  PEPUBLIC = 1        public school
  PWSUPWGT            supplement person weight

College students living in dorms are listed at their parents' address in
the CPS, so they are counted in their parents' household.

A free Census API key goes in the CENSUS_API_KEY environment variable
(https://api.census.gov/data/key_signup.html).  The script also runs
without one for a small number of calls.

Run:  python src/download_cps_october.py
"""

import os
import time

import pandas as pd
import requests

YEARS = range(1994, 2023)
OUT_DIR = os.path.join(os.environ.get("DATA_ROOT", "data/raw"), "cps_oct")
KEY = os.environ.get("CENSUS_API_KEY", "")
os.makedirs(OUT_DIR, exist_ok=True)


def get(year, variables, filters):
    """One Census API call; returns a DataFrame of numbers."""
    url = f"https://api.census.gov/data/{year}/cps/school/oct"
    params = {"get": ",".join(variables), **filters}
    if KEY:
        params["key"] = KEY
    for attempt in range(3):
        reply = requests.get(url, params=params, timeout=120)
        if reply.status_code == 200:
            break
        time.sleep(5)
    else:
        raise SystemExit(f"ERROR: Census API failed for {year}: {reply.status_code} {reply.text[:200]}")
    rows = reply.json()
    table = pd.DataFrame(rows[1:], columns=rows[0])
    return table.apply(pd.to_numeric, errors="coerce")


household_rows = []
student_rows = []

for year in YEARS:
    # The income variable was renamed in 2010.
    income = "HUFAMINC" if year < 2010 else "HEFAMINC"

    homes = get(year, [income, "HWHHWGT"], {"PULINENO": "1", "HRINTSTA": "1"})
    homes = homes[homes[income] > 0]              # drop blank / refused
    by_bracket = homes.groupby(income)["HWHHWGT"].sum()
    for code, weight in by_bracket.items():
        household_rows.append({"year": year, "income_code": int(code), "households": weight})

    people = get(year, [income, "PEGRADE", "PWSUPWGT"], {"PEPUBLIC": "1"})
    people = people[(people["PEGRADE"] >= 13) & (people["PEGRADE"] <= 18) & (people[income] > 0)]
    by_bracket = people.groupby(income)["PWSUPWGT"].sum()
    for code, weight in by_bracket.items():
        student_rows.append({"year": year, "income_code": int(code), "students": weight})

    print(f"{year}: {len(homes):,} households, {len(people):,} public college students")

pd.DataFrame(household_rows).to_csv(os.path.join(OUT_DIR, "cps_oct_households.csv"), index=False)
pd.DataFrame(student_rows).to_csv(os.path.join(OUT_DIR, "cps_oct_public_college.csv"), index=False)
print(f"Saved to {OUT_DIR}")
