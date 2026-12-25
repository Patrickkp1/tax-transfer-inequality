"""
top1_share_comparison_v4.py
===========================
Top 1 percent share of income after taxes and transfers, 1979-2022, compared
with CBO, Piketty-Saez-Zucman (2018) and Auten-Splinter (2024).

Share = (top 1% households x their average income after taxes and transfers)
        / (total income after taxes and transfers of all five quintiles)

CBO rounds household counts to 0.1 million, which is too coarse for a group
of about 1 million households.  So the top 1 percent's share of households is
backed out from CBO's own numbers instead:

    household share = CBO top-1% share of market income (Table 10)
                      x CBO average market income, all households (Table 3)
                      / CBO average market income, top 1% (Table 3)

Inputs
    output/top_percentile_taxes_transfers_panel.csv
    data/raw/cbo/61911-additional-data-for-researchers.zip
        (households ranked by market income, Tables 3 and 10)

    data/raw/psz/PSZ2022AppendixTablesII(Distrib).xlsx
        Piketty, Saez and Zucman, Tables II, February 2022 update, sheet TC1
        ("Shares of total post-tax income", Top 1%), from
        https://gabriel-zucman.eu/usdina/
    data/raw/auten_splinter/AS2024_TableA1_top1.csv
        Auten and Splinter (2024), Table A1, pp. 2220-21, pretax and after-tax
        columns (only after-tax is used),
        typed from the published PDF (copy saved alongside).

v2: Piketty-Saez-Zucman and Auten-Splinter are now drawn as annual lines
from their own data instead of a few published points.
v3: tried a two-panel before/after figure (dropped).
v4: back to the single after-tax figure; reads the combined Auten-Splinter
Table A1 file (pretax and after-tax columns).

Outputs
    output/top1_share_comparison.csv
    output/fig_top1_share_after_taxes_transfers.png
"""

import os
import zipfile
import pandas as pd
import plotly.graph_objects as go

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
while not os.path.isdir(os.path.join(ROOT, "data", "raw")):
    parent = os.path.dirname(ROOT)
    if parent == ROOT:
        raise SystemExit("Could not find data/raw/ above " + HERE)
    ROOT = parent
OUT = os.path.join(ROOT, "output")
PANEL = os.path.join(OUT, "top_percentile_taxes_transfers_panel.csv")
CBO_ZIP = os.path.join(ROOT, "data", "raw", "cbo", "61911-additional-data-for-researchers.zip")
RAW_PSZ = os.path.join(ROOT, "data", "raw", "psz", "PSZ2022AppendixTablesII(Distrib).xlsx")
RAW_AS = os.path.join(ROOT, "data", "raw", "auten_splinter", "AS2024_TableA1_top1.csv")


def cbo_table(number):
    """Read a CBO 'households ranked by market income' table from the zip."""
    with zipfile.ZipFile(CBO_ZIP) as z:
        name = [n for n in z.namelist()
                if f"ranked_by_market_inc_table_{number:02d}" in n][0]
        t = pd.read_csv(z.open(name))
    return t[t["household_type"] == "all_households"]


t3 = cbo_table(3)
t10 = cbo_table(10)
top3 = t3[t3.income_group == "top_1_percent"].set_index("year")
all3 = t3[t3.income_group == "all_quintiles"].set_index("year")
top10 = t10[t10.income_group == "top_1_percent"].set_index("year")

hh_share = top10["market_inc"] / 100 * all3["market_inc"] / top3["market_inc"]

panel = pd.read_csv(PANEL)
quintiles = ["Bottom", "Second", "Middle", "Fourth", "Top"]
rows = []
for year, x in panel.groupby("income_year"):
    q = x[x.group.isin(quintiles)]
    top1 = x[x.group == "Top 1 percent"].iloc[0]
    avg_iat = (q.n_households * q.income_after_transfers_taxes).sum() / q.n_households.sum()
    avg_earned = (q.n_households * q.earned_income).sum() / q.n_households.sum()
    rows.append({
        "year": year,
        "top1_household_share_pct": 100 * hh_share[year],
        "top1_share_earned_pct": 100 * hh_share[year] * top1.earned_income / avg_earned,
        "top1_share_iat_pct": 100 * hh_share[year] * top1.income_after_transfers_taxes / avg_iat,
        "cbo_top1_share_market_pct": top10.loc[year, "market_inc"],
        "cbo_top1_share_after_fed_taxes_pct": top10.loc[year, "inc_after_transfers_taxes"],
    })
df = pd.DataFrame(rows).round(2)
df.to_csv(os.path.join(OUT, "top1_share_comparison.csv"), index=False)
print(df[df.year.isin([1979, 2014, 2019, 2022])].to_string(index=False))

# ---------------------------------------------------------------- figure
tc1 = pd.read_excel(os.path.join(RAW_PSZ), sheet_name="TC1", header=None)
tc1 = tc1[pd.to_numeric(tc1[0], errors="coerce").between(1979, 2019)]
psz = pd.DataFrame({"year": tc1[0].astype(int), "psz_top1_posttax_pct": (tc1[6].astype(float) * 100).round(2)})
asp = pd.read_csv(RAW_AS)[["year", "top1_aftertax_share_pct"]].rename(columns={"top1_aftertax_share_pct": "as_top1_aftertax_pct"})
df = df.merge(psz, on="year", how="left").merge(asp, on="year", how="left")
df.to_csv(os.path.join(OUT, "top1_share_comparison.csv"), index=False)
print(df[df.year.isin([1979, 2014, 2019])][["year", "psz_top1_posttax_pct", "as_top1_aftertax_pct"]].to_string(index=False))

fig = go.Figure()
fig.add_trace(go.Scatter(x=df.year, y=df.top1_share_iat_pct, mode="lines",
                         name="This panel (federal, state and local taxes)",
                         line=dict(color="#1f5f8b", width=3)))
fig.add_trace(go.Scatter(x=df.year, y=df.cbo_top1_share_after_fed_taxes_pct, mode="lines",
                         name="CBO (federal taxes only)",
                         line=dict(color="#888888", width=2, dash="dash")))
fig.add_trace(go.Scatter(x=df.year, y=df.psz_top1_posttax_pct, mode="lines",
                         name="Piketty, Saez and Zucman",
                         line=dict(color="#c0392b", width=2.5)))
fig.add_trace(go.Scatter(x=df.year, y=df.as_top1_aftertax_pct, mode="lines",
                         name="Auten and Splinter",
                         line=dict(color="#d4a017", width=2.5)))
fig.update_layout(
    title=dict(text="<b>Top 1 Percent Share of Income After Taxes and Transfers, 1979–2022</b>",
               x=0.5, font=dict(size=18)),
    yaxis=dict(title="Percent of total income", range=[0, 20], ticksuffix="%",
               gridcolor="rgba(180,180,180,0.3)"),
    xaxis=dict(title="Year", range=[1978, 2023], gridcolor="rgba(180,180,180,0.3)"),
    legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center"),
    plot_bgcolor="white", margin=dict(l=80, r=40, t=80, b=170), font=dict(size=13),
)
fig.add_annotation(
    text="Piketty-Saez-Zucman: Tables II (Feb. 2022 update), TC1. Auten-Splinter: Auten and Splinter (2024), Table A1. "
         "Both allocate all of national income; both end in 2019.<br>CBO: households ranked by market income, Table 10.",
    xref="paper", yref="paper", x=0.5, y=-0.30, showarrow=False, font=dict(size=10, color="#555"))
fig.write_image(os.path.join(OUT, "fig_top1_share_after_taxes_transfers.png"),
                width=1300, height=760, scale=2)
print("Saved fig_top1_share_after_taxes_transfers.png")
