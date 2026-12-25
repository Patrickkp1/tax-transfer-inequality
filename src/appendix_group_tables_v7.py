"""
Tables A1 to A4 follow the same income calculation in 1979 and 2022.

Start with earnings (A1), add government benefits (A2) and private
transfers, then subtract taxes (A3).  Table A4 shows how the pieces
fit together.  We use each year's prices, so a dollar increase between
the two years need not mean a gain in purchasing power.

We report household averages for the five quintiles and the top 1%.
Don't add all six rows.  Every household in the top 1% already appears
in the top fifth.  For 2022, A4 also includes the smaller IRS groups,
where a single household can account for more than one tax return.
We report those averages per return and estimate the Top 400 figures.

Inputs: the earnings, transfer and top-group panels and CBO Tables 5 and 6.
Outputs (in output/): four CSV files and appendix_group_tables.md.
Table A5 reads the A4 CSV.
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
CBO_T5 = os.path.join(ROOT, "data", "raw", "cbo",
                      "households_ranked_by_market_inc_table_05_components_ibtt_1979_2022.csv")

YEARS = [1979, 2022]
QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]
TOP = ["Top 1 percent", "Top 0.1 percent", "Top 0.01 percent", "Top 0.001 percent", "Top 400 returns"]
LABEL = {"Bottom": "Bottom quintile", "Second": "Second quintile", "Middle": "Middle quintile",
         "Fourth": "Fourth quintile", "Top": "Top quintile", "Top 400 returns": "Top 400 tax returns"}

earned = pd.read_csv(os.path.join(OUT, "earned_income_panel.csv"))
transfers = pd.read_csv(os.path.join(OUT, "transfer_distribution_panel.csv"))
panel = pd.read_csv(os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv"))
cbo5 = pd.read_csv(CBO_T5)
cbo6 = pd.read_csv(CBO_T5.replace("table_05_components_ibtt", "table_06_components_means_tested_transfers"))

def panel_row(year, group):
    """Return the panel row for this group and year, or None if absent."""
    hit = panel[(panel.income_year == year) & (panel.group == group)]
    return None if hit.empty else hit.iloc[0]

# A1 earned income
# A1 draws on two panels.  The earnings panel gives us pay, benefits
# and investment income.  The top-group panel also counts corporate
# and business property taxes in earnings.  We show those amounts in
# their own columns so readers can see why the first three fall short
# of the total.

# Pay includes what employees put into retirement plans.  Benefits
# include pension income, employer health insurance, the employer's
# payroll taxes and other market income.
a1 = []
for year in YEARS:
    for q in QUINTILES:
        e = earned[(earned.income_year == year) & (earned.quintile_name == q)].iloc[0]
        p = panel_row(year, q)
        a1.append({"year": year, "group": q, "wages": e.wages, "employer_benefits": e.benefits,
                   "saving_investing": e.capital_income,
                   "corporate_tax": p.fed_corporate + p.sl_corporate,
                   "business_property_tax": p.sl_business_property, "total": p.earned_income})
    # The earnings panel stops at quintiles.  To split the top 1%'s
    # earnings across the same three columns, we turn to CBO Table 5.
    p = panel_row(year, "Top 1 percent")
    c = cbo5[(cbo5.household_type == "all_households") & (cbo5.income_group == "top_1_percent")
             & (cbo5.year == year)].iloc[0]
    # To match pay before deductions in the survey, we put employees'
    # retirement contributions back in wages.  Business income goes here
    # too, alongside self-employment income in the quintile rows.  We
    # count the employer's unemployment taxes as benefits.
    wages = c.wages + c.employee_contrib_deferred_comp + c.business_inc
    benefits = (c.employer_contrib_health_ins + c.employer_share_payroll_taxes + c.federal_unemployment_tax
                + c.other_market_inc)
    investing = (c.capital_gains + c.tax_exempt_interest + c.taxable_interest + c.positive_rental_inc
                 + c.dividends)
    corp = p.fed_corporate + p.sl_corporate
    rest = p.earned_income - corp - p.sl_business_property
    # CBO gives us the proportions.  The panel sets the dollar total.
    # We split only the amount left after taking out the two tax columns.
    parts = wages + benefits + investing
    a1.append({"year": year, "group": "Top 1 percent", "wages": rest * wages / parts,
               "employer_benefits": rest * benefits / parts, "saving_investing": rest * investing / parts,
               "corporate_tax": corp, "business_property_tax": p.sl_business_property,
               "total": p.earned_income})
a1 = pd.DataFrame(a1).round(0)

# A2 transfers
a2 = transfers[transfers.income_year.isin(YEARS) & (transfers.quintile != "average")].copy()
a2["group"] = a2.quintile.str.capitalize()
# A2 combines student loan subsidies with other federal benefits.
# Example: $900 from other programs plus a $50 subsidy appears as
# $950 in one column.  The federal total stays the same.
a2["other_fed"] = a2["other_fed"] + a2["student_loans"]
a2 = a2[["income_year", "group", "oasi", "ssdi", "medicare", "medicaid_fed", "snap", "other_fed",
         "total_fed", "medicaid_state", "state_local", "total_govt"]].rename(columns={"income_year": "year"})

# We know the top 1%'s total benefits but need a breakdown by program.
# Start with the top fifth's average for each program.  If CBO shows
# the top 1% receiving half as much per household, use half that
# average.  Keep the original amount if CBO's top-fifth average is
# missing or nonpositive.  Finally, multiply every estimate by the
# same factor to bring the sum back to the panel total.
cbo = cbo5.merge(cbo6, on=["household_type", "income_group", "year"])
cbo = cbo[cbo.household_type == "all_households"]
cbo["other"] = cbo.unemployment_insurance + cbo.workers_compensation + cbo.ssi + cbo.other_transfers
CBO_COL = {"oasi": "social_security", "ssdi": "social_security", "medicare": "medicare",
           "medicaid_fed": "medicaid_and_chip", "medicaid_state": "medicaid_and_chip", "snap": "snap",
           "other_fed": "other", "state_local": "other"}
PROGRAMS = list(CBO_COL)
rows = []
for year in YEARS:
    tq = a2[(a2.year == year) & (a2.group == "Top")].iloc[0]
    c1 = cbo[(cbo.year == year) & (cbo.income_group == "top_1_percent")].iloc[0]
    cq = cbo[(cbo.year == year) & (cbo.income_group == "highest_quintile")].iloc[0]
    raw = {p: tq[p] * (c1[CBO_COL[p]] / cq[CBO_COL[p]] if cq[CBO_COL[p]] > 0 else 1) for p in PROGRAMS}
    scale = panel_row(year, "Top 1 percent").govt_transfers / sum(raw.values())
    # Rounding each entry separately could leave A2 a few dollars off.
    # Round down first, then give one dollar each to the programs with
    # the largest leftover fractions until the row balances.
    exact = {p: raw[p] * scale for p in PROGRAMS}
    whole = {p: int(exact[p] // 1) for p in PROGRAMS}
    remaining = int(panel_row(year, "Top 1 percent").govt_transfers) - sum(whole.values())
    for p in sorted(PROGRAMS, key=lambda p: exact[p] - whole[p], reverse=True)[:remaining]:
        whole[p] += 1
    r = {"year": year, "group": "Top 1 percent", **whole}
    r["total_fed"] = sum(r[p] for p in PROGRAMS if p not in ("medicaid_state", "state_local"))
    r["total_govt"] = r["total_fed"] + r["medicaid_state"] + r["state_local"]
    rows.append(r)
a2 = pd.concat([a2, pd.DataFrame(rows)]).sort_values("year", kind="stable").reset_index(drop=True)

# Check for missing programs first.  Otherwise a sum that skips blanks
# could look right even when a benefit is missing.  Check the federal
# subtotal separately from the total across all levels of government.
federal = ["oasi", "ssdi", "medicare", "medicaid_fed", "snap", "other_fed"]
if a2[PROGRAMS].isna().any().any() or not (a2[federal].sum(axis=1) == a2.total_fed).all():
    raise SystemExit("Table A2: federal programs do not match Total federal.")
if not (a2.total_fed + a2.medicaid_state + a2.state_local == a2.total_govt).all():
    raise SystemExit("Table A2: government totals do not reconcile.")

# A3 has the household groups only.  A4 also has the IRS groups.  A group
# with no row for a year is skipped, not shown as zero.
a3, a4 = [], []
for year in YEARS:
    for g in QUINTILES + TOP:
        p = panel_row(year, g)
        if p is None:
            continue
        if g == "Top 1 percent" or g in QUINTILES:
            a3.append({"year": year, "group": g,
                       "fed_income": p.fed_pit, "fed_payroll": p.fed_payroll, "fed_corporate": p.fed_corporate,
                       "fed_other": p.fed_other, "fed_total": p.fed_total,
                       "sl_income": p.sl_income, "sl_sales": p.sl_sales, "sl_property": p.sl_property,
                       "sl_corporate": p.sl_corporate, "sl_business_property": p.sl_business_property,
                       "sl_other": p.sl_mv_other, "sl_total": p.sl_total,
                       "total_taxes": p.total_taxes})
        before = p.earned_income + p.govt_transfers + p.priv_transfers
        # The two percentages use different bases.  The tax rate includes
        # transfers in its denominator.  The last column compares what
        # households or filers keep with earnings alone.
        a4.append({"year": year, "group": g, "earned": p.earned_income, "govt_transfers": p.govt_transfers,
                   "priv_transfers": p.priv_transfers, "income_before_taxes": before,
                   "taxes": p.total_taxes, "income_after_taxes_transfers": p.income_after_transfers_taxes,
                   "taxes_pct_before": 100 * p.total_taxes / before,
                   "iat_pct_earned": 100 * p.income_after_transfers_taxes / p.earned_income})
a3, a4 = pd.DataFrame(a3), pd.DataFrame(a4).round(1)
# Keep group names stable so A5 can look them up directly.
a4["unit"] = a4.group.map(lambda g: "household" if g in QUINTILES + ["Top 1 percent"] else "tax return")
a4["top400_estimated"] = (a4.group == "Top 400 returns") & (a4.year > 2014)

for name, t in [("A1_earned_income", a1), ("A2_transfers", a2), ("A3_taxes", a3), ("A4_summary", a4)]:
    t.to_csv(os.path.join(OUT, f"appendix_table_{name}.csv"), index=False)

# Markdown tables
TABLES = [
    ("Table A1. Earned income per household", a1, [
        ("wages", "Wages and salaries, incl. self-employment"), ("employer_benefits", "Employer benefits and pension income"),
        ("saving_investing", "Income from saving and investing"), ("corporate_tax", "Corporate tax (imputed)"),
        ("business_property_tax", "Business property tax (imputed)"),
        ("total", "Total earned income")]),
    ("Table A2. Government transfers per household", a2, [
        ("oasi", "Social Security retirement and survivors"), ("ssdi", "Social Security disability"),
        ("medicare", "Medicare"), ("medicaid_fed", "Medicaid and CHIP, federal share"), ("snap", "SNAP"),
        ("other_fed", "Other federal incl. student loan subsidies"), ("total_fed", "Total federal"),
        ("medicaid_state", "Medicaid and CHIP, state share"), ("state_local", "Other state and local"),
        ("total_govt", "Total government transfers")]),
    ("Table A3. Taxes per household", a3, [
        ("fed_income", "Federal income"), ("fed_payroll", "Federal payroll"), ("fed_corporate", "Federal corporate"),
        ("fed_other", "Other federal"), ("fed_total", "Total federal"), ("sl_income", "State and local income"),
        ("sl_sales", "Sales"), ("sl_property", "Property"), ("sl_corporate", "State and local corporate"),
        ("sl_business_property", "Business property"),
        ("sl_other", "Other state and local"), ("sl_total", "Total state and local"), ("total_taxes", "Total taxes")]),
    ("Table A4. Earned income, transfers and taxes by group", a4, [
        ("earned", "Earned income"), ("govt_transfers", "Government transfers"), ("priv_transfers", "Private transfers"),
        ("income_before_taxes", "Income before taxes"), ("taxes", "Federal, state and local taxes"),
        ("income_after_taxes_transfers", "Income after taxes and transfers"),
        ("taxes_pct_before", "Taxes, % of income before taxes"),
        ("iat_pct_earned", "Income after taxes and transfers, % of earned")]),
]

def fmt(v, col):
    """Show percentages to one decimal place and dollar amounts to the nearest dollar."""
    if col.endswith("_pct_before") or col.endswith("_pct_earned"):
        return f"{v:,.1f}"
    return f"{v:,.0f}"

lines = ["# Appendix tables: income, transfers and taxes by group, 1979 and 2022",
         "", "Current dollars per household through the top 1%; per tax return for smaller groups. The 2022 Top 400 is estimated.", ""]
for title, t, cols in TABLES:
    for year in YEARS:
        lines += [f"## {title}, {year}", "",
                  "| Group | " + " | ".join(lab for _, lab in cols) + " |",
                  "|---|" + "---:|" * len(cols)]
        ty = t[t.year == year]
        for _, r in ty.iterrows():
            lines.append(f"| {LABEL.get(r.group, r.group)} | " + " | ".join(fmt(r[c], c) for c, _ in cols) + " |")
        top, bottom = ty[ty.group == "Top"].iloc[0], ty[ty.group == "Bottom"].iloc[0]
        ratio = [f"{top[c] / bottom[c]:.1f}" if bottom[c] > 0 and not c.endswith(("_pct_before", "_pct_earned"))
                 else "n/a" for c, _ in cols]
        lines += [f"| Top to bottom quintile | " + " | ".join(ratio) + " |", ""]
with open(os.path.join(OUT, "appendix_group_tables.md"), "w") as f:
    f.write("\n".join(lines))
print("\n".join(lines))
