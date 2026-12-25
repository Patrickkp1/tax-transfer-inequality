"""
sensitivity_table_v4.py
=======================

How much do the headline results move when one measurement choice changes?
Run last, after every panel script.

Table 1 (output/sensitivity_table.csv)
--------------------------------------
Top quintile / Bottom quintile, income after taxes and transfers, in 1979
and 2022, under each change:

    Baseline                    per household, as in the paper
    Size-adjusted               income / square root of household size
    Per person                  income / household size
    Medicaid at 50% of cost     Finkelstein, Hendren and Luttmer (2019,
    Medicaid at 20% of cost     Journal of Political Economy 127(6)) estimate
                                that recipients value Medicaid at $0.5-$1.2
                                per dollar of its net cost, which is about
                                $0.2-$0.5 per dollar the government spends;
                                the rest pays for care the uninsured would
                                otherwise have received without paying.
    No Medicaid or Medicare     both left out of income entirely (a floor:
                                cash and near-cash only)
    CPS sampling error          95% range from re-drawing the CPS sample

CPS sampling error: households are re-drawn with replacement 300 times
(a bootstrap).  Each time, households are re-ranked and the CPS part of
earned income (wages, self-employment, interest, dividends, rent) is
recomputed.  Everything from CBO, BEA, OMB and Census is held fixed, as are
private transfers.  The range ignores that the CPS samples households in
clusters, so the true range is somewhat wider.  It measures sampling error
only.  Under-reporting is a different problem: CPS wages already add up to
96-99% of the national total, and transfers and taxes are scaled to
administrative totals.

Table 2 (output/sensitivity_table_top_groups.csv)
-------------------------------------------------
Two assumptions that affect only the groups inside the top quintile, 2022:

    State and local taxes proportional to income
        instead of following ITEP's rates by income group.  Shown for the
        net tax rate of the Top 1 percent and the Top 400 returns.
    Top 400 returns, 2015-2022
        IRS stopped publishing these after 2014, so they are estimated from
        the top 0.001%.  The range uses the lowest and highest relationship
        between the two groups' federal income tax rates in 2001-2014
        instead of the typical one.

Neither changes the quintile ratios in Table 1.

v3 change: quintiles are assigned with pd.cut, as in the earned income
script.  No change to the output.

v2 change: earned income now includes the business property tax (income
panel v8), so it is taken out again when we recover each group's CBO market
income or AGI.  That tax follows capital income, not ITEP, so it stays out
of the proportional test.
"""

import os
import glob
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

QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]
YEARS     = [1979, 2022]

BOOTSTRAP_DRAWS = 300
ECEC_RATE       = 0.216                                              # as in the earned income script
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
}


def read_output(filename):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: {path} not found. Run the panel scripts first.")
    return pd.read_csv(path)


# ----------------------------------------------------------------------------
# Step 1: Load the panels
# ----------------------------------------------------------------------------

income = read_output("income_after_taxes_transfers_panel.csv")
if "iat_per_person" not in income.columns:
    raise SystemExit("ERROR: run income_after_taxes_transfers_panel_v10.py first (per-person columns missing).")
income = income[income["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])

transfers = read_output("transfer_distribution_panel.csv")
transfers["quintile"] = transfers["quintile"].str.capitalize()
transfers = transfers[transfers["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])


def ratio(values, year):
    """Top quintile / Bottom quintile in one year."""
    return float(values[(year, "Top")] / values[(year, "Bottom")])


after    = income["iat"]
medicaid = transfers["medicaid_chip"]
medicare = transfers["medicare"]

checks = [
    ("Baseline (per household)",        after),
    ("Size-adjusted (÷ √ size)",        income["iat_size_adjusted"]),
    ("Per person",                      income["iat_per_person"]),
    ("Medicaid counted at 50% of cost", after - 0.5 * medicaid),
    ("Medicaid counted at 20% of cost", after - 0.8 * medicaid),
    ("No Medicaid or Medicare",         after - medicaid - medicare),
]
table1 = [{"check": name, **{f"ratio_{y}": round(ratio(values, y), 2) for y in YEARS}}
          for name, values in checks]


# ----------------------------------------------------------------------------
# Step 2: CPS sampling error (bootstrap)
# ----------------------------------------------------------------------------

print("Loading CPS ASEC extract for the sampling-error range...")
PENSION_2019_ON = ["INCPEN1", "INCPEN2", "INCRANN", "INCRET1", "INCRET2"]
columns = ["YEAR", "SERIAL", "ASECWTH"] + list(NIU_CODES)
cps_files = sorted(glob.glob(os.path.join(DATA_ROOT, "**", "cps_00015.csv"), recursive=True))
if not cps_files:
    raise SystemExit(f"ERROR: cps_00015.csv not found under {DATA_ROOT}")
cps = pd.read_csv(cps_files[0], usecols=lambda c: c in columns + ["ASECFLAG"] + PENSION_2019_ON, low_memory=False)
if "ASECFLAG" in cps.columns:
    cps = cps[cps["ASECFLAG"] == 1]
cps = cps[cps["YEAR"].isin([y + 1 for y in YEARS])].copy()
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# Pension and retirement income for ranking, as in the earned income script.
if all(c in cps.columns for c in PENSION_2019_ON):
    rebuilt = pd.Series(0.0, index=cps.index)
    for col in PENSION_2019_ON:
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)
        rebuilt += values.where(values < 9999999, 0)
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]


def cps_earned(hh):
    """CPS part of earned income per household by quintile: wages
    + interest, dividends and rent.  Ranking as in the earned income script."""
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # Midpoint 0-0.2 sorts into quintile 0 (bottom), 0.2-0.4 -> 1, ..., 0.8-1 -> 4 (top).
    # Same pd.cut as the earned income script; numbered 0-4 to match the five slots below.
    quintile = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[0, 1, 2, 3, 4],              # group numbers
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)
    weight   = hh["weight"].groupby(quintile).sum()
    labor    = (hh["labor"]   * hh["weight"]).groupby(quintile).sum() / weight
    capital  = (hh["capital"] * hh["weight"]).groupby(quintile).sum() / weight
    return labor.values + capital.values


rng = np.random.default_rng(1979)
sampling = {}

for year in YEARS:
    people = cps[cps["YEAR"] == year + 1].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {year + 1}.")
    if year + 1 < 1988:
        people["capital"] = people["INCDRT"] + people["INCINT"]
    else:
        people["capital"] = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
    people["proxy"] = people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)

    hh = people.groupby("SERIAL").agg(weight=("ASECWTH", "first"), labor=("labor", "sum"),
                                      capital=("capital", "sum"), proxy=("proxy", "sum"),
                                      pension=("INCRETIR", "sum"), n_persons=("YEAR", "size"))
    hh = hh[hh["weight"] > 0].reset_index(drop=True)
    hh["size_adjusted"] = (hh["labor"] + hh["proxy"] + hh["pension"] + hh["capital"]) / np.sqrt(hh["n_persons"])

    base = cps_earned(hh)
    earned_base = np.array([income["earned"][(year, q)] for q in QUINTILES], dtype=float)
    after_base  = np.array([income["iat"][(year, q)]    for q in QUINTILES], dtype=float)

    earned_ratios, after_ratios = [], []
    for _ in range(BOOTSTRAP_DRAWS):
        draw   = hh.iloc[rng.integers(0, len(hh), len(hh))]
        change = cps_earned(draw) - base
        earned_ratios.append((earned_base[4] + change[4]) / (earned_base[0] + change[0]))
        after_ratios.append((after_base[4] + change[4]) / (after_base[0] + change[0]))
    sampling[year] = {"earned": np.percentile(earned_ratios, [2.5, 97.5]),
                      "after":  np.percentile(after_ratios,  [2.5, 97.5])}
    print(f"  {year}: {len(hh):,} households, {BOOTSTRAP_DRAWS} draws")

table1.append({"check": "CPS sampling error, low end of 95% range",
               **{f"ratio_{y}": round(float(sampling[y]["after"][0]), 2) for y in YEARS}})
table1.append({"check": "CPS sampling error, high end of 95% range",
               **{f"ratio_{y}": round(float(sampling[y]["after"][1]), 2) for y in YEARS}})

table1 = pd.DataFrame(table1)
table1["change_1979_to_2022"] = (table1["ratio_2022"] - table1["ratio_1979"]).round(2)
table1.to_csv(os.path.join(OUTPUT_DIR, "sensitivity_table.csv"), index=False)

print("\nTable 1.  Top quintile / Bottom quintile, income after taxes and transfers")
print(table1.to_string(index=False))
print("\nEarned income ratio (before taxes and transfers), baseline and CPS sampling range:")
for year in YEARS:
    low, high = sampling[year]["earned"]
    print(f"  {year}: {ratio(income['earned'], year):.1f}x   (95% range {low:.1f}x to {high:.1f}x)")


# ----------------------------------------------------------------------------
# Step 3: Assumptions inside the top quintile (2022)
# ----------------------------------------------------------------------------

top = read_output("top_percentile_taxes_transfers_panel.csv").set_index(["income_year", "group"])
SL_ITEMS   = ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]     # the items that follow ITEP
# (business property tax and state corporate tax follow capital income, so they are not here)


def net_tax_rate(row, total_taxes):
    return (total_taxes - row["govt_transfers"] - row["priv_transfers"]) / row["earned_income"] * 100


year   = 2022
quint  = top.loc[(year, "Top")]

# The top script measures each group's income with CBO market income (CBO
# groups) or adjusted gross income (IRS groups).  Recover both from the panel.
INSIDE_TOP = ["81-90 pctile", "91-95 pctile", "96-99 pctile", "Top 1 percent"]


def yardstick_income(row):
    if row["source"] == "CBO households":
        return row["earned_income"] - row["sl_corporate"] - row["sl_business_property"]
    return row["earned_income"] - row["fed_corporate"] - row["sl_corporate"] - row["sl_business_property"]


inside = top.loc[[(year, g) for g in INSIDE_TOP]]
inside_income  = inside.apply(yardstick_income, axis=1)
average_income = (inside_income * inside["n_households"]).sum() / inside["n_households"].sum()

table2 = []
for group in ["Top 1 percent", "Top 400 returns"]:
    row = top.loc[(year, group)]
    proportional = quint[SL_ITEMS].sum() * yardstick_income(row) / average_income
    table2.append({
        "group":       group,
        "assumption":  "State and local taxes proportional to income (no ITEP rates)",
        "measure":     "net tax rate, % of earned income",
        "baseline":    round(net_tax_rate(row, row["total_taxes"]), 1),
        "alternative": round(net_tax_rate(row, row["total_taxes"] - row[SL_ITEMS].sum() + proportional), 1),
        "alternative_high": np.nan,
    })

# Top 400 returns: federal income tax rate relative to the top 0.001%, 2001-2014
published = [y for y in range(2001, 2015) if (y, "Top 400 returns") in top.index and (y, "Top 0.001 percent") in top.index]
rate = lambda y, g: top.loc[(y, g), "fed_pit"] / top.loc[(y, g), "earned_income"]
relative = np.array([rate(y, "Top 400 returns") / rate(y, "Top 0.001 percent") for y in published])
row = top.loc[(year, "Top 400 returns")]
low, high = (rate(year, "Top 0.001 percent") * k * 100 for k in (relative.min(), relative.max()))
baseline_rate = rate(year, "Top 400 returns") * 100
table2.append({
    "group":       "Top 400 returns",
    "assumption":  "2022 estimate: lowest and highest 2001-2014 relationship to the top 0.001%",
    "measure":     "federal income tax, % of earned income",
    "baseline":    round(baseline_rate, 1),
    "alternative": round(low, 1),
    "alternative_high": round(high, 1),
})
baseline_net = net_tax_rate(row, row["total_taxes"])
table2.append({
    "group":       "Top 400 returns",
    "assumption":  "2022 estimate: lowest and highest 2001-2014 relationship to the top 0.001%",
    "measure":     "net tax rate, % of earned income",
    "baseline":    round(baseline_net, 1),
    "alternative": round(baseline_net + low - baseline_rate, 1),
    "alternative_high": round(baseline_net + high - baseline_rate, 1),
})

table2 = pd.DataFrame(table2)
table2.to_csv(os.path.join(OUTPUT_DIR, "sensitivity_table_top_groups.csv"), index=False)
print("\nTable 2.  Assumptions inside the top quintile, 2022")
print(table2.to_string(index=False))
print(f"\nSaved sensitivity_table.csv and sensitivity_table_top_groups.csv to {OUTPUT_DIR}")
