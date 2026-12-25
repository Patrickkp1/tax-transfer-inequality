"""
Table 4: How much of the change in inequality from 1979 to 2022 do we
assign to earnings, transfers, tax rates and the share of households in
each group?

We start from 1979 and swap in one input at a time at its 2022 value.
The order matters.  Example: a tax rate change moves more dollars after
earnings have grown than before.  So we try all 24 orders and average each
input's contribution.  This is a Shapley decomposition.  It splits the
change into pieces but doesn't test what caused it.

We do this for two measures: the top-to-bottom quintile ratio of average
income, and the Gini across eight household groups.  Group sizes matter
for the Gini but cancel out of the ratio, so composition contributes zero
to the ratio.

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
    # For the Gini, the top quintile is replaced by its four parts.
    t = t.loc[groups]
    # Earnings and transfers are divided by that year's average earnings, so
    # 1979 and 2022 inputs can be mixed without a price index.
    avg = np.average(t.earned_income, weights=t.n_households)
    # Transfers include private ones.  The tax rate is total taxes divided by
    # earnings plus transfers.  It isn't net of benefits.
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
    # Sort again every time, because a swap can change the groups' order.
    order = np.argsort(income.values)
    n, income = n.values[order].astype(float), income.values[order]
    pop = n / n.sum()
    # Going from lowest to highest income, L is the share of income received
    # so far (the Lorenz curve).  The Gini measures how far it falls below
    # the equal-income line.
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
        # Example: with only "taxes" selected, 1979 incomes face 2022 tax rates.
        pc = {k: (end[k] if k in from_2022 else base[k]) for k in PIECES}
        return measure(pc)

    shapley = dict.fromkeys(PIECES, 0.0)
    orders = list(permutations(PIECES))
    for order in orders:
        # Each order starts from 1979.  An input's contribution is the change its swap causes.
        done = set()
        for k in order:
            shapley[k] += (value(done | {k}) - value(done)) / len(orders)
            done.add(k)
    v0, v1 = value(set()), value(set(PIECES))
    # The four contributions (some may be negative) must add up to the total change.
    if not np.isclose(sum(shapley.values()), v1 - v0):
        raise SystemExit(f"Contributions do not reconcile for {name}.")
    rows.append({"measure": name, "value_1979": v0, "value_2022": v1, "change": v1 - v0,
                 **{f"from_{k}": shapley[k] for k in PIECES},
                 **{f"pct_{k}": 100 * shapley[k] / (v1 - v0) for k in PIECES}})

d = pd.DataFrame(rows).round(8)
d.to_csv(os.path.join(OUT, "inequality_decomposition.csv"), index=False)
print(d.T.to_string())
