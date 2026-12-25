"""
Figure 1 compares the top and bottom fifths twice each year from
1979 to 2022.  First we use average household earnings.  Then we add
government and private transfers and subtract taxes.  We keep the
original rankings so a change in the gap reflects the income measure,
not a reshuffling of households.

Figure 2 looks at the 2022 government balance from the household's
point of view.  A positive bar means the average household in that
quintile received more in benefits than it paid in taxes.  We show
private transfers separately.  They add to household income in
Figure 1 but don't come from government.

Input: output/income_after_taxes_transfers_panel.csv.  Outputs: two PNGs
in the same folder.
"""

import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

pio.templates.default = "plotly_white"


# Look for output/ one level up from the script's directory.
HERE       = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.normpath(os.path.join(HERE, "..", "output"))
PANEL_CSV  = os.path.join(OUTPUT_DIR, "income_after_taxes_transfers_panel.csv")

print(f"Loading: {PANEL_CSV}")
panel = pd.read_csv(PANEL_CSV)
panel = panel[panel["quintile"].isin(["Bottom", "Second", "Middle", "Fourth", "Top"])].copy()


# Figure 1.  The panel uses "iat" for income after taxes and transfers.
# Example: $120,000 at the top and $30,000 at the bottom gives a ratio
# of 4.  A common price adjustment would cancel in the division.
years = sorted(panel["income_year"].unique())
rows  = []
for yr in years:
    b = panel[(panel["income_year"] == yr) & (panel["quintile"] == "Bottom")].iloc[0]
    t = panel[(panel["income_year"] == yr) & (panel["quintile"] == "Top")].iloc[0]
    rows.append({
        "year":         int(yr),
        "earned_ratio": float(t["earned"]) / float(b["earned"]),
        "iat_ratio":    float(t["iat"])    / float(b["iat"]),
    })
ratios = pd.DataFrame(rows)

fig1 = go.Figure()
fig1.add_trace(go.Scatter(
    x=ratios["year"], y=ratios["earned_ratio"],
    mode="lines", name="Earned income (before taxes & transfers)",
    line=dict(color="#A84B2F", width=3.0),
))
fig1.add_trace(go.Scatter(
    x=ratios["year"], y=ratios["iat_ratio"],
    mode="lines", name="Income after taxes & transfers",
    line=dict(color="#20808D", width=3.0),
))

# Plotly needs log10 coordinates for annotations on this axis.
# Only the position changes.  A ratio of 10 still reads "10x".
first = ratios.iloc[0]
last  = ratios.iloc[-1]
fig1.add_annotation(
    x=int(last["year"]), y=np.log10(float(last["earned_ratio"])),
    text=f"  {last['earned_ratio']:.0f}x ",
    showarrow=False, xanchor="left", yanchor="middle",
    font=dict(size=14, color="#A84B2F"))
fig1.add_annotation(
    x=int(last["year"]), y=np.log10(float(last["iat_ratio"])),
    text=f"  {last['iat_ratio']:.1f}x ",
    showarrow=False, xanchor="left", yanchor="middle",
    font=dict(size=14, color="#20808D"))

# Approximate NBER dates as fractions of a year so short recessions
# don't shade an entire calendar year.
recessions = [(1980.0, 1980.5), (1981.5, 1982.9), (1990.5, 1991.2),
              (2001.2, 2001.9), (2007.9, 2009.5), (2020.1, 2020.3)]
for s, e in recessions:
    fig1.add_vrect(x0=s, x1=e, fillcolor="lightgray",
                   opacity=0.35, layer="below", line_width=0)

fig1.update_layout(
    title=dict(
        text=("<b>Top-to-Bottom Quintile Income Ratio, 1979&#8211;2022</b><br>"
              "<span style='font-size:13px;color:#666'>"
              f"Earned-income ratio went from {first['earned_ratio']:.0f}x to {last['earned_ratio']:.0f}x; "
              f"after-tax-and-transfer ratio went from {first['iat_ratio']:.1f}x to {last['iat_ratio']:.1f}x</span>"),
        x=0.5, xanchor="center"),
    xaxis=dict(title="Year", range=[1979, 2026]),
    yaxis=dict(type="log", title="Top quintile / Bottom quintile (log scale)",
               range=[0.3, 2.1],
               tickvals=[2, 3, 5, 10, 20, 50, 100],
               ticktext=["2x", "3x", "5x", "10x", "20x", "50x", "100x"]),
    legend=dict(orientation="h", yanchor="bottom", y=-0.22,
                xanchor="center", x=0.5),
    width=1200, height=700,
    margin=dict(l=80, r=120, t=110, b=140),
)
fig1.add_annotation(
    text="Grey bands = NBER recessions  -  Sources: CBO, BLS CEX, IRS SOI, OMB, BEA, CPS ASEC",
    xref="paper", yref="paper", x=0.5, y=-0.28,
    xanchor="center", yanchor="top", showarrow=False,
    font=dict(size=10, color="#555"))

out1 = os.path.join(OUTPUT_DIR, "fig_inequality_ratio_before_after_fisc.png")
fig1.write_image(out1, scale=2)
print(f"Saved: {out1}")


# Figure 2.  Put the bars in income order rather than alphabetical order.
y2022 = panel[panel["income_year"] == 2022].copy()
y2022 = (y2022.set_index("quintile")
              .loc[["Bottom", "Second", "Middle", "Fourth", "Top"]]
              .reset_index())
# The sign here is the reverse of the net tax rate elsewhere.
# Example: $8,000 in benefits and $6,000 in taxes gives a positive
# $2,000 balance here and negative $2,000 in net taxes.
y2022["net"] = y2022["govt_transfers"] - y2022["taxes"]

fig2 = go.Figure()
# Draw taxes below zero.  The gold bar combines the tax and government
# benefit bars, so adding it to them would count the balance twice.
fig2.add_trace(go.Bar(
    x=y2022["quintile"], y=y2022["govt_transfers"],
    name="Govt transfers received",
    marker_color="#20808D",
    text=[f"+${v/1000:.1f}k" for v in y2022["govt_transfers"]],
    textposition="outside",
    textfont=dict(size=11),
))
fig2.add_trace(go.Bar(
    x=y2022["quintile"], y=y2022["priv_transfers"],
    name="Private transfers received",
    marker_color="#BCE2E7",
    text=[f"+${v/1000:.1f}k" for v in y2022["priv_transfers"]],
    textposition="outside",
    textfont=dict(size=11),
))
fig2.add_trace(go.Bar(
    x=y2022["quintile"], y=-y2022["taxes"],
    name="Taxes paid",
    marker_color="#A84B2F",
    text=[f"-${v/1000:.0f}k" for v in y2022["taxes"]],
    textposition="outside",
    textfont=dict(size=11),
))
fig2.add_trace(go.Bar(
    x=y2022["quintile"], y=y2022["net"],
    name="Government transfers less taxes",
    marker=dict(color="#FFC553", line=dict(color="#7A6020", width=1)),
    text=[(f"<b>+${v/1000:.1f}k</b>" if v >= 0 else f"<b>-${abs(v)/1000:.1f}k</b>")
          for v in y2022["net"]],
    textposition="outside",
    textfont=dict(size=12, color="black"),
))

fig2.add_hline(y=0, line=dict(color="black", width=1, dash="solid"))

fig2.update_layout(
    title=dict(
        text=("<b>Net Fiscal Position per Household by Quintile, 2022</b><br>"
              "<span style='font-size:13px;color:#666'>"
              f"Government transfers less taxes (dollars): Bottom {y2022['net'].iloc[0]:+,.0f}  |  "
              f"Top {y2022['net'].iloc[-1]:+,.0f}</span>"),
        x=0.5, xanchor="center"),
    xaxis_title="Income quintile (ranked by size-adjusted earned income)",
    yaxis_title="Dollars per household per year",
    barmode="group",
    bargap=0.25,
    bargroupgap=0.05,
    legend=dict(orientation="h", yanchor="bottom", y=-0.20,
                xanchor="center", x=0.5),
    width=1300, height=780,
    margin=dict(l=90, r=60, t=130, b=170),
)
# Leave room for labels below the largest tax bill and above the largest
# government transfer.
fig2.update_yaxes(range=[-1.2 * y2022["taxes"].max(), 1.3 * y2022["govt_transfers"].max()])
fig2.add_annotation(
    text="Net = government transfers − taxes. Private receipts are shown separately. Sources: CBO, IRS, OMB, BEA, BLS, CPS ASEC, Giving USA",
    xref="paper", yref="paper", x=0.5, y=-0.30,
    xanchor="center", yanchor="top", showarrow=False,
    font=dict(size=10, color="#555"))

out2 = os.path.join(OUTPUT_DIR, "fig_net_fiscal_position_by_quintile_2022.png")
fig2.write_image(out2, scale=2)
print(f"Saved: {out2}")

print("\nDone.")
