"""
Table 4: How much of the change in inequality from 1979 to 2022 do we
assign to earnings, transfers, tax rates and the share of households in
each group?

We start with 1979 and replace one input at a time with its 2022 value.
The order matters. For example, changing a tax rate has a different dollar
effect before and after earnings change. We try all 24 orders and average
each input's contribution. This is a Shapley decomposition, not a test of
what caused the changes.

We do this twice: once for the ratio of the top and bottom fifths' average
incomes and once for the Gini across eight household groups. Group sizes
affect the Gini but do not enter the ratio of two group averages directly.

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
    """Prepare the four inputs for one year using the groups needed for this measure."""
    t = p[p.income_year == year].set_index("group")
    # For the Gini we replace the top quintile with its four parts.
    t = t.loc[groups]
    # We express earnings and transfers relative to average earnings in that
    # year. This lets us combine years without mixing 1979 and 2022 dollars.
    avg = np.average(t.earned_income, weights=t.n_households)
    # Income includes private receipts. The tax rate here is gross taxes
    # divided by income including transfers, not the net tax rate.
    transfers = t.govt_transfers + t.priv_transfers
    return {"earned": t.earned_income / avg,
            "transfers": transfers / avg,
            "taxes": t.total_taxes / (t.earned_income + transfers),
            "composition": t.n_households}

def iat(pc):
    """Apply the selected tax rates to earnings plus government and private transfers."""
    return (pc["earned"] + pc["transfers"]) * (1 - pc["taxes"])

def gini(n, income):
    """Measure inequality between groups, treating each household as earning its group mean."""
    # Sort anew after each swap. Group means can change rank.
    order = np.argsort(income.values)
    n, income = n.values[order].astype(float), income.values[order]
    pop = n / n.sum()
    # Reading from lowest to highest income, we track the share of income
    # received so far. The Gini compares that path with equal income for all.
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
        """Use 2022 values only for the inputs named in from_2022."""
        # As an example: with only "taxes" selected, 1979 incomes face 2022 tax rates.
        pc = {k: (end[k] if k in from_2022 else base[k]) for k in PIECES}
        return measure(pc)

    shapley = dict.fromkeys(PIECES, 0.0)
    orders = list(permutations(PIECES))
    for order in orders:
        # Start each order back in 1979. Record the change just before and after each swap.
        done = set()
        for k in order:
            shapley[k] += (value(done | {k}) - value(done)) / len(orders)
            done.add(k)
    v0, v1 = value(set()), value(set(PIECES))
    # The four contributions must add up to the observed difference, even if some are negative.
    if not np.isclose(sum(shapley.values()), v1 - v0):
        raise SystemExit(f"Contributions do not reconcile for {name}.")
    rows.append({"measure": name, "value_1979": v0, "value_2022": v1, "change": v1 - v0,
                 **{f"from_{k}": shapley[k] for k in PIECES},
                 **{f"pct_{k}": 100 * shapley[k] / (v1 - v0) for k in PIECES}})

d = pd.DataFrame(rows).round(8)
d.to_csv(os.path.join(OUT, "inequality_decomposition.csv"), index=False)
print(d.T.to_string())
