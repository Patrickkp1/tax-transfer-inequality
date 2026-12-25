"""
Table A5 adjusts the dollar amounts in A4 for differences in household
size.  We keep the original prices for 1979 and 2022.

Example: a quintile averages $60,000 in income and four people per
household.  What goes in A5?  We divide $60,000 by the square root
of four and report $30,000.  Dividing by four would give $15,000
per person instead.

Because A4 reports averages, we can't adjust each household's income
for its own size and then take the average of those adjusted amounts.

For each quintile, CBO Table 1 gives us both people and households.
For the top 1%, we know the rounded household count but not the number
of people.  We estimate it as 1% of the full population.  We leave out
the smaller IRS groups because several returns can come from one
household.

Run appendix_group_tables_v7.py first.  Outputs (in output/):
appendix_table_A5_size_adjusted.csv and .md.
"""

import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("No output folder found. Run the panels first.")
    ROOT = parent
OUT = os.path.join(ROOT, "output")
CBO_T1 = os.path.join(ROOT, "data", "raw", "cbo",
                      "households_ranked_by_market_inc_table_01_demographics_1979_2022.csv")

YEARS = [1979, 2022]
GROUPS = ["Bottom", "Second", "Middle", "Fourth", "Top", "Top 1 percent"]
LABEL = {"Bottom": "Bottom quintile", "Second": "Second quintile", "Middle": "Middle quintile",
         "Fourth": "Fourth quintile", "Top": "Top quintile", "Top 1 percent": "Top 1 percent"}
CBO_NAME = {"Bottom": "lowest_quintile", "Second": "second_quintile", "Middle": "middle_quintile",
            "Fourth": "fourth_quintile", "Top": "highest_quintile", "Top 1 percent": "top_1_percent"}
DOLLAR_COLUMNS = [("earned", "Earned income"), ("govt_transfers", "Government transfers"),
                  ("priv_transfers", "Private transfers"), ("income_before_taxes", "Income before taxes"),
                  ("taxes", "Federal, state and local taxes"),
                  ("income_after_taxes_transfers", "Income after taxes and transfers")]

a4 = pd.read_csv(os.path.join(OUT, "appendix_table_A4_summary.csv"))
cbo = pd.read_csv(CBO_T1)
cbo = cbo[cbo.household_type == "all_households"]


def cbo_value(year, group, column):
    """Read a cell from CBO Table 1 and flag a missing group or year."""
    hit = cbo[(cbo.year == year) & (cbo.income_group == group)]
    if hit.empty:
        raise SystemExit(f"ERROR: CBO Table 1 has no {group} row for {year}.")
    return float(hit.iloc[0][column])


rows = []
for year in YEARS:
    for g in GROUPS:
        households = cbo_value(year, CBO_NAME[g], "num_households")
        if g == "Top 1 percent":
            # The 1% refers to people.  Taking 1% of households instead
            # would force this group to have the national average size.
            people = 0.01 * cbo_value(year, "all_quintiles", "num_people")
        else:
            people = cbo_value(year, CBO_NAME[g], "num_people")
        size = people / households

        hit = a4[(a4.year == year) & (a4.group == g)]
        if hit.empty:
            raise SystemExit(f"ERROR: Table A4 has no {g} row for {year}. Run appendix_group_tables_v7.py first.")
        a4_row = hit.iloc[0]
        # Use the full people-to-households ratio for the adjustment.
        # Only the size printed in the table gets rounded to two decimals.
        row = {"year": year, "group": g, "people_per_household": round(size, 2)}
        for col, _ in DOLLAR_COLUMNS:
            row[col] = round(a4_row[col] / np.sqrt(size))
        rows.append(row)

a5 = pd.DataFrame(rows)
a5.to_csv(os.path.join(OUT, "appendix_table_A5_size_adjusted.csv"), index=False)

# Readers can reproduce the last row from the numbers on the page.
# Use the entire top fifth, not the top 1% immediately above the ratio.
lines = ["# Table A5. Size-adjusted income, transfers and taxes in current dollars", "",
         "Group mean dollars divided by the square root of mean household size, not the mean of individually adjusted amounts. "
         "Top 1% size is approximate: 1% of all people divided by the rounded household count.", ""]
header = ["People per household"] + [label for _, label in DOLLAR_COLUMNS]
for year in YEARS:
    t = a5[a5.year == year]
    lines += [f"## {year}", "", "| Group | " + " | ".join(header) + " |", "|---|" + "---:|" * len(header)]
    for _, r in t.iterrows():
        cells = [f"{r.people_per_household:.2f}"] + [f"{r[c]:,.0f}" for c, _ in DOLLAR_COLUMNS]
        lines.append(f"| {LABEL[r.group]} | " + " | ".join(cells) + " |")
    top, bottom = t[t.group == "Top"].iloc[0], t[t.group == "Bottom"].iloc[0]
    ratio = [f"{top.people_per_household / bottom.people_per_household:.1f}×"]
    ratio += [f"{top[c] / bottom[c]:.1f}×" for c, _ in DOLLAR_COLUMNS]
    lines += ["| Top to bottom quintile | " + " | ".join(ratio) + " |", ""]
with open(os.path.join(OUT, "appendix_table_A5_size_adjusted.md"), "w") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
