"""
Tables 1 and 2 test how much the results depend on choices we made
when building the income and tax panels.

Table 1 compares average income after taxes and transfers in the top
and bottom fifths in 1979 and 2022.  We first change how we account
for household size.  Then, back on a per-household basis, we count
Medicaid at half or a fifth of its cost.  The last valuation check
drops both Medicaid and Medicare.  Medicaid here includes CHIP and
state medical aid.  Other in-kind benefits stay in all three cases.

How much might the ratio move with a different survey sample?  We
draw 300 samples of Current Population Survey (CPS) households for
each year and report the middle 95% of the results.  Only the CPS
labor and investment amounts vary in the panel.  The range misses
reporting errors, clustering in the survey design and uncertainty
in the taxes, benefits and other inputs we hold fixed.

Table 2 looks inside the top fifth in 2022.  For four state and local
taxes, we replace ITEP's rates with one rate per tax proportional to
market income.  We compare net tax rates for the top 1% per household
and the Top 400 per return.  We keep the conversion based on adjusted
gross income (AGI) and the sales and property tax adjustments.

Separately, we ask how the Top 400 would look if their federal income
tax rate stood in the same relation to the top 0.001%'s rate as it
did at either extreme in 2001-2014.  These are two hypothetical cases,
not a confidence interval or a replacement for the panel estimate.

Inputs: the income, transfer and top-group panels, CPS ASEC, CBO Table 3,
IRS Table 4.1 and Top 400 Table 1, and PSZ's taxrates sheet.  We save
sensitivity_table.csv and sensitivity_table_top_groups.csv in output/
by default.  We print the sampling range for the earnings ratio separately.
"""

import os
import glob
import numpy as np
import pandas as pd


# File paths

HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start):
    """Walk up from this script to the folder that holds data/raw."""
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
ECEC_RATE       = 0.216  # Employer benefits as a share of compensation, for ranking only.
NIU_CODES = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM": 99999999,
    "INCRETIR": 99999999,
    "INCINT":    9999999, "INCDIVID":  9999999, "INCRENT":  9999999,
    "INCDRT":      99999,
}


def read_output(filename):
    """Read a panel or identify the file that still needs to be built."""
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise SystemExit(f"ERROR: {path} not found. Run the panel scripts first.")
    return pd.read_csv(path)


# Step 1: Load the panels

income = read_output("income_after_taxes_transfers_panel.csv")
if "iat_per_person" not in income.columns:
    raise SystemExit("ERROR: run income_after_taxes_transfers_panel_v11.py first (per-person columns missing).")
income = income[income["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])

transfers = read_output("transfer_distribution_panel.csv")
transfers["quintile"] = transfers["quintile"].str.capitalize()
transfers = transfers[transfers["quintile"].isin(QUINTILES)].set_index(["income_year", "quintile"])


def ratio(values, year):
    """Compare the top and bottom fifths under the same assumption and year."""
    return float(values[(year, "Top")] / values[(year, "Bottom")])

# We start with the full cost already in income.  Example: to count
# only $200 of a $1,000 Medicaid benefit, remove $800, not $200.

after    = income["iat"]
medicaid = transfers["medicaid_chip"]
medicare = transfers["medicare"]

checks = [
    ("Baseline (per household)",        after),
    ("Group mean income / √ mean household size",        income["iat_size_adjusted"]),
    ("Per person",                      income["iat_per_person"]),
    ("Medicaid counted at 50% of cost", after - 0.5 * medicaid),
    ("Medicaid counted at 20% of cost", after - 0.8 * medicaid),
    ("Exclude Medicaid/CHIP and Medicare",         after - medicaid - medicare),
]
# Subtract the unrounded ratios.  Example: a move from 4 to 5 adds
# one to the ratio.  We report 1, not the 25% growth rate.
table1 = []
for name, values in checks:
    first = ratio(values, 1979)
    last = ratio(values, 2022)
    table1.append({"check": name, "ratio_1979": first, "ratio_2022": last,
                   "change_1979_to_2022": last - first})


# Step 2: How much the ratios move when we redraw survey households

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
# We count missing or nonnumeric income as zero, as well as values at or
# above each field's "not in universe" code.  We give missing weights a
# value of zero and later exclude households with nonpositive weights.
for col, code in NIU_CODES.items():
    cps[col] = pd.to_numeric(cps[col], errors="coerce").fillna(0)
    cps.loc[cps[col] >= code, col] = 0
cps["ASECWTH"] = pd.to_numeric(cps["ASECWTH"], errors="coerce").fillna(0)

# From survey year 2019 on, we sum the five retirement fields for ranking
# if all five columns are present.  Otherwise we keep INCRETIR.
if all(c in cps.columns for c in PENSION_2019_ON):
    rebuilt = pd.Series(0.0, index=cps.index)
    for col in PENSION_2019_ON:
        values = pd.to_numeric(cps[col], errors="coerce").fillna(0)
        rebuilt += values.where(values < 9999999, 0)
    cps.loc[cps["YEAR"] >= 2019, "INCRETIR"] = rebuilt[cps["YEAR"] >= 2019]


def cps_earned(hh):
    """Rebuild quintiles and average labor plus investment income in each.

    Pensions and estimated employer benefits can move a household
    across a cutoff.  We use them to rank households but leave them
    out of the dollar change we pass back to the panel.
    """
    hh = hh.sort_values("size_adjusted", kind="mergesort")
    persons  = hh["weight"] * hh["n_persons"]
    midpoint = (persons.cumsum() - persons / 2) / persons.sum()
    # A household can span a cutoff.  Use the midpoint of the people
    # it represents so everyone in the household stays together.
    quintile = pd.cut(
        midpoint,
        bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0],   # edges of the five groups
        labels=[0, 1, 2, 3, 4],              # group numbers
        right=False,                         # 0.2 goes in group 1, not group 0
    ).astype(int)
    weight   = hh["weight"].groupby(quintile).sum()
    # People set the quintile edges.  Household weights give the average per household.
    labor    = (hh["labor"]   * hh["weight"]).groupby(quintile).sum() / weight
    capital  = (hh["capital"] * hh["weight"]).groupby(quintile).sum() / weight
    return labor.values + capital.values


# One random stream per year, so the two years' draws are independent and repeatable.
streams = np.random.SeedSequence(1979).spawn(2)
after_draws = {}
sampling = {}

for year, stream in zip(YEARS, streams):
    rng = np.random.default_rng(stream)
    # The survey asks about the previous calendar year, so 2022 income comes from the 2023 survey.
    people = cps[cps["YEAR"] == year + 1].copy()
    if people.empty:
        raise SystemExit(f"ERROR: no CPS ASEC records for survey year {year + 1}.")
    # Before the 1988 survey, INCDRT combines dividends, rent and trust income.
    if year + 1 < 1988:
        people["capital"] = people["INCDRT"] + people["INCINT"]
    else:
        people["capital"] = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]
    people["labor"] = people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
    people["proxy"] = people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)

    # Count everyone's income but take the household weight only once.
    # Summing the weights here would give larger families extra weight
    # again when we count people for the quintile cutoffs.
    hh = people.groupby("SERIAL").agg(weight=("ASECWTH", "first"), labor=("labor", "sum"),
                                      capital=("capital", "sum"), proxy=("proxy", "sum"),
                                      pension=("INCRETIR", "sum"), n_persons=("YEAR", "size"))
    hh = hh[hh["weight"] > 0].reset_index(drop=True)
    hh["size_adjusted"] = (hh["labor"] + hh["proxy"] + hh["pension"] + hh["capital"]) / np.sqrt(hh["n_persons"])

    base = cps_earned(hh)
    earned_base = np.array([income["earned"][(year, q)] for q in QUINTILES], dtype=float)
    after_base  = np.array([income["iat"][(year, q)]    for q in QUINTILES], dtype=float)

    # Draw whole households with replacement and equal chances.  The
    # survey weights enter when we rank and average, not when we draw.

    # Example: if the new CPS mean for the bottom fifth rises by $200,
    # add $200 to both of its panel averages.  Replacing either average
    # with the CPS mean would discard income from other sources.
    earned_ratios, after_ratios = [], []
    for _ in range(BOOTSTRAP_DRAWS):
        draw   = hh.iloc[rng.integers(0, len(hh), len(hh))]
        change = cps_earned(draw) - base
        earned_ratios.append((earned_base[4] + change[4]) / (earned_base[0] + change[0]))
        after_ratios.append((after_base[4] + change[4]) / (after_base[0] + change[0]))
    after_draws[year] = np.array(after_ratios)
    sampling[year] = {"earned": np.percentile(earned_ratios, [2.5, 97.5]),
                      "after":  np.percentile(after_ratios,  [2.5, 97.5])}
    print(f"  {year}: {len(hh):,} households, {BOOTSTRAP_DRAWS} draws")

# Pair the two independent samples by draw number, not by household.
# Subtract the ratios within each pair, then take percentiles of the
# differences.  Subtracting the two annual lower bounds would answer
# a different question.
changes = after_draws[2022] - after_draws[1979]
bounds = np.percentile(changes, [2.5, 97.5])
for i, label in enumerate(["low", "high"]):
    table1.append({"check": f"CPS sampling error, {label} end of 95% range",
                   "ratio_1979": sampling[1979]["after"][i],
                   "ratio_2022": sampling[2022]["after"][i],
                   "change_1979_to_2022": bounds[i]})

table1 = pd.DataFrame(table1).round(2)
table1.to_csv(os.path.join(OUTPUT_DIR, "sensitivity_table.csv"), index=False)

print("\nTable 1.  Top quintile / Bottom quintile, income after taxes and transfers")
print(table1.to_string(index=False))
print("\nEarned income ratio (before taxes and transfers), baseline and CPS sampling range:")
for year in YEARS:
    low, high = sampling[year]["earned"]
    print(f"  {year}: {ratio(income['earned'], year):.1f}x   (95% range {low:.1f}x to {high:.1f}x)")


# Step 3: Assumptions inside the top quintile (2022)

top = read_output("top_percentile_taxes_transfers_panel.csv").set_index(["income_year", "group"])
SL_ITEMS   = ["sl_sales", "sl_income", "sl_property", "sl_mv_other"]     # the items that follow ITEP
# Leave business property and state and local corporate taxes alone.
# The panel allocates those by capital income rather than ITEP rates.


def net_tax_rate(row, total_taxes):
    """Subtract government benefits from taxes and divide by earnings."""
    return (total_taxes - row["govt_transfers"]) / row["earned_income"] * 100


year   = 2022
quint  = top.loc[(year, "Top")]

# Use the IRS files for AGI.  The panel adds items such as employer
# payroll taxes to earnings, so earnings and AGI aren't interchangeable.
def raw_file(pattern):
    """Find the source file used by the top-group panel."""
    paths = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern), recursive=True))
    if not paths:
        raise SystemExit(f"Missing {pattern} under {DATA_ROOT}")
    return paths[-1]


# Example: if the top 1% averages three times the market income of
# the top fifth, a common rate implies three times the tax per household.
# To get the top fifth's mean, weight its four groups by household count.
# An equal-weight average would give the top 1% too much influence.
groups = ["81-90 pctile", "91-95 pctile", "96-99 pctile", "Top 1 percent"]
cbo_names = ["percentiles_81_90", "percentiles_91_95", "percentiles_96_99", "top_1_percent"]
cbo = pd.read_csv(raw_file("households_ranked_by_market_inc_table_03_*_1979_*.csv"))
market = cbo[(cbo.year == year) & (cbo.household_type == "all_households")].set_index("income_group")
counts = top.loc[year].loc[groups, "n_households"]
average = np.average(market.loc[cbo_names, "market_inc"], weights=counts)
multiple = market.loc["top_1_percent", "market_inc"] / average
top1 = top.loc[(year, "Top 1 percent")]

# IRS Top 400, Table 1, column 4: total AGI of the Top 400, 2001-2014, in
# thousands of dollars.
# https://www.irs.gov/pub/irs-soi/14intop400.pdf
# IRS Table 4.1: AGI in millions.  Column 2 (counting from 0) is all
# returns and column 5 is the top 1%.
# https://www.irs.gov/pub/irs-soi/22in41ts.xls
agi_thousands = [52_439_444, 41_623_784, 52_496_648, 69_110_866, 85_565_478,
                 105_322_274, 137_903_411, 108_204_064, 80_966_919, 106_054_960,
                 87_938_355, 134_277_630, 105_973_516, 127_127_267]
irs = pd.read_excel(raw_file("*in41ts*.xls*"), header=None)
if "adjusted gross income (millions" not in str(irs.iloc[75, 0]).lower():
    raise SystemExit("Check the IRS Table 4.1 AGI block.")
agi = irs.iloc[76:98, [0, 2, 5]].astype(float).set_index(0)
if list(agi.index) != list(range(2001, 2023)):
    raise SystemExit("Check the years in IRS Table 4.1.")

# Divide the Top 400's AGI by 1,000 to put both IRS series in millions.
# Use the median of the annual shares, not a ratio of pooled totals.
shares = []
for y, amount in enumerate(agi_thousands, start=2001):
    shares.append(amount / 1000 / agi.loc[y, 2])
# Top 400 AGI per return = 2022 total AGI x median share / 400.  Top 1% AGI
# per household = top 1% AGI / top 1% households.  Both in dollars.
agi400 = agi.loc[year, 2] * np.median(shares) * 1e6 / 400
agi1 = agi.loc[year, 5] * 1e6 / top1["n_households"]

# The top panel scales the Top 400's sales and property taxes by PSZ's
# Top 400 / top 1% rate ratios, using 2019 (PSZ's last year) for 2022.
# We keep those ratios and use the revised top 1% amounts to recalculate
# the Top 400 amounts.
# https://gabriel-zucman.eu/files/PSZ2022AppendixTablesII(Distrib).xlsx
psz = pd.read_excel(raw_file("PSZ2022AppendixTablesII*.xlsx"), sheet_name="taxrates").set_index("year").loc[2019]
adjustment = {"sl_sales": psz.salestaxtop400 / psz.salestaxtop1,
              "sl_property": psz.proprestaxtop400 / psz.proprestaxtop1,
              "sl_income": 1, "sl_mv_other": 1}

table2 = []
for group in ["Top 1 percent", "Top 400 returns"]:
    row = top.loc[(year, group)]
    proportional = 0
    for item in SL_ITEMS:
        # Round each top 1% amount first, as the panel does before using it for the Top 400.
        amount = round(quint[item] * multiple)
        if group == "Top 400 returns":
            # Check that we can reproduce the original tax before changing
            # the rate.  Otherwise we'd be comparing two changes at once.
            expected = round(top1[item] / agi1 * agi400 * adjustment[item])
            if expected != row[item]:
                raise SystemExit(f"Top 400 baseline mismatch for {item}. Check the panel and inputs.")
            amount = round(amount / agi1 * agi400 * adjustment[item])
        proportional += amount
    table2.append({
        "group":       group,
        "assumption":  "2022: proportional rates in place of ITEP" + (" (Top 400 estimate)" if group == "Top 400 returns" else ""),
        "measure":     "net tax rate, % of earned income",
        "baseline":    round(net_tax_rate(row, row["total_taxes"]), 1),
        "alternative": round(net_tax_rate(row, row["total_taxes"] - row[SL_ITEMS].sum() + proportional), 1),
        "alternative_high": np.nan,
    })

# Compare rates within each published year, then take the smallest
# and largest ratios.  We apply those multiples to the 2022 rate for
# the top 0.001%, rather than reusing old Top 400 rates directly.
published = range(2001, 2015)  # Fixed years, so a missing year raises an error instead of narrowing the range.
rate = lambda y, g: top.loc[(y, g), "fed_pit"] / top.loc[(y, g), "earned_income"]
relative = np.array([rate(y, "Top 400 returns") / rate(y, "Top 0.001 percent") for y in published])
row = top.loc[(year, "Top 400 returns")]
low, high = (rate(year, "Top 0.001 percent") * k * 100 for k in (relative.min(), relative.max()))
baseline_rate = rate(year, "Top 400 returns") * 100
table2.append({
    "group":       "Top 400 returns",
    "assumption":  "2022 Top 400 stress test: 2001-2014 extremes relative to top 0.001%",
    "measure":     "federal income tax, % of earned income",
    "baseline":    round(baseline_rate, 1),
    "alternative": round(low, 1),
    "alternative_high": round(high, 1),
})
# Both rates divide by earnings.  With benefits and other taxes fixed,
# one extra point of federal income tax adds one point to net taxes.
baseline_net = net_tax_rate(row, row["total_taxes"])
table2.append({
    "group":       "Top 400 returns",
    "assumption":  "2022 Top 400 stress test: 2001-2014 extremes relative to top 0.001%",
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
