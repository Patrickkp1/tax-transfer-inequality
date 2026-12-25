"""
Figures 4 to 6 and two supporting charts track household income by
quintile from 1979 to 2022.  Each point describes the households in
that fifth of the population that year.  We don't follow individual
households as they move up or down the distribution.

The first two charts show earnings and income after taxes and
transfers in 2022 dollars, using the alternative price index.

The next two charts differ in how they treat private support.  To
find what households pay to government on net, we subtract government
benefits from taxes and divide by earnings.  To see how much income
households end up with relative to earnings, we count private transfers
as well.  The two percentages need not add to 100%.

The last chart compares growth in earnings and in income after taxes
and transfers.  We show the latter in both current and constant dollars.

Inputs: the income panel and price index in output/.  Outputs: five PNGs
in the same folder.
"""

import os
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

pio.templates.default = "plotly_white"

# Input files and chart destination
HERE       = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.normpath(os.path.join(HERE, "..", "output"))
INCOME_CSV = os.path.join(OUTPUT_DIR, "income_after_taxes_transfers_panel.csv")
CPI_CSV    = os.path.join(OUTPUT_DIR, "cpi_adjusted_v3_dbpi_1979_2022.csv")

# Household averages in 2022 dollars
print(f"Loading: {INCOME_CSV}")
df = pd.read_csv(INCOME_CSV)

print(f"Loading: {CPI_CSV}")
cpi = (pd.read_csv(CPI_CSV)[["year", "True_CPI_idx"]]
         .rename(columns={"year": "income_year"}))

QUINTILES = ["Bottom", "Second", "Middle", "Fourth", "Top"]
# The national average isn't a sixth income group.
df = df[df["quintile"].isin(QUINTILES)].copy()
df = df.merge(cpi, on="income_year", how="left")

# The panel calls income after taxes and transfers "iat".  We use
# the same price adjustment for iat and earnings.  Example: if prices
# doubled between an earlier year and 2022, $30,000 becomes $60,000.
CPI_2022 = cpi.loc[cpi["income_year"] == 2022, "True_CPI_idx"].iloc[0]
df["earned_real"] = df["earned"] * CPI_2022 / df["True_CPI_idx"]
df["iat_real"]    = df["iat"]    * CPI_2022 / df["True_CPI_idx"]

print(f"Rows: {len(df)} | Years: {df['income_year'].min()}-{df['income_year'].max()}\n")

# Common scales, labels and recession shading
BASE_YEAR = 1979

COLORS = {
    "Bottom": "#1f77b4",
    "Second": "#2ca02c",
    "Middle": "#ff7f0e",
    "Fourth": "#9467bd",
    "Top":    "#d62728",
}
DASHES = {
    "Bottom": "solid",
    "Second": "dash",
    "Middle": "dot",
    "Fourth": "dashdot",
    "Top":    "solid",
}
RECESSIONS = [
    (1980, 1980), (1981, 1982), (1990, 1991),
    (2001, 2001), (2007, 2009), (2020, 2020),
]
AXIS = dict(showgrid=True, gridcolor="rgba(180,180,180,0.2)",
            zeroline=False, tickfont=dict(size=12))
LEGEND = dict(orientation="h", yanchor="bottom", y=1.02,
              xanchor="center", x=0.5, font=dict(size=13),
              bgcolor="rgba(0,0,0,0)", borderwidth=0)
DOLLAR_TICKS  = [1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000]
DOLLAR_LABELS = ["$1k", "$2k", "$5k", "$10k", "$20k", "$50k", "$100k", "$200k", "$500k", "$1M"]
POSITIONS     = [10, 30, 50, 70, 90]


def shade_recessions(fig, row=None, col=None):
    """Extend recession shading by 0.4 years at each end for visibility."""
    for start, end in RECESSIONS:
        kw = dict(x0=start - 0.4, x1=end + 0.4,
                  fillcolor="rgba(210,210,210,0.35)",
                  line_width=0, layer="below")
        if row is not None:
            kw["row"] = row
            kw["col"] = col
        fig.add_vrect(**kw)
    return fig


def centered_title(text):
    """Give each chart the same centered title style."""
    return dict(text=f"<b>{text}</b>", font=dict(size=17),
                x=0.5, xanchor="center", pad=dict(b=12))


def cum_growth(col, y0=1979, y1=2022):
    """Return the full percentage change between the two years in quintile order."""
    return [
        round((df.loc[(df["quintile"] == q) & (df["income_year"] == y1), col].values[0] /
               df.loc[(df["quintile"] == q) & (df["income_year"] == y0), col].values[0] - 1) * 100, 1)
        for q in QUINTILES
    ]


def log_axis_range(series, pad_below=0.7, pad_above=2.2):
    """Use the full series so an earlier high or low stays in view."""
    return [np.log10(series.min() * pad_below),
            np.log10(series.max() * pad_above)]


def make_paper_y(log_min, log_max):
    """Return a function that places a dollar label on the log axis.

    The height runs from 0 at the bottom to 1 at the top.  We can move
    a crowded label a little without changing the value we plot.
    """
    def converter(val):
        return (np.log10(val) - log_min) / (log_max - log_min)
    return converter


def save_chart(fig, filename):
    """Save a PNG wide enough to show the notes below the chart."""
    path = os.path.join(OUTPUT_DIR, filename)
    fig.write_image(path, width=1300, height=fig.layout.height or 780, scale=2)
    print(f"Saved: {filename}")


# Chart 1.  On the log scale, a doubling takes up the same space
# whether earnings rise from $5,000 to $10,000 or $50,000 to $100,000.
earned_end, earned_pct = {}, {}
for q in QUINTILES:
    sub   = df[df["quintile"] == q].sort_values("income_year")
    v0    = sub.loc[sub["income_year"] == BASE_YEAR, "earned_real"].values[0]
    v_end = sub["earned_real"].iloc[-1]
    earned_end[q] = v_end
    earned_pct[q] = round((v_end / v0 - 1) * 100)

y1_range   = log_axis_range(df["earned_real"].dropna(), pad_below=0.7, pad_above=2.2)
to_paper_y1 = make_paper_y(*y1_range)
Y1_OFFSETS  = {"Bottom": 0.0, "Second": 0.0, "Middle": 0.0, "Fourth": 0.0, "Top": 0.0}

fig1 = go.Figure()
for q in QUINTILES:
    sub = df[df["quintile"] == q].sort_values("income_year")
    fig1.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["earned_real"],
        mode="lines", name=q,
        line=dict(color=COLORS[q], width=2.5, dash=DASHES[q]),
    ))

x1_label = (2022 - 1979) / (2030 - 1979) + 0.012
for q in QUINTILES:
    fig1.add_annotation(
        xref="paper", yref="paper",
        x=x1_label,
        y=to_paper_y1(earned_end[q]) + Y1_OFFSETS[q],
        text=f"  ${earned_end[q]/1000:.0f}k  +{earned_pct[q]}%",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(size=11, color=COLORS[q]),
    )

shade_recessions(fig1)
fig1.update_yaxes(type="log", tickvals=DOLLAR_TICKS, ticktext=DOLLAR_LABELS,
                  range=y1_range,
                  title=dict(text="Avg Household Income (2022 $, log scale)", font=dict(size=13)), **AXIS)
fig1.update_xaxes(range=[1979, 2030],
                  title=dict(text="Year", font=dict(size=13), standoff=30), **AXIS)
fig1.update_layout(
    title=centered_title("Real Earned Income by Quintile (1979-2022)"),
    legend=LEGEND, margin=dict(l=80, r=100, t=90, b=160),
)
fig1.add_annotation(
    text="Before taxes & transfers  ·  In 2022 dollars, alternative CPI scenario  ·  Log scale  ·  +% = cumul. real growth 1979-2022<br>"
         "Grey bands = NBER recessions  ·  Source: CBO / CPS",
    xref="paper", yref="paper", x=0.5, y=-0.17,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#555"))
save_chart(fig1, "fig_real_earned_income_by_quintile.png")


# Chart 2.  Income after taxes and transfers, also in 2022 dollars.
# Use a separate log range because the spread across groups changes.
iat_end, iat_pct = {}, {}
for q in QUINTILES:
    sub   = df[df["quintile"] == q].sort_values("income_year")
    v0    = sub.loc[sub["income_year"] == BASE_YEAR, "iat_real"].values[0]
    v_end = sub["iat_real"].iloc[-1]
    iat_end[q] = v_end
    iat_pct[q] = round((v_end / v0 - 1) * 100)

y2_range    = log_axis_range(df["iat_real"].dropna(), pad_below=0.7, pad_above=2.2)
to_paper_y2 = make_paper_y(*y2_range)

Y2_OFFSETS = {
    "Bottom": -0.025,   # nudge down
    "Second":  0.000,   # true position
    "Middle": +0.025,   # nudge up
    "Fourth":  0.000,
    "Top":     0.000,
}

fig2 = go.Figure()
for q in QUINTILES:
    sub = df[df["quintile"] == q].sort_values("income_year")
    fig2.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["iat_real"],
        mode="lines", name=q,
        line=dict(color=COLORS[q], width=2.5, dash=DASHES[q]),
    ))

x2_label = (2022 - 1979) / (2030 - 1979) + 0.012
for q in QUINTILES:
    fig2.add_annotation(
        xref="paper", yref="paper",
        x=x2_label,
        y=to_paper_y2(iat_end[q]) + Y2_OFFSETS[q],
        text=f"  ${iat_end[q]/1000:.0f}k  +{iat_pct[q]}%",
        xanchor="left", yanchor="middle", showarrow=False,
        font=dict(size=12, color=COLORS[q]),
    )

shade_recessions(fig2)
fig2.update_yaxes(type="log", tickvals=DOLLAR_TICKS, ticktext=DOLLAR_LABELS,
                  range=y2_range,
                  title=dict(text="Avg Household Income (2022 $, log scale)", font=dict(size=13)), **AXIS)
fig2.update_xaxes(range=[1979, 2030],
                  title=dict(text="Year", font=dict(size=13), standoff=30), **AXIS)
fig2.update_layout(
    title=centered_title("Real Income After Taxes & Transfers by Quintile (1979-2022)"),
    legend=LEGEND, margin=dict(l=80, r=80, t=90, b=160),
)
fig2.add_annotation(
    text="After all taxes, govt & private transfers  ·  In 2022 dollars, alternative CPI scenario  ·  Log scale  ·  +% = cumul. real growth 1979-2022<br>"
         "Grey bands = NBER recessions  ·  Source: CBO / CPS",
    xref="paper", yref="paper", x=0.5, y=-0.17,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#555"))
save_chart(fig2, "fig_real_income_after_taxes_transfers_by_quintile.png")


# Chart 3.  Net taxes as a share of earnings.
# Example: $5,000 in taxes less $3,000 in government benefits leaves
# $2,000 in net taxes.  On $40,000 of earnings, that's 5%.  Benefits
# above the tax bill push the rate below zero.  Private gifts don't
# enter either side of this calculation.

# A small earnings denominator can make the bottom fifth's rate
# large in absolute terms.  Give it a separate scale so the other
# four lines don't bunch together.
net_rates = {}
for q in QUINTILES:
    sub = df[df["quintile"] == q].sort_values("income_year").copy()
    sub["net_rate"] = ((sub["taxes"] - sub["govt_transfers"])
                  / sub["earned"] * 100)
    net_rates[q] = sub

_bot = net_rates["Bottom"]["net_rate"]
_upper = pd.concat([net_rates[q]["net_rate"] for q in ["Second", "Middle", "Fourth", "Top"]])
bot_y_min = float(_bot.min()) - 100
bot_y_max = float(_bot.max()) + 50
up_y_min  = float(_upper.min()) - 10
up_y_max  = float(_upper.max()) + 10

fig3 = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    row_heights=[0.5, 0.5],
    vertical_spacing=0.12,
    subplot_titles=["Bottom Quintile", "Second through Top Quintile"],
)

fig3.add_trace(go.Scatter(
    x=net_rates["Bottom"]["income_year"],
    y=net_rates["Bottom"]["net_rate"].round(1),
    mode="lines", name="Bottom",
    line=dict(color=COLORS["Bottom"], width=2.5),
    hovertemplate="Year %{x}<br>Net tax rate: %{y:.1f}%<extra>Bottom</extra>",
    showlegend=True,
), row=1, col=1)

# The lowest rate marks the largest net benefit relative to earnings.
# That needn't be the year of the largest benefit in dollars.
_bot_df = net_rates["Bottom"]
_bot_min_idx = _bot_df["net_rate"].idxmin()
_bot_min_yr  = int(_bot_df.loc[_bot_min_idx, "income_year"])
_bot_min_val = float(_bot_df.loc[_bot_min_idx, "net_rate"])
fig3.add_annotation(
    x=_bot_min_yr, y=_bot_min_val,
    text=f"{_bot_min_yr} trough: {_bot_min_val:.0f}%",
    xanchor="right", showarrow=True, arrowhead=2,
    ax=-50, ay=-40,
    arrowcolor=COLORS["Bottom"], arrowwidth=1.5,
    font=dict(size=10, color=COLORS["Bottom"]),
    bgcolor="rgba(255,255,255,0.85)",
    bordercolor=COLORS["Bottom"], borderwidth=1,
    row=1, col=1,
)

for q in ["Second", "Middle", "Fourth", "Top"]:
    sub = net_rates[q]
    fig3.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["net_rate"].round(1),
        mode="lines", name=q,
        line=dict(color=COLORS[q], width=2.5, dash=DASHES[q]),
        hovertemplate=f"Year %{{x}}<br>Net tax rate: %{{y:.1f}}%<extra>{q}</extra>",
        showlegend=True,
    ), row=2, col=1)

for row in [1, 2]:
    shade_recessions(fig3, row=row, col=1)
    fig3.add_hline(y=0, line_dash="dot",
                   line_color="rgba(0,0,0,0.4)", line_width=1.5,
                   row=row, col=1)

fig3.update_yaxes(range=[bot_y_min, bot_y_max], title_text="Net Tax Rate (%)",
                  row=1, col=1, **AXIS)
fig3.update_yaxes(range=[up_y_min, up_y_max], title_text="Net Tax Rate (%)",
                  row=2, col=1, **AXIS)
fig3.update_xaxes(range=[1979, 2023], row=2, col=1, **AXIS)
fig3.update_xaxes(range=[1979, 2023], row=1, col=1, **AXIS)

# Legend below the plot, so it doesn't run into the panel titles.
LEGEND_BELOW = dict(orientation="h", yanchor="top", y=-0.12,
                    xanchor="center", x=0.5, font=dict(size=12),
                    bgcolor="rgba(0,0,0,0)", borderwidth=0)

fig3.update_layout(
    title=centered_title("Net Tax Rate by Income Quintile (1979-2022)"),
    legend=LEGEND_BELOW, height=820,
    margin=dict(l=80, r=50, t=90, b=180),
)
fig3.add_annotation(
    text=("(Taxes − Government Transfers) ÷ Earned Income · "
          "Negative = net recipient · Positive = net payer<br>"
          "Grey bands = NBER recessions · Source: CBO / CPS"),
    xref="paper", yref="paper", x=0.5, y=-0.20,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#666"))
save_chart(fig3, "fig_effective_tax_rate_by_quintile.png")


# Chart 4.  A value of 100% doesn't necessarily mean zero net taxes.
# Example: a household pays $500 more in taxes than it gets back from
# government.  A $500 private gift brings its income back to earnings,
# but it still paid government $500 on net.

iat_by_q = {}
for q in QUINTILES:
    sub = df[df["quintile"] == q].sort_values("income_year").copy()
    sub["iat_pct"] = sub["iat"] / sub["earned"] * 100
    iat_by_q[q] = sub

_iat_bot = iat_by_q["Bottom"]["iat_pct"]
_iat_upper = pd.concat([iat_by_q[q]["iat_pct"] for q in ["Second", "Middle", "Fourth", "Top"]])
bot_y_lo = max(0.0, float(_iat_bot.min()) - 100)
bot_y_hi = float(_iat_bot.max()) + 150
up_y_lo  = float(_iat_upper.min()) - 10
up_y_hi  = float(_iat_upper.max()) + 15

fig3b = make_subplots(
    rows=2, cols=1,
    shared_xaxes=True,
    row_heights=[0.5, 0.5],
    vertical_spacing=0.12,
    subplot_titles=["Bottom Quintile", "Second through Top Quintile"],
)

fig3b.add_trace(go.Scatter(
    x=iat_by_q["Bottom"]["income_year"],
    y=iat_by_q["Bottom"]["iat_pct"].round(1),
    mode="lines", name="Bottom",
    line=dict(color=COLORS["Bottom"], width=2.5),
    hovertemplate="Year %{x}<br>IAT/Earned: %{y:.1f}%<extra>Bottom</extra>",
    showlegend=True,
), row=1, col=1)

for q in ["Second", "Middle", "Fourth", "Top"]:
    sub = iat_by_q[q]
    fig3b.add_trace(go.Scatter(
        x=sub["income_year"], y=sub["iat_pct"].round(1),
        mode="lines", name=q,
        line=dict(color=COLORS[q], width=2.5, dash=DASHES[q]),
        hovertemplate=f"Year %{{x}}<br>IAT/Earned: %{{y:.1f}}%<extra>{q}</extra>",
        showlegend=True,
    ), row=2, col=1)

for row in [1, 2]:
    shade_recessions(fig3b, row=row, col=1)
    fig3b.add_hline(y=100, line_dash="dot",
                    line_color="rgba(0,0,0,0.4)", line_width=1.5,
                    row=row, col=1)

fig3b.update_yaxes(range=[bot_y_lo, bot_y_hi], title_text="IAT ÷ Earned (%)",
                   row=1, col=1, **AXIS)
fig3b.update_yaxes(range=[up_y_lo, up_y_hi], title_text="IAT ÷ Earned (%)",
                   row=2, col=1, **AXIS)
fig3b.update_xaxes(range=[1979, 2023], row=2, col=1, **AXIS)
fig3b.update_xaxes(range=[1979, 2023], row=1, col=1, **AXIS)

LEGEND_BELOW_3B = dict(orientation="h", yanchor="top", y=-0.12,
                       xanchor="center", x=0.5, font=dict(size=12),
                       bgcolor="rgba(0,0,0,0)", borderwidth=0)

fig3b.update_layout(
    title=centered_title("Income After Taxes as % of Earned Income (1979-2022)"),
    legend=LEGEND_BELOW_3B, height=820,
    margin=dict(l=80, r=50, t=90, b=170),
)
fig3b.add_annotation(
    text=("(Earned + Govt + Private Transfers − Taxes) ÷ Earned Income  ·  100% = income equals earnings<br>"
          "Grey bands = NBER recessions  ·  Source: CBO / CPS"),
    xref="paper", yref="paper", x=0.5, y=-0.18,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#666"))
save_chart(fig3b, "fig_iat_pct_of_earned_by_quintile.png")


# Chart 5.  Compare the two current-dollar lines to see how growth
# differs before and after taxes and transfers.  Compare the two
# after-tax lines to see how much the price adjustment matters.
nom_before = cum_growth("earned")
nom_after  = cum_growth("iat")
real_after = cum_growth("iat_real")

fig4 = go.Figure()
fig4.add_trace(go.Scatter(x=POSITIONS, y=nom_before, mode="lines+markers",
    name="Nominal - before T&T",
    line=dict(color="#1f77b4", width=2.5),
    marker=dict(size=10, symbol="circle", color="#1f77b4")))
fig4.add_trace(go.Scatter(x=POSITIONS, y=nom_after, mode="lines+markers",
    name="Nominal - after T&T",
    line=dict(color="#2ca02c", width=2.5, dash="dash"),
    marker=dict(size=10, symbol="diamond", color="#2ca02c")))
fig4.add_trace(go.Scatter(x=POSITIONS, y=real_after, mode="lines+markers",
    name="Real (bias-adjusted CPI) - after T&T",
    line=dict(color="#d62728", width=2.5, dash="dot"),
    marker=dict(size=10, symbol="square", color="#d62728")))

fig4.update_xaxes(tickvals=POSITIONS, ticktext=QUINTILES,
                  title=dict(text="Quintile", font=dict(size=13)), **AXIS)
fig4.update_yaxes(title=dict(text="Cumulative Growth (%)", font=dict(size=13)), **AXIS)
fig4.update_layout(
    title=centered_title("Cumulative Income Growth 1979-2022: Nominal vs. Real"),
    legend=LEGEND, margin=dict(l=70, r=80, t=120, b=170),
)

# Put the green labels above the points and reserve the space below
# for the other two series.
for x, y in zip(POSITIONS, nom_after):
    fig4.add_annotation(x=x, y=y, text=f"{y:.0f}%", showarrow=False,
        font=dict(size=11, color="#2ca02c"),
        xanchor="center", yanchor="bottom", yshift=10)

# Shift the first two blue labels left to clear the red ones.
blue_cfg = [
    dict(xanchor="right",  yanchor="top", xshift=-6, yshift=-6),
    dict(xanchor="right",  yanchor="top", xshift=-6, yshift=-6),
    dict(xanchor="center", yanchor="top", xshift=0,  yshift=-8),
    dict(xanchor="center", yanchor="top", xshift=0,  yshift=-8),
    dict(xanchor="center", yanchor="top", xshift=0,  yshift=-8),
]
for i, (x, y) in enumerate(zip(POSITIONS, nom_before)):
    c = blue_cfg[i]
    fig4.add_annotation(x=x, y=y, text=f"{y:.0f}%", showarrow=False,
        font=dict(size=11, color="#1f77b4"),
        xanchor=c["xanchor"], yanchor=c["yanchor"],
        xshift=c["xshift"], yshift=c["yshift"])

# Place the red labels last, beside or below the other values.
red_cfg = [
    dict(xanchor="left",   yanchor="middle", xshift=10, yshift=0),
    dict(xanchor="left",   yanchor="top",    xshift=10, yshift=0),
    dict(xanchor="center", yanchor="top",    xshift=0,  yshift=-22),
    dict(xanchor="center", yanchor="top",    xshift=0,  yshift=-22),
    dict(xanchor="center", yanchor="top",    xshift=0,  yshift=-22),
]
for i, (x, y) in enumerate(zip(POSITIONS, real_after)):
    c = red_cfg[i]
    fig4.add_annotation(x=x, y=y, text=f"{y:.0f}%", showarrow=False,
        font=dict(size=11, color="#d62728"),
        xanchor=c["xanchor"], yanchor=c["yanchor"],
        xshift=c["xshift"], yshift=c["yshift"])

# The footnote is added last so update_layout can't overwrite it.
fig4.add_annotation(
    text="Blue = nominal before T&T  ·  Green = nominal after T&T  ·  Red = real (bias-adjusted CPI) after T&T<br>"
         "Source: CBO / CPS  ·  Alternative CPI assumes annual quality and new-product adjustments.",
    xref="paper", yref="paper", x=0.5, y=-0.18,
    xanchor="center", yanchor="top", showarrow=False,
    align="center", font=dict(size=11, color="#555"))

save_chart(fig4, "fig_cumulative_income_growth_nominal_vs_real.png")
print("\nAll five charts complete.")
