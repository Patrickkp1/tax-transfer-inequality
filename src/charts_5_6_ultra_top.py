"""
Figure 7 and companion chart: How did income change at the top?

We plot earnings on one chart and income after taxes and transfers on the
other. We use the alternative price index to express both in 2022 dollars.

The top fifth is an average per household starting in 1979. The IRS figures
are averages per tax return. The Top 400 series starts in 1992 and the
three percentile series start in 2001. Each growth label starts with that
line's first year, so the percentages cover different lengths of time.

Open circles mark estimates for the Top 400 from 2015 through 2022.
We read the top-group and price data from output/ and save two PNGs there.
"""

import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

pio.templates.default = "plotly_white"

# ============================================================================
# SECTION 1 - File paths
# ============================================================================
HERE        = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR  = os.path.normpath(os.path.join(HERE, "..", "output"))
PANEL_CSV   = os.path.join(OUTPUT_DIR, "top_percentile_taxes_transfers_panel.csv")
CPI_CSV     = os.path.join(OUTPUT_DIR, "cpi_adjusted_v3_dbpi_1979_2022.csv")

# ============================================================================
# SECTION 2 - Load and prepare data
# ============================================================================
print(f"Loading: {PANEL_CSV}")
df = pd.read_csv(PANEL_CSV)

print(f"Loading: {CPI_CSV}")
cpi = (pd.read_csv(CPI_CSV)[["year", "True_CPI_idx"]]
         .rename(columns={"year": "income_year"}))

GROUPS = ["Top", "Top 0.1 percent", "Top 0.01 percent",
          "Top 0.001 percent", "Top 400 returns"]

# We shorten the names for the chart only. The original names still identify the rows.
LABELS = {
    "Top":               "Top 20%",
    "Top 0.1 percent":   "Top 0.1%",
    "Top 0.01 percent":  "Top 0.01%",
    "Top 0.001 percent": "Top 0.001%",
    "Top 400 returns":        "Top 400 returns",
}

df = df[df["group"].isin(GROUPS)].copy()
df = df.merge(cpi, on="income_year", how="left")

# We multiply by the 2022 price index and divide by the index for the income year.
# This leaves 2022 unchanged and puts earlier amounts on the same buying-power basis.
CPI_2022 = cpi.loc[cpi["income_year"] == 2022, "True_CPI_idx"].iloc[0]
df["earned_real"] = df["earned_income"]                * CPI_2022 / df["True_CPI_idx"]
df["iat_real"]    = df["income_after_transfers_taxes"] * CPI_2022 / df["True_CPI_idx"]

# Print the years available for each line so a missing start or end year is easy to spot.
print("\nYear coverage by group:")
for g in GROUPS:
    sub = df[df["group"] == g].sort_values("income_year")
    if len(sub):
        print(f"  {LABELS[g]:<14} {sub['income_year'].min()}–{sub['income_year'].max()} ({len(sub)} years)")

# ============================================================================
# SECTION 3 - Shared styling
# ============================================================================
# Each group keeps the same color on both charts.
COLORS = {
    "Top":               "#3182bd",   # blue
    "Top 0.1 percent":   "#31a354",   # green
    "Top 0.01 percent":  "#fd8d3c",   # orange
    "Top 0.001 percent": "#e6550d",   # dark orange
    "Top 400 returns":        "#a50f15",   # deep red
}
DASHES = {
    "Top":               "solid",
    "Top 0.1 percent":   "dash",
    "Top 0.01 percent":  "dot",
    "Top 0.001 percent": "dashdot",
    "Top 400 returns":        "solid",
}
RECESSIONS = [
    (1980, 1980), (1981, 1982), (1990, 1991),
    (2001, 2001), (2007, 2009), (2020, 2020),
]
AXIS = dict(showgrid=True, gridcolor="rgba(180,180,180,0.2)",
            zeroline=False, tickfont=dict(size=12))
# Leave enough space for the five group names below the title.
LEGEND = dict(orientation="h", yanchor="bottom", y=1.06,
              xanchor="center", x=0.5, font=dict(size=13),
              bgcolor="rgba(0,0,0,0)", borderwidth=0)

# Tick range covers the Top quintile floor to the Top 400 returns ceiling (2022 $)
DOLLAR_TICKS  = [100_000,    300_000,    1_000_000,    3_000_000,
                 10_000_000, 30_000_000, 100_000_000,  300_000_000,
                 1_000_000_000, 3_000_000_000]
DOLLAR_LABELS = ["$100k",    "$300k",    "$1M",        "$3M",
                 "$10M",     "$30M",     "$100M",      "$300M",
                 "$1B",      "$3B"]


def shade_recessions(fig):
    """Shade the same recession dates on both charts."""
    for start, end in RECESSIONS:
        fig.add_vrect(x0=start - 0.4, x1=end + 0.4,
                      fillcolor="rgba(210,210,210,0.35)",
                      line_width=0, layer="below")
    return fig


def centered_title(text):
    """Keep the longer chart title within the image margins."""
    # The second title needs a slightly smaller font to fit on one line.
    return dict(text=f"<b>{text}</b>", font=dict(size=16),
                x=0.5, xanchor="center", pad=dict(b=12))


def log_axis_range(series, pad_below=0.7, pad_above=2.2):
    """Use every year to set the log scale so the chart includes earlier highs and lows."""
    return [np.log10(series.min() * pad_below),
            np.log10(series.max() * pad_above)]


def make_paper_y(log_min, log_max):
    """Convert dollars to a label position from the bottom (0) to the top (1) of the chart."""
    def converter(val):
        return (np.log10(val) - log_min) / (log_max - log_min)
    return converter


def save_chart(fig, filename):
    """Save a wide PNG so the notes below the chart fit on one line."""
    # We keep the charts alongside the data that produced them.
    path = os.path.join(OUTPUT_DIR, filename)
    fig.write_image(path, width=1300, height=780, scale=2)
    print(f"Saved: {filename}")


def fmt_dollar(val):
    """Shorten dollar labels, for example $300,000 to $300k."""
    if val >= 1e8:
        return f"${val/1e6:.0f}M"
    if val >= 1e7:
        return f"${val/1e6:.1f}M"
    if val >= 1e6:
        return f"${val/1e6:.2f}M"
    if val >= 1e3:
        return f"${val/1e3:.0f}k"
    return f"${val:.0f}"


def cum_growth(group, value_col):
    """Compare the last income value with the first available value for this group."""
    sub = df[df["group"] == group].sort_values("income_year")
    if len(sub) < 2:
        return 0
    v0    = sub[value_col].iloc[0]
    v_end = sub[value_col].iloc[-1]
    return round((v_end / v0 - 1) * 100)


def first_year(group):
    """Find the starting year for this group rather than assuming all lines start in 1979."""
    sub = df[df["group"] == group].sort_values("income_year")
    return int(sub["income_year"].iloc[0]) if len(sub) else None


# ============================================================================
# Earned income before taxes and transfers
# ============================================================================
print("\nBuilding Chart 5...")

# End values + growth labels
earned_end, earned_pct, earned_y0 = {}, {}, {}
for g in GROUPS:
    sub   = df[df["group"] == g].sort_values("income_year")
    if len(sub) == 0:
        continue
    earned_end[g] = sub["earned_real"].iloc[-1]
    earned_pct[g] = cum_growth(g, "earned_real")
    earned_y0[g]  = first_year(g)

y5_range    = log_axis_range(df["earned_real"].dropna(), pad_below=0.7, pad_above=2.2)
to_paper_y5 = make_paper_y(*y5_range)

# Move nearby labels apart without moving any of the underlying data points.
Y5_OFFSETS = {
    "Top":               -0.010,
    "Top 0.1 percent":    0.000,
    "Top 0.01 percent":   0.000,
    "Top 0.001 percent":  0.000,
    "Top 400 returns":         0.000,
}

fig5 = go.Figure()
for g in GROUPS:
    sub = df[df["group"] == g].sort_values("income_year")
    fig5.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["earned_real"],
        # Only the estimated Top 400 years get open circles. All other years stay unmarked.
        mode="lines+markers" if g == "Top 400 returns" else "lines", name=LABELS[g],
        marker=dict(symbol="circle-open", size=np.where(sub["income_year"] > 2014, 7, 0),
                    color=COLORS[g], line=dict(width=1.5)),
        line=dict(color=COLORS[g], width=2.5, dash=DASHES[g]),
    ))

# End-of-line labels: $value + growth % from group's start year
x5_label = (2022 - 1979) / (2030 - 1979) + 0.012
for g in GROUPS:
    if g not in earned_end:
        continue
    fig5.add_annotation(
        xref="paper", yref="paper",
        x=x5_label,
        y=to_paper_y5(earned_end[g]) + Y5_OFFSETS[g],
        text=f"  {fmt_dollar(earned_end[g])}  {earned_pct[g]:+}%",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(size=11, color=COLORS[g]),
    )

shade_recessions(fig5)
fig5.update_yaxes(type="log",
                  tickvals=DOLLAR_TICKS, ticktext=DOLLAR_LABELS,
                  range=y5_range,
                  title=dict(text="2022 $ per household or tax return (log scale)",
                             font=dict(size=13)),
                  **AXIS)
fig5.update_xaxes(range=[1979, 2030],
                  title=dict(text="Year", font=dict(size=13), standoff=30),
                  **AXIS)
fig5.update_layout(
    title=centered_title("Real Earned Income by Top Income Group (1979-2022)"),
    legend=LEGEND, margin=dict(l=100, r=140, t=140, b=140),
)
fig5.add_annotation(
    text="Before taxes & transfers  ·  Alternative CPI scenario  ·  CBO / IRS SOI  ·  Log scale  ·  % = cumulative real change from group's first year<br>"
         "Top 20%: per household from 1979. IRS groups: per tax return from 2001, except Top 400 from 1992. Open circles: Top 400 estimates, 2015-2022.",
    xref="paper", yref="paper", x=0.5, y=-0.19,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#555"))
save_chart(fig5, "fig_real_earned_income_top_groups.png")


# ============================================================================
# Repeat the comparison using income after taxes and transfers.
# ============================================================================
print("\nBuilding Chart 6...")

iat_end, iat_pct = {}, {}
for g in GROUPS:
    sub = df[df["group"] == g].sort_values("income_year")
    if len(sub) == 0:
        continue
    iat_end[g] = sub["iat_real"].iloc[-1]
    iat_pct[g] = cum_growth(g, "iat_real")

y6_range    = log_axis_range(df["iat_real"].dropna(), pad_below=0.7, pad_above=2.2)
to_paper_y6 = make_paper_y(*y6_range)

Y6_OFFSETS = {
    "Top":               -0.010,
    "Top 0.1 percent":    0.000,
    "Top 0.01 percent":   0.000,
    "Top 0.001 percent":  0.000,
    "Top 400 returns":         0.000,
}

fig6 = go.Figure()
for g in GROUPS:
    sub = df[df["group"] == g].sort_values("income_year")
    fig6.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["iat_real"],
        # Mark the same estimated years on both charts.
        mode="lines+markers" if g == "Top 400 returns" else "lines", name=LABELS[g],
        marker=dict(symbol="circle-open", size=np.where(sub["income_year"] > 2014, 7, 0),
                    color=COLORS[g], line=dict(width=1.5)),
        line=dict(color=COLORS[g], width=2.5, dash=DASHES[g]),
    ))

x6_label = (2022 - 1979) / (2030 - 1979) + 0.012
for g in GROUPS:
    if g not in iat_end:
        continue
    fig6.add_annotation(
        xref="paper", yref="paper",
        x=x6_label,
        y=to_paper_y6(iat_end[g]) + Y6_OFFSETS[g],
        text=f"  {fmt_dollar(iat_end[g])}  {iat_pct[g]:+}%",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(size=11, color=COLORS[g]),
    )

shade_recessions(fig6)
fig6.update_yaxes(type="log",
                  tickvals=DOLLAR_TICKS, ticktext=DOLLAR_LABELS,
                  range=y6_range,
                  title=dict(text="2022 $ per household or tax return (log scale)",
                             font=dict(size=13)),
                  **AXIS)
fig6.update_xaxes(range=[1979, 2030],
                  title=dict(text="Year", font=dict(size=13), standoff=30),
                  **AXIS)
fig6.update_layout(
    title=centered_title("Real Income After Taxes & Transfers by Top Income Group (1979-2022)"),
    legend=LEGEND, margin=dict(l=100, r=140, t=140, b=140),
)
fig6.add_annotation(
    text="After all taxes, govt & private transfers  ·  Alternative CPI scenario  ·  CBO / IRS SOI  ·  Log scale  ·  % = cumulative real change from group's first year<br>"
         "Top 20%: per household from 1979. IRS groups: per tax return from 2001, except Top 400 from 1992. Open circles: Top 400 estimates, 2015-2022.",
    xref="paper", yref="paper", x=0.5, y=-0.19,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#555"))
save_chart(fig6, "fig_real_income_after_taxes_transfers_top_groups.png")

print("\nDone.")
