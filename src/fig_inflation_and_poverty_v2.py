"""
fig_inflation_and_poverty_v2.py

v2: the poverty panel starts in 1979 (IPUMS data, poverty_rates_v2.csv).

Figure 3 of the paper, two panels:
  Left:  cumulative inflation, 1979-2022, CPI-U, chained CPI and bias-adjusted CPI
         (from output/cpi_adjusted_v3_dbpi_1979_2022.csv)
  Right: share of people in poverty, 1979-2022: official, after taxes and
         transfers, and after taxes and transfers with bias-adjusted thresholds
         (from output/poverty_rates_v2.csv, made by src/poverty_after_taxes_transfers_v2.py)

Output: output/fig_inflation_and_poverty_v2.png
"""

import os
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUTPUT_DIR") or os.path.join(os.path.dirname(HERE), "output")

cpi = pd.read_csv(os.path.join(OUT, "cpi_adjusted_v3_dbpi_1979_2022.csv"))
pov = pd.read_csv(os.path.join(OUT, "poverty_rates_v2.csv"))

BLUE, RED, GREEN = "#636EFA", "#EF553B", "#00CC96"

fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.12,
                    subplot_titles=("Inflation since 1979, three price indexes",
                                    "Share of people in poverty, three measures"))

# left panel: inflation
left = [("CPI_U_cum", "CPI-U (official)", "solid", BLUE),
        ("Chained_cum", "Chained CPI/PCEPI", "dash", RED),
        ("True_CPI_cum", "Bias-adjusted CPI", "dot", GREEN)]
for col, name, dash, color in left:
    fig.add_trace(go.Scatter(x=cpi.year, y=cpi[col], mode="lines", name=name,
                             line=dict(width=3, dash=dash, color=color), legend="legend"),
                  row=1, col=1)
    end = float(cpi.loc[cpi.year == 2022, col].iloc[0])
    fig.add_annotation(x=2022.6, y=end, text=f"+{end:.0f}%", showarrow=False, xanchor="left",
                       font=dict(size=21, color=color), row=1, col=1)

# right panel: poverty
right = [("official", "Official (cash income before taxes)", "solid", BLUE),
         ("after_taxes_transfers", "After taxes and transfers", "dash", RED),
         ("after_taxes_transfers_bias_cpi", "After taxes and transfers, bias-adjusted thresholds", "dot", GREEN)]
for col, name, dash, color in right:
    fig.add_trace(go.Scatter(x=pov.year, y=pov[col], mode="lines", name=name,
                             line=dict(width=3, dash=dash, color=color), legend="legend2"),
                  row=1, col=2)
    end = float(pov.loc[pov.year == 2022, col].iloc[0])
    fig.add_annotation(x=2022.6, y=end, text=f"{end:.1f}%", showarrow=False, xanchor="left",
                       font=dict(size=21, color=color), row=1, col=2)

fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", width=1500, height=800,
                  font=dict(size=21), margin=dict(t=70, b=220, l=90, r=110),
                  legend=dict(yanchor="top", y=-0.2, xanchor="center", x=0.21, font=dict(size=20)),
                  legend2=dict(yanchor="top", y=-0.2, xanchor="center", x=0.79, font=dict(size=20)))
fig.update_annotations(font_size=25, selector=dict(text="Inflation since 1979, three price indexes"))
fig.update_annotations(font_size=25, selector=dict(text="Share of people in poverty, three measures"))
fig.update_xaxes(showgrid=True, gridcolor="#ebebeb", dtick=5, tick0=1980, title_text="Year")
fig.update_xaxes(range=[1979, 2025], row=1, col=1)
fig.update_xaxes(range=[1979, 2025], row=1, col=2)
fig.update_yaxes(showgrid=True, gridcolor="#ebebeb")
fig.update_yaxes(title_text="Cumulative % change since 1979", dtick=50, row=1, col=1)
fig.update_yaxes(title_text="% of people below the poverty line", rangemode="tozero", row=1, col=2)
fig.update_traces(cliponaxis=False)

path = os.path.join(OUT, "fig_inflation_and_poverty_v2.png")
fig.write_image(path, scale=1.5)
print("saved", path)
