"""
Figure 3 puts two different percentages side by side.

On the left, 100% means prices have doubled since 1979.  It could
take decades to get there.  We compare CPI-U with a series that
joins PCE to chained CPI-U, then show how that second series changes
when we deduct an assumed annual bias.  We don't measure the bias here.

On the right, 10% means one person in ten lived below the poverty
line that year.  To see how much the choice of price index matters,
compare the two after-tax rates: we hold family resources fixed and
change only how we update the thresholds for inflation.

For comparison we include the official rate and, when available,
the Supplemental Poverty Measure (SPM).

Inputs (in output/): cpi_adjusted_v3_dbpi_1979_2022.csv and
poverty_rates.csv.  Output: output/fig_inflation_and_poverty.png.
"""

import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUTPUT_DIR") or os.path.join(os.path.dirname(HERE), "output")

cpi = pd.read_csv(os.path.join(OUT, "cpi_adjusted_v3_dbpi_1979_2022.csv"))
# The poverty script already compared each family's resources with
# both thresholds.  Applying the price index to the rates would adjust
# the wrong quantity.
pov = pd.read_csv(os.path.join(OUT, "poverty_rates.csv"))

# The SPM column joins Columbia's historical estimates through 2008
# to Census estimates from 2009 on.  If the column is absent or empty,
# omit the line.  Missing estimates don't mean nobody was poor.
has_spm = "spm" in pov.columns and pov["spm"].notna().any()
poverty_title = "Share of people in poverty"
BLUE, RED, GREEN, GRAY = "#636EFA", "#EF553B", "#00CC96", "#7F7F7F"

fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.12,
                    subplot_titles=("Inflation since 1979, three price indexes",
                                    poverty_title))

# The cumulative columns start at 0%, unlike the indexes, which start at 100.
left = [("CPI_U_cum", "CPI-U (official)", "solid", BLUE),
        ("Chained_cum", "PCE / chained CPI-U", "dash", RED),
        ("True_CPI_cum", "Alternative CPI scenario", "dot", GREEN)]
for col, name, dash, color in left:
    fig.add_trace(go.Scatter(x=cpi.year, y=cpi[col], mode="lines", name=name,
                             line=dict(width=3, dash=dash, color=color), legend="legend"),
                  row=1, col=1)
    end = float(cpi.loc[cpi.year == 2022, col].iloc[0])
    fig.add_annotation(x=2022.6, y=end, text=f"+{end:.0f}%", showarrow=False, xanchor="left",
                       font=dict(size=21, color=color), row=1, col=1)

# Plot each annual poverty rate as reported, without subtracting its 1979 value.
right = [("official", "Official (cash income before taxes)", "solid", BLUE),
         ("spm", "Supplemental Poverty Measure (SPM)", "dashdot", GRAY),
         ("after_taxes_transfers", "After taxes and transfers", "dash", RED),
         ("after_taxes_transfers_bias_cpi", "After taxes and transfers, alternative thresholds", "dot", GREEN)]
for col, name, dash, color in right:
    if col == "spm" and not has_spm:
        continue
    fig.add_trace(go.Scatter(x=pov.year, y=pov[col], mode="lines", name=name,
                             line=dict(width=3, dash=dash, color=color), legend="legend2"),
                  row=1, col=2)
    end = float(pov.loc[pov.year == 2022, col].iloc[0])
    if pd.isna(end):
        continue
    fig.add_annotation(x=2022.6, y=end, text=f"{end:.1f}%", showarrow=False, xanchor="left",
                       font=dict(size=21, color=color), row=1, col=2)

fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", width=1500, height=800,
                  font=dict(size=21), margin=dict(t=70, b=220, l=90, r=110),
                  legend=dict(yanchor="top", y=-0.2, xanchor="center", x=0.21, font=dict(size=20)),
                  legend2=dict(yanchor="top", y=-0.2, xanchor="center", x=0.79, font=dict(size=20)))
fig.update_annotations(font_size=25, selector=dict(text="Inflation since 1979, three price indexes"))
fig.update_annotations(font_size=25, selector=dict(text=poverty_title))
fig.update_xaxes(showgrid=True, gridcolor="#ebebeb", dtick=5, tick0=1980, title_text="Year")
fig.update_xaxes(range=[1979, 2025], row=1, col=1)
fig.update_xaxes(range=[1979, 2025], row=1, col=2)
fig.update_yaxes(showgrid=True, gridcolor="#ebebeb")
fig.update_yaxes(title_text="Cumulative % change since 1979", dtick=50, row=1, col=1)
fig.update_yaxes(title_text="% of people below the poverty line", rangemode="tozero", row=1, col=2)
fig.update_traces(cliponaxis=False)

path = os.path.join(OUT, "fig_inflation_and_poverty.png")
fig.write_image(path, scale=1.5)
print("saved", path)
