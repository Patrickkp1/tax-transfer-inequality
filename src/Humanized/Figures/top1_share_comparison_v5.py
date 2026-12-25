"""
Figure 10 and Table 3: What share of all income went to the top 1%?

Each group's total income is its average income times its number of
households. The top 1% share is the top 1% total divided by the total for
all eight groups. We do this once for earnings and once for income after
taxes and transfers, with the same rounded household counts from the
panel.

We plot our share next to CBO's, Piketty, Saez and Zucman's (PSZ) and
Auten and Splinter's. Each source has its own population, ranking and
income definition, so a gap between two lines isn't necessarily caused by
taxes.

Inputs: the top-group panel, CBO Table 10, PSZ sheet TC1 and Auten and
Splinter Table A1.  Outputs (in output/): top1_share_comparison.csv and
fig_top1_share_after_taxes_transfers.png.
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
    """Read the requested table from the CBO file that ranks households by market income."""
    with zipfile.ZipFile(CBO_ZIP) as z:
        name = [n for n in z.namelist()
                if f"ranked_by_market_inc_table_{number:02d}" in n][0]
        t = pd.read_csv(z.open(name))
    return t[t["household_type"] == "all_households"]


# CBO Table 10 is only a comparison line.  It isn't used in our own shares.
t10 = cbo_table(10)
top10 = t10[t10.income_group == "top_1_percent"].set_index("year")
panel = pd.read_csv(PANEL)
# Four quintiles plus the four parts of the top fifth cover every household
# once.  Adding the whole top fifth or the smaller IRS groups would count
# some income twice.
groups = ["Bottom", "Second", "Middle", "Fourth", "81-90 pctile",
          "91-95 pctile", "96-99 pctile", "Top 1 percent"]
rows = []
for year in range(1979, 2023):
    # Each group must appear exactly once in the year.  Stop if one repeats.
    year_rows = panel[panel.income_year == year].set_index("group")
    if not year_rows.index.is_unique:
        raise SystemExit(f"Duplicate group in {year}.")
    ranked = year_rows.loc[groups]
    # Group total = households x average.  Example: 100 households averaging
    # $50,000 have $5 million in total.  Adding the averages alone would weight
    # big and small groups the same.
    n = ranked.n_households
    earnings = n * ranked.earned_income
    after = n * ranked.income_after_transfers_taxes
    if not (n > 0).all() or earnings.isna().any() or after.isna().any():
        raise SystemExit(f"Incomplete household totals for {year}.")
    rows.append({
        "year": year,
        "top1_household_share_pct": 100 * n["Top 1 percent"] / n.sum(),
        "top1_share_earned_pct": 100 * earnings["Top 1 percent"] / earnings.sum(),
        "top1_share_iat_pct": 100 * after["Top 1 percent"] / after.sum(),
        "cbo_top1_share_market_pct": top10.loc[year, "market_inc"],
        "cbo_top1_share_after_fed_taxes_pct": top10.loc[year, "inc_after_transfers_taxes"],
    })
df = pd.DataFrame(rows).round(2)
print(df[df.year.isin([1979, 2014, 2019, 2022])].to_string(index=False))

# PSZ gives shares as fractions, so we multiply by 100.  The Auten and
# Splinter file is already in percent.  PSZ ends in 2019, so its later years
# stay blank rather than being carried forward.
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
    text="Panel: eight ranked household groups. CBO: Table 10. Piketty, Saez and Zucman: TC1. Auten and Splinter: Table A1.<br>"
         "Populations and rankings differ. Gaps cannot be attributed to taxes alone.",
    xref="paper", yref="paper", x=0.5, y=-0.30, showarrow=False, font=dict(size=10, color="#555"))
fig.write_image(os.path.join(OUT, "fig_top1_share_after_taxes_transfers.png"),
                width=1300, height=760, scale=2)
print("Saved fig_top1_share_after_taxes_transfers.png")
