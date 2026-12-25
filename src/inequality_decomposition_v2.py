"""
Table 4 divides the change in inequality from 1979 to 2022 among
four inputs: earnings, transfers, effective tax rates and the share
of households in each group.  Both measures use income after taxes
and transfers.

Suppose we replace 1979 tax rates with 2022 rates.  How much the
income gap moves depends on which year's income we tax.  An extra
percentage point costs $100 on $10,000 but $1,000 on $100,000.

Rather than pick one order, we try all 24 ways to replace the four
inputs.  We record how much each replacement changes the result and
average those changes across orders.  This is a Shapley decomposition.
It accounts for the observed change without establishing what caused it.

Household counts matter for the Gini because they determine how much
weight each of the eight group averages gets.  We split the top fifth
into four groups, but still miss differences within each group.  For
the top-to-bottom ratio we use the two quintile averages directly.
Changing the counts alone leaves that ratio unchanged.

Input: output/top_percentile_taxes_transfers_panel.csv
Output: output/inequality_decomposition.csv
"""

import os
from itertools import permutations
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("No output folder found. Run the panels first.")
    ROOT = parent
OUT = os.path.join(ROOT, "output")

Y0, Y1 = 1979, 2022
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]
GINI_GROUPS = ["Bottom", "Second", "Middle", "Fourth", "81-90 pctile", "91-95 pctile", "96-99 pctile", "Top 1 percent"]
PIECES = ["earned", "transfers", "taxes", "composition"]

p = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))

def pieces(year, groups):
    """Build the four inputs for one year and one choice of income groups."""
    t = p[p.income_year == year].set_index("group")
    # The top quintile row uses survey earnings.  Its four subgroups use
    # CBO market income, so their weighted mean need not match that row.
    t = t.loc[groups]
    # Set mean earnings to one in each year.  Both inequality measures
    # ignore a common change of scale, and we can now combine inputs
    # without treating a 1979 dollar as equal to a 2022 dollar.
    avg = np.average(t.earned_income, weights=t.n_households)
    # The rate applies to all income before tax.  We include both kinds
    # of transfers in that income and keep the full tax bill on top.
    transfers = t.govt_transfers + t.priv_transfers
    return {"earned": t.earned_income / avg,
            "transfers": transfers / avg,
            "taxes": t.total_taxes / (t.earned_income + transfers),
            "composition": t.n_households}

def iat(pc):
    """Return what each group keeps under this combination of incomes and rates."""
    return (pc["earned"] + pc["transfers"]) * (1 - pc["taxes"])

def gini(n, income):
    """Compute the Gini as if every household had its group's mean income."""
    # The original ranking may no longer hold under this mix of years.
    order = np.argsort(income.values)
    n, income = n.values[order].astype(float), income.values[order]
    pop = n / n.sum()
    # L traces the cumulative share of income from the poorest group to
    # the richest.  The Gini is twice the area between this Lorenz curve
    # and the line of equality.
    L = np.concatenate([[0], np.cumsum(n * income / (n * income).sum())])
    return 1 - np.sum(pop * (L[:-1] + L[1:]))

MEASURES = {
    "top_to_bottom_ratio": (QUINTILES, lambda pc: iat(pc)["Top"] / iat(pc)["Bottom"]),
    "gini": (GINI_GROUPS, lambda pc: gini(pc["composition"], iat(pc))),
}

rows = []
for name, (groups, measure) in MEASURES.items():
    base, end = pieces(Y0, groups), pieces(Y1, groups)

    def value(from_2022):
        """Evaluate one mix of the two years.

        Example: selecting only "taxes" applies the 2022 group rates
        to 1979 incomes and leaves the 1979 household weights in place.
        """
        pc = {k: (end[k] if k in from_2022 else base[k]) for k in PIECES}
        return measure(pc)

    shapley = dict.fromkeys(PIECES, 0.0)
    orders = list(permutations(PIECES))
    for order in orders:
        # Start over in 1979 for each order.  Comparing the result just
        # before and just after each swap isolates its contribution in
        # that particular order.
        done = set()
        for k in order:
            shapley[k] += (value(done | {k}) - value(done)) / len(orders)
            done.add(k)
    v0, v1 = value(set()), value(set(PIECES))
    # Contributions can offset one another.  They must still add up
    # to the observed change.  A negative percentage below means the
    # input moved the measure against the overall trend.
    if not np.isclose(sum(shapley.values()), v1 - v0):
        raise SystemExit(f"Contributions do not reconcile for {name}.")
    rows.append({"measure": name, "value_1979": v0, "value_2022": v1, "change": v1 - v0,
                 **{f"from_{k}": shapley[k] for k in PIECES},
                 **{f"pct_{k}": 100 * shapley[k] / (v1 - v0) for k in PIECES}})

d = pd.DataFrame(rows).round(8)
d.to_csv(os.path.join(OUT, "inequality_decomposition.csv"), index=False)
print(d.T.to_string())
