"""
Figures A1 and A2 use the same income panel but need different groups.

A1 compares average tax rates.  We divide taxes by earnings plus
government and private transfers.  Through the top 1% the amounts are
per household.  To the right of the divider they're per tax return.

The 1979 line stops at the top 1%.  On the 2000 line, hollow markers
show 2001 rates for the top 0.1%, 0.01% and 0.001%, whose series begin
that year.  We have a 2000 observation for the Top 400.  Their values
after 2014, including 2022, are estimates.

A2 tracks inequality in earnings, then adds transfers, then subtracts
taxes.  We give every household its group's mean income at each stage.
The resulting Gini captures differences across groups and misses the
spread among households inside each one.

Input: the top-group panel.  Outputs (in output/): two PNGs and
gini_coefficients.csv.
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("No output folder found. Run the panels first.")
    ROOT = parent
OUT = os.path.join(ROOT, "output")

GROUPS = ["Bottom", "Second", "Middle", "Fourth", "81-90 pctile", "91-95 pctile", "96-99 pctile", "Top 1 percent"]
XLAB = ["Bottom\nquintile", "Second\nquintile", "Middle\nquintile", "Fourth\nquintile",
        "P80–90", "P90–95", "P95–99", "Top 1%"]

# For A2, replace the top fifth with its four parts so each household
# counts once.  Leave out the IRS rows because they count tax returns.
p = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))
p = p[p.group.isin(GROUPS)].copy()
p["before_tax"] = p.earned_income + p.govt_transfers + p.priv_transfers
p["tax_rate"] = p.total_taxes / p.before_tax * 100

# A1 can show overlapping groups because we compare their rates
# without adding their incomes or taxes together.
TOP = ["Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent", "Top 400 returns"]
NEW_SERIES = ["Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent"]   # start in 2001
ALL = GROUPS + TOP
XALL = XLAB + ["Top 0.1%", "Top 0.01%", "Top\n0.001%", "Top 400\nreturns"]
q = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))
q["tax_rate"] = q.total_taxes / (q.earned_income + q.govt_transfers + q.priv_transfers) * 100
rate = q.set_index(["income_year", "group"]).tax_rate

def line(year):
    """Return group positions, rates and a flag for each hollow marker.

    Only the three IRS percentile groups borrow a year.  Missing
    groups elsewhere contribute no point, not a zero rate.
    """
    xs, ys, hollow = [], [], []
    for i, grp in enumerate(ALL):
        y = year
        if year == 2000 and grp in NEW_SERIES:
            y = 2001
        if (y, grp) in rate.index:
            xs.append(i); ys.append(rate[(y, grp)]); hollow.append(y != year)
    return xs, ys, hollow

STYLE = {1979: ("#8c8c8c", ":", "s"), 2000: ("#4a6fa5", "--", "^"), 2022: ("#000000", "-", "o")}
fig, ax = plt.subplots(figsize=(10.5, 5.8))
ax.axvspan(7.5, len(ALL) - 0.5, color="#ececec", zorder=0)
# The divider sits just after the top 1%, which is still per household.
ax.axvline(7.5, color="#999", lw=0.8)
ax.text(3.5, 0.94, "Per household", transform=ax.get_xaxis_transform(), ha="center", color="#555")
ax.text(9.5, 0.94, "Per tax return", transform=ax.get_xaxis_transform(), ha="center", color="#555")
for year, (c, ls, mk) in STYLE.items():
    xs, ys, hollow = line(year)
    ax.plot(xs, ys, color=c, ls=ls, lw=2)
    for x, y, h in zip(xs, ys, hollow):
        ax.plot(x, y, marker=mk, ms=6, color=c, mfc="white" if h else c)
    ax.annotate(str(year), (xs[-1], ys[-1]), xytext=(10, {1979: 0, 2000: -9, 2022: 9}[year]),
                textcoords="offset points", va="center", fontsize=11, weight="bold", color=c)
ax.set_xticks(range(len(ALL)), XALL, fontsize=8.5)
ax.set_xlim(-0.4, len(ALL) - 0.1)
ax.set_ylim(0, max(52, rate.max() * 1.17))
ax.set_ylabel("Average tax rate (%)")
ax.set_xlabel("Income group")
ax.set_title("Average tax rate by income group, 1979, 2000 and 2022", fontsize=13, weight="bold")
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.5, 0.012, "Taxes ÷ (earned income + government and private transfers). Hollow markers use 2001 on the 2000 line.\n"
         "1979 ends at the top 1%. Top 400 figures after 2014, including 2022, are estimates.", ha="center", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.07, 1, 1))
fig.savefig(os.path.join(OUT, "fig_tax_rate_by_group_1979_2000_2022.png"), dpi=200)

# Figure A2
def gini(n, income):
    """Weight each group mean by the number of households it represents."""
    # Sort at each stage.  Adding benefits or subtracting taxes can
    # change which group has the lower average income.
    order = np.argsort(income)
    n, income = np.asarray(n, float)[order], np.asarray(income, float)[order]
    pop = n / n.sum()
    inc = n * income / (n * income).sum()
    # Each stretch of the Lorenz curve covers one group's share of
    # households.  Its two heights are the income shares accumulated
    # before and after that group.  The trapezoid formula divides their
    # sum by two, but the Gini subtracts twice the area from one.
    # Those factors of two cancel.
    L = np.concatenate([[0], np.cumsum(inc)])
    return 1 - np.sum(pop * (L[:-1] + L[1:]))

rows = []
for year, t in p.groupby("income_year"):
    rows.append({"year": year,
                 "earned": gini(t.n_households, t.earned_income),
                 "earned_plus_transfers": gini(t.n_households, t.before_tax),
                 "after_taxes_transfers": gini(t.n_households, t.income_after_transfers_taxes)})
g = pd.DataFrame(rows).round(3)
g.to_csv(os.path.join(OUT, "gini_coefficients.csv"), index=False)

fig, ax = plt.subplots(figsize=(9, 5.5))
LINES = [("earned", "Earned income", "#8c8c8c", "-", 0.53),
         ("earned_plus_transfers", "Earned income plus transfers", "#8c8c8c", "--", 0.41),
         ("after_taxes_transfers", "Income after taxes and transfers", "#000000", "-", 0.235)]
for col, lab, c, ls, dy in LINES:   # dy = label height
    ax.plot(g.year, g[col], color=c, ls=ls, lw=2.2)
    ax.text(1980, dy, lab, fontsize=10, weight="bold", color=c)
ax.set_ylim(0, max(0.6, g.earned.max() + 0.035))
ax.set_yticks(np.arange(0, 0.61, 0.15))
ax.set_xlim(1978, 2023)
ax.set_ylabel("Gini coefficient")
ax.set_title("Gini coefficients, 1979–2022", fontsize=13, weight="bold")
ax.grid(axis="y", alpha=0.3)
ax.spines[["top", "right"]].set_visible(False)
fig.text(0.5, 0.01, "Computed from eight household groups (no inequality inside groups). "
         "Source: output/gini_coefficients.csv.", ha="center", fontsize=8, color="#555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(os.path.join(OUT, "fig_gini_coefficients.png"), dpi=200)

print(q[q.income_year.isin([1979, 2000, 2001, 2022])].pivot(index="group", columns="income_year", values="tax_rate").reindex(ALL).round(1))
print(g[g.year.isin([1979, 2000, 2019, 2022])])
