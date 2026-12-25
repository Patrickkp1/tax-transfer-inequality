"""
For every $100 the top 1% earned, how much went to taxes?

We plot two answers for 1979-2022.  One counts federal, state and local
taxes together.  The other uses the panel's federal subtotal, which
also includes state unemployment insurance deposits.  Neither measure
subtracts government benefits from taxes.

The all-tax line can sit above the top 1% rate in Figure A1 even when
the tax bills match.  Here we divide by earnings alone.  A1 adds both
government and private transfers to the denominator.  Example: $30 of
tax on $100 of earnings gives 30% here.  With $20 of transfers the same
tax bill gives 25% in A1.

Input: output/top_percentile_taxes_transfers_panel.csv
Output: output/fig_top1_effective_tax_rate.png
"""

import os
import pandas as pd
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("No output folder found. Run the panels first.")
    ROOT = parent
OUT = os.path.join(ROOT, "output")

p = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))
# Use the household series.  The smaller IRS groups report per return.
t = p[p.group == "Top 1 percent"].sort_values("income_year")
yr = t.income_year
# Dividing the two averages gives the same rate as dividing total
# taxes by total earnings for this group, apart from rounding.  An
# average of individual households' rates could differ.
all_rate = t.total_taxes / t.earned_income * 100
fed_rate = t.fed_total / t.earned_income * 100

fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(yr, all_rate, color="#1f3b73", lw=2.2, label="All taxes (federal, state and local)")
ax.plot(yr, fed_rate, color="#c0504d", lw=2.2, label="Federal subtotal (includes state UI deposits)")

# Read the endpoint labels from each series so they follow any panel revisions.
for s, c in [(all_rate, "#1f3b73"), (fed_rate, "#c0504d")]:
    for y in (1979, 2022):
        v = s[yr == y].iloc[0]
        ax.annotate(f"{v:.1f}%", (y, v), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=9, color=c)
ax.set_ylim(0, 50)
ax.set_xlim(1976.5, 2024)
ax.set_ylabel("Taxes as % of earned income")
ax.set_title("Effective tax rate of the top 1 percent, 1979–2022", fontsize=13, weight="bold")
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, loc="lower left")
fig.text(0.5, 0.015, "Taxes divided by earned income before transfers. The federal subtotal includes state unemployment insurance deposits.",
         ha="center", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.045, 1, 1))
fig.savefig(os.path.join(OUT, "fig_top1_effective_tax_rate.png"), dpi=200)
print(pd.DataFrame({"year": yr, "all": all_rate.round(1), "federal_subtotal_incl_state_ui": fed_rate.round(1)}).to_string(index=False))
