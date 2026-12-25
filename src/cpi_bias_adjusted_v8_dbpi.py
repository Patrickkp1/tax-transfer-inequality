#!/usr/bin/env python3
"""
cpi_bias_adjusted_v8_dbpi.py
============================

Three price indexes, 1979-2022 (1979 = 100), plus a medical-care check.

    CPI-U              = the official BLS consumer price index

    Chained            = BEA's PCE price index (1979-1999), spliced to BLS's
                         chained CPI-U (2000-2022)

    Bias-adjusted CPI  = Chained, with each year's log growth reduced by
                         the assumed remaining quality and new-product bias:

                             0.60 pp a year   1980-1999   Boskin et al. (1996)
                             0.37 pp a year   2000-2022   Lebow and Rudd (2003),
                                                          also used by Moulton
                                                          (2018, Table 5)

How would the price index change if the same adjustment applied every
year within each period?  The studies above supply the estimates of
0.60 and 0.37 percentage points (pp).  We choose how long to apply them.
For example, Boskin's estimate covers 1995-96, but we use it from 1980
through 1999.  BLS publishes no all-items bias series.  The adjusted CPI
is a scenario, not a measurement of how far the official CPI is off.

    https://www.ssa.gov/history/reports/boskinrpt.html
    https://www.brookings.edu/wp-content/uploads/2018/07/Moulton-report-v2.pdf

The chained CPI-U begins in December 1999.  For 1979-1999 we use BEA's
PCE price index, a chained Fisher index.  We put the two series on the
same scale by matching their annual averages in 2000.

The change from 1999 to 2000 still comes from PCE, even though we
start using the smaller adjustment of 0.37 pp in 2000.  The first
change based entirely on chained CPI-U averages is from 2000 to 2001.

The gap between CPI-U and Chained reflects more than substitution.  PCE
and CPI weight items differently and cover different spending (BEA FAQ
555).  PCE counts spending by and on behalf of households and nonprofits,
while the CPI counts households' out-of-pocket spending.  We label the
difference "Gap vs PCEPI/C-CPI-U" rather than call it substitution bias.

    https://www.bea.gov/help/faq/555

We use log growth rates, as in Boskin et al. (1996, footnote 40: "All
annual growth rates calculated in this report are logarithmic").  We
subtract the assumed bias as follows:

    log(adjusted, this year) - log(adjusted, last year)
        = log(chained, this year) - log(chained, last year) - bias / 100

    Example: chained prices rise 3.00% in log terms and the bias is
    0.60 pp, so the adjusted index rises 2.40% in log terms.  After 20
    such years the adjusted index is chained / exp(20 x 0.006), or
    about chained / 1.127.

We report cumulative changes as ordinary percentages of the base-year
index, not as sums of annual log growth rates.

Shelter.  We make no separate shelter adjustment.  The sign of the shelter
bias is contested: Boskin et al. put it at +0.25 pp a year, while Gordon
(2006) finds the CPI rent index is biased downward.

    https://www.nber.org/papers/w11776

Medical check (not used by any other script).  We compare the medical
components of CPI-U and chained CPI-U with BLS's Disease-Based Price Index
(DBPI).  The DBPI tracks the cost of treating a condition rather than the
price of each service.  We look for BLS's preferred version: All Diseases,
Cumulative, Adjusted quantities, Comorbidity adjusted, Smoothed.  If we find
no exact match, we warn and take the first row matching the first three
criteria.  We measure changes from each period's first annual average:
2000-2018 (2000 = 0%) and 2019-2022 (2019 = 0%).
  - 2000 is the chained CPI's first full year (it starts in December 1999).
    https://www.bls.gov/osmr/research-papers/2010/pdf/st100060.pdf
  - BLS says the DBPIs are not directly comparable across January 2019.
    https://www.bls.gov/pir/disease/technical-documentation_2024.pdf
BLS also revises the DBPI, so older downloads may give different numbers.

Inputs
------
FRED (downloaded when the script runs, no API key):
    CPIAUCSL         CPI-U, all items (BLS)
    PCEPI            PCE price index (BEA, NIPA Table 2.8.4)
    SUUR0000SA0      Chained CPI-U, all items (BLS)
    CPIMEDSL         CPI-U, medical care (BLS)
    SUUR0000SAM      Chained CPI-U, medical care (BLS)
    CUSR0000SAH1     CPI-U, shelter (exported only)
    SUUR0000SAH1     Chained CPI-U, shelter (exported only)
    CUSR0000SETB01   CPI-U, gasoline (exported only)
                     https://data.bls.gov/timeseries/CUSR0000SETB01
BLS DBPI (download by hand from https://www.bls.gov/pir/diseasehome.htm,
"DBPIs for 17 Broad Categories (XLSX)", and save it next to this script as
dbpis-for-17-broad-categories.xlsx).  If the file is missing or unreadable,
we skip the DBPI comparison and chart.  The CSV still includes both CPI
medical series and their changes over each period.

Sources
-------
Boskin, Dulberger, Gordon, Griliches and Jorgenson (1996), Toward a More
    Accurate Measure of the Cost of Living, Senate Finance Committee.
Lebow and Rudd (2003), "Measurement Error in the Consumer Price Index:
    Where Do We Stand?", Journal of Economic Literature 41(1), Table 1.
Moulton (2018), The Measurement of Output, Prices, and Productivity,
    Brookings, Table 5.
Gordon (2006), NBER Working Paper 11776.
BLS, Disease-Based Price Index technical documentation (October 2024).

Output: output/cpi_adjusted_v3_dbpi_1979_2022.csv
        output/cpi_headline_v3.png  (the three indexes)
        output/cpi_medical_v3.png   (the medical check, if the DBPI loads)

Usage:
    pip install pandas numpy requests plotly kaleido openpyxl
    python cpi_bias_adjusted_v8_dbpi.py
"""

import os
import io
import warnings
import requests
import numpy as np
import pandas as pd
import plotly.graph_objects as go

warnings.filterwarnings("ignore")  # Suppress Python warnings, including those from pandas and openpyxl


# ----------------------------------------------------------------------------
# File paths
# ----------------------------------------------------------------------------
# The script lives in <repo>/src/.  The output goes to <repo>/output/.

HERE = os.path.dirname(os.path.abspath(__file__))  # Folder this script is saved in


# Walk up from the script's folder until we reach the project folder,
# the one that contains data/raw (or output/).

def find_repo_root(start):
    cur = os.path.abspath(start)  # The folder we're checking now

    for _ in range(8):  # Check at most 8 folders, starting with this one
        if (os.path.isdir(os.path.join(cur, "data", "raw"))
                or os.path.isdir(os.path.join(cur, "output"))):
            return cur  # Found it, so this is the project folder

        parent = os.path.dirname(cur)  # One folder up

        if parent == cur:
            break  # Already at the top, so there's nowhere higher to look

        cur = parent  # Move up one folder and check again

    return os.path.abspath(start)  # Nothing found, so fall back to the starting folder


REPO_ROOT = find_repo_root(HERE)

# Outputs are written to output/, unless the OUTPUT_DIR setting points elsewhere.
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")

os.makedirs(OUTPUT_DIR, exist_ok=True)  # Create the output folder if it doesn't exist yet


def out_path(filename):
    # Full path of a file inside the output folder.
    return os.path.join(OUTPUT_DIR, filename)


# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------

YEARS = list(range(1979, 2023))  # Years in the output (1979 is the base year)

# FRED series to download (see the docstring for what each one is).
SERIES = ["CPIAUCSL", "PCEPI", "SUUR0000SA0",
          "CPIMEDSL", "SUUR0000SAM", "CUSR0000SAH1", "SUUR0000SAH1", "CUSR0000SETB01"]

# Each entry gives the first year, last year and assumed annual bias in
# percentage points.  The CSV shows 0.60 for 1979, but 1979 is the base.
# We first apply the adjustment to growth from 1979 to 1980.
BIAS_SCHEDULE = [
    (1979, 1999, 0.60),   # Boskin et al. (1996)
    (2000, 2022, 0.37),   # Lebow and Rudd (2003) and Moulton (2018), Table 5
]

# Medical check periods, each with its own base year (the first year).
MED_PERIODS = [(2000, 2018), (2019, 2022)]

FRED_BASE = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="  # FRED's CSV download address

DBPI_FILE = os.path.join(HERE, "dbpis-for-17-broad-categories.xlsx")  # BLS DBPI, saved by hand


# ----------------------------------------------------------------------------
# Step 1: Download the FRED series
# ----------------------------------------------------------------------------
# We average the available monthly or quarterly FRED values for each year.
# Example: monthly CPI of 100, 101, ..., 111 -> 105.5 for the year.

def fetch_fred(series_id):
    r = requests.get(FRED_BASE + series_id, timeout=30)  # Download the CSV
    r.raise_for_status()                                  # Stop if the download failed

    data = pd.read_csv(io.StringIO(r.text))     # Read the CSV text into a table
    data.columns = ["date", "value"]            # FRED's two columns: date and value
    data["date"] = pd.to_datetime(data["date"])
    data["year"] = data["date"].dt.year
    data["value"] = pd.to_numeric(data["value"], errors="coerce")  # "." (missing) becomes blank

    # Average of the year's values, one row per year.
    annual = data.groupby("year")["value"].mean().reset_index()
    return annual.rename(columns={"value": series_id})


print("Fetching FRED data...")
df = pd.DataFrame({"year": YEARS})  # One row per year, one column per series

for sid in SERIES:
    df = df.merge(fetch_fred(sid), on="year", how="left")  # Add this series as a column
    print(f"  downloaded {sid}")


# ----------------------------------------------------------------------------
# Step 2: Load the BLS Disease-Based Price Index (optional)
# ----------------------------------------------------------------------------
# The DBPI file has one row per index version and one column per month
# ("199812", "199901", ...).  We pick BLS's preferred version and average the
# months to one value per year.

def load_dbpi(filepath):
    # No file: skip the medical check and say where to get it.
    if not os.path.exists(filepath):
        print(f"  [INFO] DBPI file not found at '{filepath}'.")
        print("         Download from: https://www.bls.gov/pir/diseasehome.htm")
        print("         File: 'DBPIs for 17 Broad Categories (XLSX)'")
        return None

    try:
        raw = pd.read_excel(filepath, sheet_name="Index", header=0)

        # Month columns are 6-digit names like "201901" (year + month).
        date_cols = []
        for c in raw.columns:
            if isinstance(c, str) and len(c) == 6 and c.isdigit():
                date_cols.append(c)
        dates = pd.to_datetime([f"{c[:4]}-{c[4:6]}-01" for c in date_cols])

        # BLS's preferred version: All Diseases, Cumulative, Adjusted quantities,
        # Comorbidity adjusted, Smoothed.
        preferred = (
            (raw["Disease Selected"] == "All Diseases") &
            (raw["Index Type"] == "Cumulative") &
            (raw["Fixed Quantities or Adjusted Quantities"] == "Adjusted") &
            (raw["Comorbidity Adjustment"] == "Adjustment") &
            (raw["Smoothed Quantities"] == "Smooth")
        )
        row = raw[preferred]

        # If no row matches all five criteria, keep the first three.
        # The first matching row may or may not adjust for comorbidity
        # or smooth quantities.
        if len(row) == 0:
            print("  [WARN] Could not find preferred DBPI spec. Trying without comorbidity adjustment...")
            fallback = (
                (raw["Disease Selected"] == "All Diseases") &
                (raw["Index Type"] == "Cumulative") &
                (raw["Fixed Quantities or Adjusted Quantities"] == "Adjusted")
            )
            row = raw[fallback].iloc[[0]]

        # Monthly values -> yearly averages.
        monthly = pd.Series(row[date_cols].iloc[0].astype(float).values, index=dates)
        annual = monthly.resample("YE").mean()   # One average per calendar year
        annual.index = annual.index.year         # Label each value by its year

        result = annual.reset_index()
        result.columns = ["year", "dbpi_cumulative"]
        print(f"  DBPI loaded: {result.year.min()}-{result.year.max()}")
        return result

    except Exception as e:
        # If we can't read the index, report why and skip the DBPI comparison.
        print(f"  [WARN] Could not parse DBPI: {e}")
        return None


print("\nLoading DBPI...")
dbpi = load_dbpi(DBPI_FILE)
if dbpi is not None:
    df = df.merge(dbpi, on="year", how="left")  # Add the DBPI as a column

HAVE_DBPI = "dbpi_cumulative" in df.columns  # True if the medical check can run


# ----------------------------------------------------------------------------
# Step 3: Chained index (PCE before 2000, chained CPI-U from 2000)
# ----------------------------------------------------------------------------
# Rescaling the earlier PCE values preserves their growth rates.
# Example: if the 2000 averages are 102 for chained CPI-U and 85 for PCE,
# multiply PCE by 102 / 85 = 1.2.  A 1990 value of 70 becomes 84.

ccpi_2000 = df.loc[df.year == 2000, "SUUR0000SA0"].values[0]  # Chained CPI-U, 2000
pce_2000  = df.loc[df.year == 2000, "PCEPI"].values[0]        # PCE, 2000
scale = ccpi_2000 / pce_2000

df["Chained_spliced"] = np.where(df.year < 2000, df["PCEPI"] * scale, df["SUUR0000SA0"])

# Rebase CPI-U and Chained to 100 in 1979.
# Example: CPI-U = 72.6 in 1979 and 292.7 in 2022 -> 2022 = 403.2.
for new_col, source_col in [("CPI_U_idx", "CPIAUCSL"), ("Chained_idx", "Chained_spliced")]:
    base = df.loc[df.year == 1979, source_col].values[0]  # The 1979 value
    df[new_col] = df[source_col] / base * 100


# ----------------------------------------------------------------------------
# Step 4: Bias-adjusted CPI
# ----------------------------------------------------------------------------
# We subtract the assumed bias from each year's log growth after 1979.
# Adding those adjustments gives the log gap between the two indexes:
#
#     adjusted = chained / exp(sum of the yearly biases / 100)
#
# Example: 1980-1982 at 0.60 pp a year -> exp(0.018) = 1.0182, so a
# chained index of 120 in 1982 becomes 120 / 1.0182 = 117.9.

def get_bias(year):
    # The bias (pp a year) for one year, from BIAS_SCHEDULE.
    for first, last, bias in BIAS_SCHEDULE:
        if first <= year <= last:
            return bias
    raise SystemExit(f"ERROR: no quality bias set for {year}.")


bias_by_year = []   # Scheduled bias (pp), including the unused base-year value
deflators = []      # exp(running total of the bias / 100), 1.0 in 1979
cum_log_bias = 0.0  # Running total of the bias since 1979, in log points

for year in df["year"]:
    bias = get_bias(year)
    bias_by_year.append(bias)

    if year == 1979:
        deflators.append(1.0)                 # Base year: no adjustment yet
    else:
        cum_log_bias += bias / 100            # Add this year's bias to the running total
        deflators.append(np.exp(cum_log_bias))

df["quality_bias_pp"] = bias_by_year
df["cum_quality_deflator"] = deflators
df["True_CPI_idx"] = df["Chained_idx"] / df["cum_quality_deflator"]  # Bias-adjusted CPI, 1979 = 100

# Cumulative % change since 1979.  Example: index 274.5 -> +174.5%.
df["CPI_U_cum"]    = df["CPI_U_idx"]    - 100
df["Chained_cum"]  = df["Chained_idx"]  - 100
df["True_CPI_cum"] = df["True_CPI_idx"] - 100


# ----------------------------------------------------------------------------
# Step 5: Medical check, in two separate periods
# ----------------------------------------------------------------------------
# For each medical index and period: % change from the period's first year.
# Years outside the period are left blank, so the periods are never joined.
# Example: an index of 110 in 2000 and 143 in 2018 -> +30% for 2000-2018.

med_cols = [("CPIMEDSL", "cpi_med_cum"), ("SUUR0000SAM", "ccpi_med_cum")]  # (index, output name)
if HAVE_DBPI:
    med_cols.append(("dbpi_cumulative", "dbpi_cum"))

for source_col, out_col in med_cols:
    for start, end in MED_PERIODS:
        name = f"{out_col}_{start}_{end}"                      # e.g. cpi_med_cum_2000_2018
        base = df.loc[df.year == start, source_col].values[0]  # Value in the base year
        in_period = (df.year >= start) & (df.year <= end)
        df[name] = np.where(in_period, df[source_col] / base * 100 - 100, np.nan)


# ----------------------------------------------------------------------------
# Step 6: Print a summary
# ----------------------------------------------------------------------------

print("\n-- Cumulative % change since 1979 ---------------------------------------")
print(f"{'Year':>6}  {'CPI-U':>8}  {'Chained':>9}  {'BiasAdj':>9}  {'Gap':>10}")
print("-" * 52)

# Every fifth year, plus 2022.
for yr in sorted(set(list(range(1979, 2023, 5)) + [2022])):
    r = df.loc[df.year == yr].iloc[0]
    print(f"{int(yr):>6}  {r.CPI_U_cum:>7.1f}%  {r.Chained_cum:>8.1f}%  "
          f"{r.True_CPI_cum:>8.1f}%  {r.CPI_U_cum - r.True_CPI_cum:>9.1f}pp")

# 2022 totals.  These are gaps between series, not measured CPI overstatements.
r22 = df.loc[df.year == 2022].iloc[0]
print("\n-- 2022 totals ------------------------------------------------------------")
print(f"  CPI-U:                        +{r22.CPI_U_cum:.1f}%")
print(f"  Chained CPI/PCEPI:            +{r22.Chained_cum:.1f}%")
print(f"  Bias-adjusted CPI:            +{r22.True_CPI_cum:.1f}%")
print(f"  Gap vs PCEPI/C-CPI-U:         {r22.CPI_U_cum - r22.Chained_cum:.1f}pp")
print(f"  Assumed quality/NP bias:      {r22.Chained_cum - r22.True_CPI_cum:.1f}pp")
print(f"  Total gap (scenario):         {r22.CPI_U_cum - r22.True_CPI_cum:.1f}pp")

# Medical check: % change over each period, by index.
if HAVE_DBPI:
    print("\n-- Medical care check -----------------------------------------------------")
    for start, end in MED_PERIODS:
        r_end = df.loc[df.year == end].iloc[0]  # Last year of the period
        print(f"  CPI Medical  {start}-{end}:   +{r_end[f'cpi_med_cum_{start}_{end}']:.1f}%")
        print(f"  Chained CPI  {start}-{end}:   +{r_end[f'ccpi_med_cum_{start}_{end}']:.1f}%")
        print(f"  DBPI         {start}-{end}:   +{r_end[f'dbpi_cum_{start}_{end}']:.1f}%")


# ----------------------------------------------------------------------------
# Step 7: Save the CSV
# ----------------------------------------------------------------------------
# Other scripts read True_CPI_idx, CPI_U_idx and True_CPI_cum from this file.
# The True_CPI columns refer to the scenario, not an observed price index.

out_cols = ["year", "CPI_U_idx", "Chained_idx", "True_CPI_idx",
            "CPI_U_cum", "Chained_cum", "True_CPI_cum",
            "quality_bias_pp", "cum_quality_deflator",
            "CPIMEDSL", "SUUR0000SAM",
            "CUSR0000SAH1", "SUUR0000SAH1", "CUSR0000SETB01"]
if HAVE_DBPI:
    out_cols.append("dbpi_cumulative")

# The medical % changes: one column per index and period.
for source_col, out_col in med_cols:
    for start, end in MED_PERIODS:
        out_cols.append(f"{out_col}_{start}_{end}")

csv_path = out_path("cpi_adjusted_v3_dbpi_1979_2022.csv")
df[out_cols].round(4).to_csv(csv_path, index=False)
print(f"\nCSV saved: {csv_path}")


# ----------------------------------------------------------------------------
# Step 8: Chart 1 - the three indexes, 1979-2022
# ----------------------------------------------------------------------------

# (column, legend label, line style, color)
series_specs = [
    ("CPI_U_cum",    "CPI-U Official",    "solid", "#636EFA"),
    ("Chained_cum",  "Chained CPI/PCEPI", "dash",  "#EF553B"),
    ("True_CPI_cum", "Bias-adjusted CPI", "dot",   "#00CC96"),
]

fig1 = go.Figure()

# One line per index.
for col, name, dash, color in series_specs:
    fig1.add_trace(go.Scatter(
        x=df.year, y=df[col], mode="lines", name=name,
        line=dict(width=2.8, dash=dash, color=color)
    ))

# Label each line's 2022 value at the right edge.  yo nudges the labels apart.
for (col, name, dash, color), yo in zip(series_specs, [10, 0, -10]):
    val = float(df.loc[df.year == 2022, col].values[0])
    fig1.add_annotation(x=2023, y=val + yo, text=f"+{val:.0f}%",
                        showarrow=False, xanchor="left", font=dict(size=12, color=color))

fig1.update_layout(
    title=dict(text="US Inflation: Official vs Bias-Adjusted (1979–2022)", font=dict(size=18)),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    plot_bgcolor="white", paper_bgcolor="white", width=980, height=520,
    margin=dict(t=90, b=65, l=75, r=90), xaxis_range=[1979, 2025],
)
fig1.update_xaxes(title_text="Year", dtick=5, tick0=1980, showgrid=True, gridcolor="#ebebeb")
fig1.update_yaxes(title_text="Cum. % Change", showgrid=True, gridcolor="#ebebeb", dtick=50)
fig1.update_traces(cliponaxis=False)  # Let the end labels sit outside the plot area

headline_path = out_path("cpi_headline_v3.png")
fig1.write_image(headline_path)
print(f"Chart saved: {headline_path}")


# ----------------------------------------------------------------------------
# Step 9: Chart 2 - medical check, 2000-2018 and 2019-2022
# ----------------------------------------------------------------------------
# One line per index and period, with a gap at the January 2019 break.

if HAVE_DBPI:
    # (column prefix, legend label, line style, color)
    med_specs = [
        ("cpi_med_cum",  "CPI Medical (Official)", "solid", "#636EFA"),
        ("ccpi_med_cum", "Chained CPI Medical",    "dash",  "#EF553B"),
        ("dbpi_cum",     "DBPI (Disease-Based)",   "dot",   "#00CC96"),
    ]

    fig2 = go.Figure()

    # yo nudges each index's end labels apart so they don't overlap.
    for (col, name, dash, color), yo in zip(med_specs, [3, -3, 0]):
        for i, (start, end) in enumerate(MED_PERIODS):
            df_med = df[(df.year >= start) & (df.year <= end)]  # Rows in this period
            period_col = f"{col}_{start}_{end}"

            fig2.add_trace(go.Scatter(
                x=df_med.year, y=df_med[period_col], mode="lines", name=name,
                showlegend=(i == 0), legendgroup=name,   # One legend entry per index
                line=dict(width=2.8, dash=dash, color=color)
            ))

            # Label the end of each period with its % change.
            val = float(df_med.loc[df_med.year == end, period_col].values[0])
            fig2.add_annotation(x=end + 0.3, y=val + yo, text=f"+{val:.0f}%",
                                showarrow=False, xanchor="left", font=dict(size=11, color=color))

    # Shade the January 2019 break (DBPIs not comparable across it).
    fig2.add_vrect(x0=2018.5, x1=2019.5, fillcolor="rgba(255,165,0,0.12)", line_width=0)
    fig2.add_annotation(x=2019, y=0.15, yref="paper", yanchor="bottom", text="Jan 2019<br>break",
                        showarrow=False, font=dict(size=10, color="darkorange"), xanchor="center")

    fig2.update_layout(
        title=dict(text="Medical Inflation: CPI vs Disease-Based PI (2000–2018 and 2019–2022)",
                   font=dict(size=17)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        plot_bgcolor="white", paper_bgcolor="white", width=980, height=500,
        margin=dict(t=90, b=65, l=75, r=90), xaxis_range=[1999.5, 2024],
    )
    fig2.update_xaxes(title_text="Year", dtick=3, showgrid=True, gridcolor="#ebebeb")
    fig2.update_yaxes(title_text="Cum % Chg (2000=0, then 2019=0)", showgrid=True, gridcolor="#ebebeb")
    fig2.update_traces(cliponaxis=False)  # Let the end labels sit outside the plot area

    medical_path = out_path("cpi_medical_v3.png")
    fig2.write_image(medical_path)
    print(f"Chart saved: {medical_path}")


print(f"\nDone. Output folder: {OUTPUT_DIR}")
