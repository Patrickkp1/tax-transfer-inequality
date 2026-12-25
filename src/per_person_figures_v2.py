"""
per_person_figures_v2.py
========================

2022-dollar version: every real-dollar value is now in 2022 dollars
(nominal x bias-adjusted index in 2022 / index in that year) instead of
1979 dollars.  Growth rates and the shape of every line are unchanged;
only the dollar levels on the axis and labels move.
Three figures that repeat the main results per person instead of per
household.  Run after income_after_taxes_transfers_panel_v7.py.

Why: bottom-quintile households are smaller than top-quintile households
(2.0 against 2.6 people in 2022, CBO Table 1), so comparing households
overstates the gap between people.

  fig_inequality_ratio_per_person.png
      Top quintile / Bottom quintile, per person, before and after taxes
      and transfers.  The per-household lines are drawn thin for reference.

  fig_inequality_ratio_three_ways.png
      The after-taxes-and-transfers ratio measured three ways: per
      household, size-adjusted (income / square root of household size)
      and per person.

  fig_real_income_after_taxes_transfers_per_person.png
      Income after taxes and transfers per person by quintile, in 2022
      dollars (same price index as income_visualizations_v3.py).

Reads from output/:
    income_after_taxes_transfers_panel.csv   (v7 columns)
    cpi_adjusted_v3_dbpi_1979_2022.csv       column: True_CPI_idx
"""

import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

pio.templates.default = "plotly_white"

HERE       = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.normpath(os.path.join(HERE, "..", "output"))
PANEL_CSV  = os.path.join(OUTPUT_DIR, "income_after_taxes_transfers_panel.csv")
CPI_CSV    = os.path.join(OUTPUT_DIR, "cpi_adjusted_v3_dbpi_1979_2022.csv")

QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]
RUST, TEAL, GOLD = "#A84B2F", "#20808D", "#B8860B"
RECESSIONS = [(1980.0, 1980.5), (1981.5, 1982.9), (1990.5, 1991.2),
              (2001.2, 2001.9), (2007.9, 2009.5), (2020.1, 2020.3)]

print(f"Loading: {PANEL_CSV}")
panel = pd.read_csv(PANEL_CSV)
if "iat_per_person" not in panel.columns:
    raise SystemExit("ERROR: the panel has no per-person columns. Run income_after_taxes_transfers_panel_v7.py first.")
panel = panel[panel["quintile"].isin(QUINTILES)].copy()


def top_to_bottom(column):
    """Top quintile / Bottom quintile for one column, by year."""
    table = panel.pivot(index="income_year", columns="quintile", values=column)
    return table["Top"] / table["Bottom"]


ratios = pd.DataFrame({
    "earned_household":  top_to_bottom("earned"),
    "earned_person":     top_to_bottom("earned_per_person"),
    "after_household":   top_to_bottom("iat"),
    "after_adjusted":    top_to_bottom("iat_size_adjusted"),
    "after_person":      top_to_bottom("iat_per_person"),
})
first, last = ratios.iloc[0], ratios.iloc[-1]
first_year, last_year = int(ratios.index[0]), int(ratios.index[-1])


def add_recessions(fig):
    for start, end in RECESSIONS:
        fig.add_vrect(x0=start, x1=end, fillcolor="lightgray", opacity=0.35, layer="below", line_width=0)


def add_footer(fig, text, y=-0.28):
    fig.add_annotation(text=text, xref="paper", yref="paper", x=0.5, y=y, xanchor="center",
                       yanchor="top", showarrow=False, font=dict(size=10, color="#555"))


# =============================================================================
# Figure 1 - Top:Bottom ratio per person, before and after taxes and transfers
# =============================================================================
fig1 = go.Figure()
fig1.add_trace(go.Scatter(x=ratios.index, y=ratios["earned_household"], mode="lines",
                          name="Earned income, per household",
                          line=dict(color=RUST, width=1.5, dash="dot")))
fig1.add_trace(go.Scatter(x=ratios.index, y=ratios["earned_person"], mode="lines",
                          name="Earned income, per person",
                          line=dict(color=RUST, width=3.0)))
fig1.add_trace(go.Scatter(x=ratios.index, y=ratios["after_household"], mode="lines",
                          name="After taxes & transfers, per household",
                          line=dict(color=TEAL, width=1.5, dash="dot")))
fig1.add_trace(go.Scatter(x=ratios.index, y=ratios["after_person"], mode="lines",
                          name="After taxes & transfers, per person",
                          line=dict(color=TEAL, width=3.0)))

# End labels for the two per-person lines.  On a log axis Plotly places
# annotations in log10 units.
fig1.add_annotation(x=last_year, y=np.log10(last["earned_person"]), text=f"  {last['earned_person']:.0f}x ",
                    showarrow=False, xanchor="left", yanchor="middle", font=dict(size=14, color=RUST))
fig1.add_annotation(x=last_year, y=np.log10(last["after_person"]), text=f"  {last['after_person']:.1f}x ",
                    showarrow=False, xanchor="left", yanchor="middle", font=dict(size=14, color=TEAL))
add_recessions(fig1)

fig1.update_layout(
    title=dict(
        text=("<b>Top-to-Bottom Quintile Income Ratio per Person, "
              f"{first_year}&#8211;{last_year}</b><br>"
              "<span style='font-size:13px;color:#666'>"
              f"Per person, the earned-income ratio went from {first['earned_person']:.0f}x to "
              f"{last['earned_person']:.0f}x; after taxes and transfers it went from "
              f"{first['after_person']:.1f}x to {last['after_person']:.1f}x</span>"),
        x=0.5, xanchor="center"),
    xaxis=dict(title="Year", range=[1979, 2026]),
    yaxis=dict(type="log", title="Top quintile / Bottom quintile (log scale)",
               range=[min(0.3, np.log10(ratios.min().min() * 0.85)), 2.1],
               tickvals=[1.5, 2, 3, 5, 10, 20, 50, 100],
               ticktext=["1.5x", "2x", "3x", "5x", "10x", "20x", "50x", "100x"]),
    legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
    width=1200, height=720,
    margin=dict(l=80, r=120, t=110, b=160),
)
add_footer(fig1, "Thin dotted lines = the same ratios per household.  Each quintile holds 20% of people; "
                 "people per household from CBO Table 1.  Grey bands = NBER recessions.", y=-0.31)
out1 = os.path.join(OUTPUT_DIR, "fig_inequality_ratio_per_person.png")
fig1.write_image(out1, scale=2)
print(f"Saved: {out1}")


# =============================================================================
# Figure 2 - The after-taxes-and-transfers ratio measured three ways
# =============================================================================
THREE_WAYS = [("after_household", "Per household",                           RUST),
              ("after_adjusted",  "Size-adjusted (÷ √ household size)", GOLD),
              ("after_person",    "Per person",                              TEAL)]

top_of_axis = float(np.ceil(ratios[["after_household", "after_adjusted", "after_person"]].max().max() + 0.5))

fig2 = go.Figure()
for column, label, color in THREE_WAYS:
    fig2.add_trace(go.Scatter(x=ratios.index, y=ratios[column], mode="lines", name=label,
                              line=dict(color=color, width=3.0)))

# End labels, pushed apart so they do not overlap.
label_order = sorted(THREE_WAYS, key=lambda way: last[way[0]])
label_place = [float(last[column]) for column, _, _ in label_order]
for i in range(1, len(label_place)):
    label_place[i] = max(label_place[i], label_place[i - 1] + 0.045 * top_of_axis)
for (column, _, color), place in zip(label_order, label_place):
    fig2.add_annotation(x=last_year, y=place, text=f"  {last[column]:.1f}x ",
                        showarrow=False, xanchor="left", yanchor="middle", font=dict(size=14, color=color))
add_recessions(fig2)
fig2.update_layout(
    title=dict(
        text=("<b>Top-to-Bottom Ratio After Taxes and Transfers, Measured Three Ways</b><br>"
              "<span style='font-size:13px;color:#666'>"
              f"{last_year}: {last['after_household']:.1f}x per household, "
              f"{last['after_adjusted']:.1f}x size-adjusted, {last['after_person']:.1f}x per person</span>"),
        x=0.5, xanchor="center"),
    xaxis=dict(title="Year", range=[1979, 2026]),
    yaxis=dict(title="Top quintile / Bottom quintile", range=[0, top_of_axis], ticksuffix="x"),
    legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
    width=1200, height=700,
    margin=dict(l=80, r=120, t=110, b=140),
)
add_footer(fig2, "Bottom-quintile households are smaller than top-quintile households, so the gap narrows "
                 "as the household-size adjustment gets stronger.  Grey bands = NBER recessions.")
out2 = os.path.join(OUTPUT_DIR, "fig_inequality_ratio_three_ways.png")
fig2.write_image(out2, scale=2)
print(f"Saved: {out2}")


# =============================================================================
# Figure 3 - Real income after taxes and transfers per person, by quintile
# =============================================================================
print(f"Loading: {CPI_CSV}")
cpi = pd.read_csv(CPI_CSV).set_index("year")["True_CPI_idx"]          # 1979 = 100
real = panel.pivot(index="income_year", columns="quintile", values="iat_per_person")[QUINTILES]
real = real.mul(cpi[2022] / cpi.reindex(real.index), axis=0)          # 2022 dollars
if real.isna().any().any():
    raise SystemExit("ERROR: the price index is missing a year.")

COLORS = {"Bottom": "#1f77b4", "Second": "#2ca02c", "Middle": "#ff7f0e", "Fourth": "#9467bd", "Top": "#d62728"}
DASHES = {"Bottom": "solid", "Second": "dash", "Middle": "dot", "Fourth": "dashdot", "Top": "solid"}

fig3 = go.Figure()
for q in QUINTILES:
    fig3.add_trace(go.Scatter(x=real.index, y=real[q], mode="lines", name=q,
                              line=dict(color=COLORS[q], width=2.5, dash=DASHES[q])))

# End labels: dollars and growth since the first year.  Labels that would
# overlap are pushed apart (positions are in log10 units).
ends   = real.iloc[-1].sort_values()
places = np.log10(ends.values)
MIN_GAP = 0.035
for i in range(1, len(places)):
    places[i] = max(places[i], places[i - 1] + MIN_GAP)
for q, place in zip(ends.index, places):
    growth = (real[q].iloc[-1] / real[q].iloc[0] - 1) * 100
    fig3.add_annotation(x=last_year, y=place, text=f"  {q}: ${real[q].iloc[-1] / 1000:.1f}k  ({growth:+.0f}%)",
                        showarrow=False, xanchor="left", yanchor="middle", font=dict(size=12, color=COLORS[q]))
add_recessions(fig3)

low, high = real.min().min(), real.max().max()
fig3.update_layout(
    title=dict(
        text=("<b>Real Income After Taxes and Transfers per Person, by Quintile, "
              f"{first_year}&#8211;{last_year}</b><br>"
              "<span style='font-size:13px;color:#666'>"
              f"2022 dollars per person; percentages are growth from {first_year} to {last_year}</span>"),
        x=0.5, xanchor="center"),
    xaxis=dict(title="Year", range=[1979, 2033]),
    yaxis=dict(type="log", title="Dollars per person (2022 $, log scale)",
               range=[np.log10(low * 0.85), np.log10(high * 1.2)],
               tickvals=[1000, 2000, 3000, 5000, 7500, 10000, 15000, 20000, 30000, 50000, 75000, 100000,
                         150000, 200000, 300000],
               ticktext=["$1k", "$2k", "$3k", "$5k", "$7.5k", "$10k", "$15k", "$20k", "$30k", "$50k", "$75k", "$100k",
                         "$150k", "$200k", "$300k"]),
    legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
    width=1200, height=700,
    margin=dict(l=80, r=60, t=110, b=140),
)
add_footer(fig3, "Household income after all taxes and transfers divided by people per household (CBO Table 1).  "
                 "Deflated with the bias-adjusted CPI.  Grey bands = NBER recessions.")
out3 = os.path.join(OUTPUT_DIR, "fig_real_income_after_taxes_transfers_per_person.png")
fig3.write_image(out3, scale=2)
print(f"Saved: {out3}")

print("\nTop-to-bottom ratios:")
print(ratios.loc[[first_year, last_year]].round(2).T.to_string())
print("\nDone.")
