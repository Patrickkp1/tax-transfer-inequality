"""
appendix_group_tables_v6.py
===========================
Changes from v5: Table A2 splits Medicaid and CHIP into the federal share
(in Total federal) and the state share (with other state and local
benefits), from transfer_distribution_panel_v30.py.  Total government
transfers don't change.

Changes from v4: the state and local business property tax (tax panel v12)
is a new part of earned income in Table A1 and a new tax in Table A3, next
to the corporate tax.

Changes from v3: the quintiles' benefits no longer include employee
retirement contributions (build_earned_income_panel_v6.py), because CPS wages
already include them.  To match, the top 1 percent's employee retirement
contributions now sit with its wages: CBO's wages come from tax records and
leave these contributions out, so wages plus contributions is the same
before-deductions pay the CPS measures.  The top 1 percent's total does not
change.

Changes from v2 (in v3): in Table A1 the top 1 percent's parts are grouped the same
way as the quintiles' parts.  Pension and other market income and employee
retirement contributions now sit with employer benefits (as they do for
quintiles in build_earned_income_panel_v5.py) instead of with investing
income and wages.  The column is relabelled "Employer benefits and pension
income".  Totals do not change, and no other table changes.

Changes from v1 (in v2): Table A2 adds the top 1 percent; Table A3 stops at
the top 1 percent.

Four appendix tables for 1979 and 2022, in current (nominal) dollars per
household:

    A1  Earned income and its parts
    A2  Government transfers by program
    A3  Federal, state and local taxes
    A4  Summary: earned income, transfers, taxes, income after taxes and
        transfers

Rows are the five quintiles, then the top 1 percent and, where the panel has
data, smaller groups (top 0.1, 0.01, 0.001 percent and top 400 tax returns,
which start in 2001 / 1992).  A group is left out of a table when the panel
has no data for it:
    A1  quintiles and top 1 percent.  Quintile parts come from
        earned_income_panel.csv: wages, interest, dividends and rent from
        the CPS; employer benefits, pension and other market income and
        realized capital gains from CBO Table 5.  The top 1 percent's parts
        use CBO's mix of market income for that group (Table 5), grouped
        the same way, applied to the panel's top-1-percent earned income.
    A2  quintiles and top 1 percent.  The panel has program detail only for
        quintiles, so each top-1-percent program is the Top quintile amount
        times CBO's top 1 percent / top quintile ratio for that program
        (Tables 5 and 6), then scaled to the panel's top-1-percent total.
    A3  quintiles and top 1 percent.
    A4  all groups.

Inputs
    output/earned_income_panel.csv
    output/transfer_distribution_panel.csv
    output/top_percentile_taxes_transfers_panel.csv
    data/raw/cbo/households_ranked_by_market_inc_table_05_components_ibtt_1979_2022.csv
    data/raw/cbo/households_ranked_by_market_inc_table_06_components_means_tested_transfers_1979_2022.csv
Outputs
    output/appendix_table_A1_earned_income.csv
    output/appendix_table_A2_transfers.csv
    output/appendix_table_A3_taxes.csv
    output/appendix_table_A4_summary.csv
    output/appendix_group_tables.md   (all four, formatted)
"""

import os
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.isdir(os.path.join(ROOT, "output")):
    ROOT = os.path.dirname(ROOT)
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
    hit = panel[(panel.income_year == year) & (panel.group == group)]
    return None if hit.empty else hit.iloc[0]

# ---------------------------------------------------------------- A1 earned income
# Earned income = wages + employer benefits and pension income
#                 + saving and investing income
#                 + corporate income tax borne by the household (imputed, as in CBO)
#                 + business property tax borne by the household (imputed, as in Auten-Splinter).
# "Employer benefits and pension income" is the benefits column of
# earned_income_panel.csv: employer health insurance, the employer share of
# payroll taxes, and pension and other market income (all from CBO Table 5).
# Employee retirement contributions are already in CPS wages.
a1 = []
for year in YEARS:
    for q in QUINTILES:
        e = earned[(earned.income_year == year) & (earned.quintile_name == q)].iloc[0]
        p = panel_row(year, q)
        a1.append({"year": year, "group": q, "wages": e.wages, "employer_benefits": e.benefits,
                   "saving_investing": e.capital_income,
                   "corporate_tax": p.fed_corporate + p.sl_corporate,
                   "business_property_tax": p.sl_business_property, "total": p.earned_income})
    # top 1 percent: split by CBO's mix of market income for that group
    p = panel_row(year, "Top 1 percent")
    c = cbo5[(cbo5.household_type == "all_households") & (cbo5.income_group == "top_1_percent")
             & (cbo5.year == year)].iloc[0]
    # same grouping as the quintile rows (build_earned_income_panel_v6.py):
    # employee retirement contributions go with wages, because CPS wages are
    # before deductions and CBO's are not.  The federal unemployment tax (at
    # most $200) is kept with benefits.
    wages = c.wages + c.employee_contrib_deferred_comp + c.business_inc
    benefits = (c.employer_contrib_health_ins + c.employer_share_payroll_taxes + c.federal_unemployment_tax
                + c.other_market_inc)
    investing = (c.capital_gains + c.tax_exempt_interest + c.taxable_interest + c.positive_rental_inc
                 + c.dividends)
    corp = p.fed_corporate + p.sl_corporate
    rest = p.earned_income - corp - p.sl_business_property
    parts = wages + benefits + investing
    a1.append({"year": year, "group": "Top 1 percent", "wages": rest * wages / parts,
               "employer_benefits": rest * benefits / parts, "saving_investing": rest * investing / parts,
               "corporate_tax": corp, "business_property_tax": p.sl_business_property,
               "total": p.earned_income})
a1 = pd.DataFrame(a1).round(0)

# ---------------------------------------------------------------- A2 transfers
a2 = transfers[transfers.income_year.isin(YEARS) & (transfers.quintile != "average")].copy()
a2["group"] = a2.quintile.str.capitalize()
a2 = a2[["income_year", "group", "oasi", "ssdi", "medicare", "medicaid_fed", "snap", "other_fed",
         "total_fed", "medicaid_state", "state_local", "total_govt"]].rename(columns={"income_year": "year"})

# top 1 percent: Top quintile program amount x CBO's top-1 / top-quintile ratio
# for that program, then scaled so the programs add to the panel's total.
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
    r = {"year": year, "group": "Top 1 percent", **{p: round(v * scale) for p, v in raw.items()}}
    r["total_fed"] = sum(r[p] for p in PROGRAMS if p not in ("medicaid_state", "state_local"))
    r["total_govt"] = r["total_fed"] + r["medicaid_state"] + r["state_local"]
    rows.append(r)
a2 = pd.concat([a2, pd.DataFrame(rows)]).sort_values("year", kind="stable").reset_index(drop=True)

# ---------------------------------------------------------------- A3 taxes and A4 summary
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
        a4.append({"year": year, "group": g, "earned": p.earned_income, "govt_transfers": p.govt_transfers,
                   "priv_transfers": p.priv_transfers, "income_before_taxes": before,
                   "taxes": p.total_taxes, "income_after_taxes_transfers": p.income_after_transfers_taxes,
                   "taxes_pct_before": 100 * p.total_taxes / before,
                   "iat_pct_earned": 100 * p.income_after_transfers_taxes / p.earned_income})
a3, a4 = pd.DataFrame(a3), pd.DataFrame(a4).round(1)

for name, t in [("A1_earned_income", a1), ("A2_transfers", a2), ("A3_taxes", a3), ("A4_summary", a4)]:
    t.to_csv(os.path.join(OUT, f"appendix_table_{name}.csv"), index=False)

# ---------------------------------------------------------------- markdown
TABLES = [
    ("Table A1. Earned income per household", a1, [
        ("wages", "Wages and salaries, incl. self-employment"), ("employer_benefits", "Employer benefits and pension income"),
        ("saving_investing", "Income from saving and investing"), ("corporate_tax", "Corporate tax (imputed)"),
        ("business_property_tax", "Business property tax (imputed)"),
        ("total", "Total earned income")]),
    ("Table A2. Government transfers per household", a2, [
        ("oasi", "Social Security retirement and survivors"), ("ssdi", "Social Security disability"),
        ("medicare", "Medicare"), ("medicaid_fed", "Medicaid and CHIP, federal share"), ("snap", "SNAP"),
        ("other_fed", "Other federal"), ("total_fed", "Total federal"),
        ("medicaid_state", "Medicaid and CHIP, state share"), ("state_local", "Other state and local"),
        ("total_govt", "Total government transfers")]),
    ("Table A3. Taxes per household", a3, [
        ("fed_income", "Federal income"), ("fed_payroll", "Federal payroll"), ("fed_corporate", "Federal corporate"),
        ("fed_other", "Other federal"), ("fed_total", "Total federal"), ("sl_income", "State and local income"),
        ("sl_sales", "Sales"), ("sl_property", "Property"), ("sl_corporate", "State and local corporate"),
        ("sl_business_property", "Business property"),
        ("sl_other", "Other state and local"), ("sl_total", "Total state and local"), ("total_taxes", "Total taxes")]),
    ("Table A4. Earned income, transfers and taxes per household", a4, [
        ("earned", "Earned income"), ("govt_transfers", "Government transfers"), ("priv_transfers", "Private transfers"),
        ("income_before_taxes", "Income before taxes"), ("taxes", "Federal, state and local taxes"),
        ("income_after_taxes_transfers", "Income after taxes and transfers"),
        ("taxes_pct_before", "Taxes, % of income before taxes"),
        ("iat_pct_earned", "Income after taxes and transfers, % of earned")]),
]

def fmt(v, col):
    if col.endswith("_pct_before") or col.endswith("_pct_earned"):
        return f"{v:,.1f}"
    return f"{v:,.0f}"

lines = ["# Appendix tables: income, transfers and taxes by group, 1979 and 2022",
         "", "Current dollars per household (per tax return for the top 0.1 percent and smaller groups).", ""]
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
