"""
Summary table: How much income did each group have before and after
taxes and transfers in 1979 and 2022?

We copy the averages from the top-group panel in each year's dollars.
The five quintiles and the top 1% are measured per household. The smaller
IRS groups are measured per tax return. These groups overlap, so adding
the rows would count some income more than once.

The final column shows income after taxes and transfers as a percentage
of earnings. The ratios below the table compare the top and bottom fifths.
We save group_summary_table.csv and group_summary_table.md in output/.
"""

import os
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("No output folder found. Run the panels first.")
    ROOT = parent
OUT = os.path.join(ROOT, "output")

YEARS = [1979, 2022]
GROUPS = [  # (panel name, label)
    ("Bottom", "Bottom quintile"),
    ("Second", "Second quintile"),
    ("Middle", "Middle quintile"),
    ("Fourth", "Fourth quintile"),
    ("Top", "Top quintile"),
    ("Top 1 percent", "  Top 1 percent"),
    ("Top 0.1 percent", "  Top 0.1 percent"),
    ("Top 0.01 percent", "  Top 0.01 percent"),
    ("Top 0.001 percent", "  Top 0.001 percent"),
    ("Top 400 returns", "  Top 400 tax returns"),
]
COLS = [  # (panel column, label)
    ("earned_income", "Earned income"),
    ("govt_transfers", "Government transfers"),
    ("priv_transfers", "Private transfers"),
    ("total_taxes", "Taxes"),
    ("income_after_transfers_taxes", "Income after taxes and transfers"),
    ("iat_pct_earned", "After taxes and transfers, % of earned"),
]

panel = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))

rows = []
for year in YEARS:
    for name, label in GROUPS:
        hit = panel[(panel.income_year == year) & (panel.group == name)]
        # The IRS series start after 1979. A missing group is not a group with zero income.
        if year == 1979 and name not in ["Bottom", "Second", "Middle", "Fourth", "Top", "Top 1 percent"]:
            continue
        if len(hit) != 1:
            raise SystemExit(f"Expected one row for {year}, {name}.")
        row = {"year": year, "group": label.strip()}
        row["unit"] = "household" if hit.iloc[0]["source"] == "CBO households" else "tax return"
        # Keep the estimate flag separate so the group name stays the same across years.
        row["top400_estimated"] = name == "Top 400 returns" and year > 2014
        for col, _ in COLS:
            row[col] = hit[col].iloc[0]
        rows.append(row)
table = pd.DataFrame(rows)
table.to_csv(os.path.join(OUT, "group_summary_table.csv"), index=False)

# ---------------------------------------------------------------- markdown
def fmt(value, col):
    """Format the last column as a percentage and the other amounts as dollars."""
    if col == "iat_pct_earned":
        return f"{value:,.0f}%"
    return f"${value:,.0f}"

lines = []
for year in YEARS:
    units = "per household" if year == 1979 else "per household through the top 1%; per tax return for smaller groups"
    lines.append(f"## {year} (current dollars {units})\n")
    lines.append("| Group | " + " | ".join(label for _, label in COLS) + " |")
    lines.append("|---|" + "---:|" * len(COLS))
    for _, label in GROUPS:
        hit = table[(table.year == year) & (table.group == label.strip())]
        if hit.empty:
            continue
        r = hit.iloc[0]
        name = label.strip() if not label.startswith("  ") else "&nbsp;&nbsp;" + label.strip()
        if r.top400_estimated:
            name += " (estimate)"
        lines.append(f"| {name} | " + " | ".join(fmt(r[c], c) for c, _ in COLS) + " |")
    # Use the numbers from the panel, not the rounded dollar amounts readers see in the table.
    bottom = table[(table.year == year) & (table.group == "Bottom quintile")].iloc[0]
    top = table[(table.year == year) & (table.group == "Top quintile")].iloc[0]
    lines.append(f"\nTop-to-bottom quintile ratio: earned income "
                 f"{top.earned_income / bottom.earned_income:.1f}×, after taxes and transfers "
                 f"{top.income_after_transfers_taxes / bottom.income_after_transfers_taxes:.1f}×.\n")
with open(os.path.join(OUT, "group_summary_table.md"), "w") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
