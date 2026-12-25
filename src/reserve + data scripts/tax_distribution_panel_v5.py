"""
tax_distribution_panel_v5.py
============================

Builds a long-format panel of federal and state & local taxes per household
by income quintile, 1979-2022.  For each income year and each of the five
quintiles, the panel reports per-household dollars from:

    Federal taxes
        Personal income tax (CBO Table 07, per-HH averages)
        Payroll taxes — OASDI + HI + FUTA (CBO Table 07)
        Other federal — excise + customs + estate/gift + state UI deposits +
                        railroad UI + railroad retirement + other retirement
                        (CBO T07 + OMB control totals)
        Corporate income tax is NOT included in the household burden, since
        households don't write a check for it directly.

    State and local
        General + selective sales taxes  → distributed via BLS CEX consumption shares
        State individual income taxes    → distributed via CPS STATETAX shares
        Property taxes on owner-occupied homes (BEA) → distributed via CPS PROPTAX
        Property taxes paid by businesses are NOT included, the same way the
        corporate income tax is not included.
        Motor vehicle + other S&L taxes  → distributed via BLS CEX consumption shares

Data architecture
-----------------
National control totals come from administrative sources: CBO supplemental
tables 01, 07, and 12 for federal taxes and household counts; OMB Historical
Tables 2.1, 2.4, and 2.5 (FY2027 budget, actuals through FY2025) for
excise/customs/estate/gift/unemployment/railroad/other-retirement breakdowns;
the OMB Public Budget Database receipts file (FUTA, 1984+) and BEA NIPA
Table 3.6 line 9 (FUTA, 1979-1983) to remove FUTA, which CBO already counts
in payroll taxes; the TPC/Census State & Local Government Finance
extract (results.csv) for S&L aggregates except property tax; and BEA's
taxes on owner-occupied housing (FRED A2016C1A027NBEA) for household
property tax.

Quintile-level distribution weights come from CBO Table 12 (federal),
CPS ASEC microdata via the IPUMS extract (state income tax and property
tax), and the BLS Consumer Expenditure Survey panel (sales and motor
vehicle taxes).  CPS person records are summed to the household
(YEAR + SERIAL) and households are ranked the way CBO ranks them: market
income divided by the square root of household size, with each quintile
holding 20% of people (not households).

v3 changes (vs v2)
------------------
1. OMB Historical Tables updated from the FY2022 budget (2021-2022 were
   estimates and could not be parsed, so v2 silently used FY2020) to the
   FY2027 budget.  get_omb_row() now stops if a year is missing instead of
   falling back to an earlier year.
2. FUTA removed from the OMB unemployment-insurance total, since CBO payroll
   taxes already include it.  What remains is state UI deposits and railroad
   UI, which CBO does not count.
3. CPS weights are built from all household members, not just the
   reference person (v2 used RELATE == 101 rows only, so wages and the
   ranking income were the head's alone).

v4 changes (vs v3)
------------------
1. CPS households are ranked the CBO way (size-adjusted market income,
   equal numbers of people per quintile), so CPS-based shares line up with
   CBO's quintiles.  Per-household S&L amounts divide by CBO Table 01
   households in each quintile instead of total households / 5.
2. State income tax shares come from STATETAX (Census tax model, ASEC
   1992+), not wages.  Income years 1979-1990 use the 1991 shares.
   Negative STATETAX (refundable state credits) is kept and nets out.
3. Property tax is the tax on owner-occupied homes from BEA (FRED
   A2016C1A027NBEA), split by PROPTAX (Census tax model, ASEC 1992-2018).
   Income years 1979-1990 use 1991 shares; 2018-2022 use 2017 shares.
   Business property tax is left out.
The CPS extract must include STATETAX, PROPTAX and FILESTAT.

v5 changes (vs v4)
------------------
1. Estate and gift taxes are split by Treasury's estimates of who pays them
   (decedents), not by CBO income tax shares.  Shares come from
   data/raw/treasury_ota/treasury_estate_gift_shares.csv:
     1979-2008  Treasury OTA Paper 85, Table 12 (2000 income levels)
     2009-2015  Treasury OTA 2016 current-law table (same pre-2018 law)
     2016-2022  Treasury OTA current-law table for that year
   Shares are rescaled to sum to 100% (Treasury leaves out families with
   negative income).
2. New output column fed_estate (estate and gift tax per household).  It is
   already inside fed_other; it is reported separately so the top-groups
   script can split it within the top quintile.

Output: output/tax_distribution_panel.csv
"""

import os
import sys
import glob
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


# ----------------------------------------------------------------------------
# File paths — repo-aware
# ----------------------------------------------------------------------------
# This script is meant to live at <repo>/src/.  It walks up the directory
# tree until it finds a "data/raw" folder, then searches recursively for
# input files.  Output goes to <repo>/output/.
#
# Override either folder by setting the DATA_ROOT or OUTPUT_DIR env vars.

# ----------------------------------------------------------------------------
# CBO dollar conversion
# ----------------------------------------------------------------------------
# CBO supplemental tables report every dollar value in constant 2022 dollars,
# deflated with the BEA PCE price index (see the README in the CBO zip).
# Everything else in this pipeline (CPS, BEA, OMB, SSA, S&L finance) is
# nominal, so CBO dollar columns are converted to nominal before use:
#     nominal = value_2022_dollars * PCE[year] / PCE[2022]
# Share/percent tables (T12) and household counts (T01) are not converted.

def cbo_to_nominal(df, pce_file):
    pce = pd.read_csv(pce_file)
    pce["year"] = pd.to_datetime(pce.iloc[:, 0]).dt.year
    pce_2022 = float(pce.loc[pce["year"] == 2022].iloc[0, 1])
    factor = dict(zip(pce["year"], pce.iloc[:, 1] / pce_2022))
    df = df.copy()
    years = pd.to_numeric(df["year"], errors="coerce")
    missing = sorted(set(years.dropna().astype(int)) - set(factor))
    if missing:
        raise ValueError(f"PCE index missing years: {missing}")
    skip = {"household_type", "income_group", "year"}
    for col in df.columns:
        if col in skip:
            continue
        vals = pd.to_numeric(df[col], errors="coerce")
        if vals.notna().any():
            df[col] = vals * years.map(factor)
    return df


HERE = os.path.dirname(os.path.abspath(__file__))


def find_repo_root(start):
    cur = os.path.abspath(start)
    for _ in range(8):
        if os.path.isdir(os.path.join(cur, "data", "raw")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.abspath(start)


REPO_ROOT  = find_repo_root(HERE)
DATA_ROOT  = os.environ.get("DATA_ROOT")  or os.path.join(REPO_ROOT, "data", "raw")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR") or os.path.join(REPO_ROOT, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def find_file(pattern, base_dir=None, must_exist=False):
    """Recursively search `base_dir` (DATA_ROOT by default) for a file
    matching `pattern`.  Returns the latest match (alphabetical sort), or
    None.  Raises FileNotFoundError when must_exist=True and nothing matches."""
    base_dir = base_dir or DATA_ROOT
    matches = sorted(glob.glob(os.path.join(base_dir, "**", pattern),
                               recursive=True))
    if matches:
        return matches[-1]
    if must_exist:
        raise FileNotFoundError(
            f"No file matching '{pattern}' found under {base_dir}"
        )
    return None


def find_cbo_table(table_num):
    """Find a CBO supplemental table CSV by number (1-13).
    CBO ships these as 'households_ranked_by_market_inc_table_NN_*_1979_*.csv'.
    Returns the latest match.  Raises FileNotFoundError if nothing matches."""
    pattern = f"households_ranked_by_market_inc_table_{table_num:02d}_*_1979_*.csv"
    return find_file(pattern, must_exist=True)


def normalize_cbo_columns(df):
    """CBO has shipped two file vintages with slightly different column names.
    Rename the abbreviated 2022-vintage names to the 2018-vintage names that
    downstream code expects."""
    renames = {
        "market_inc":          "market_income",
        "business_inc":        "business_income",
        "positive_rental_inc": "positive_rental_income",
        "other_market_inc":    "other_market_income",
        "individual_inc_tax":  "individual_income_tax",
        "corporate_inc_tax":   "corporate_income_tax",
    }
    return df.rename(columns={k: v for k, v in renames.items() if k in df.columns})


def load_tpc_sl_finance(year, filepath):
    """Load State & Local Government Finance aggregates for a single year
    from the TPC/Census results.csv extract.

    The CSV format:
      * line 1: "Level: State and Local"
      * line 2: "Unit:Total (thousands), Nominal"
      * line 3: column header row
    Values have a leading $ and are in thousands.

    Returns a dict with keys: total_taxes, property, general_sales,
    selective_sales, individual_income, corporate_income, other_taxes."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"TPC S&L Finance file not found: {filepath}")

    df = pd.read_csv(filepath, header=2, low_memory=False)
    state_col = df.columns[0]
    year_col  = df.columns[1]

    mask = (df[state_col] == "United States") & (df[year_col] == year)
    row = df[mask]
    if row.empty:
        # Year column may be stored as string
        mask2 = (df[state_col] == "United States") & (
            df[year_col].astype(str).str.strip() == str(year)
        )
        row = df[mask2]
    if row.empty:
        available = sorted(df[df[state_col] == "United States"][year_col].unique())
        raise ValueError(f"Year {year} not in {filepath}. Available: {available}")
    row = row.iloc[0]

    def get_col(partials):
        """Find first column whose name contains any partial string, parse as $ thousands."""
        for col in df.columns:
            cl = col.lower()
            for p in partials:
                if p.lower() in cl:
                    raw = str(row[col]).replace("$", "").replace(",", "").strip()
                    try:
                        return float(raw)
                    except (ValueError, TypeError):
                        return np.nan
        return np.nan

    total_taxes     = get_col(["(R05)", "total taxes"])
    property_tax    = get_col(["(R06)", "property tax"])
    general_sales   = get_col(["(R09)", "gen sales", "general gen sales"])
    selective_sales = get_col(["(R10)", "select sales"])
    individual_inc  = get_col(["(R27)", "individual income tax (t40)"])
    corporate_inc   = get_col(["(R28)", "corp net income"])

    # Residual "other taxes" picks up motor vehicle licenses, severance, etc.
    components = [property_tax, general_sales, selective_sales,
                  individual_inc, corporate_inc]
    known_sum = sum(x for x in components if not np.isnan(x))
    other_taxes = (total_taxes - known_sum) if not np.isnan(total_taxes) else np.nan

    return {
        "total_taxes":       total_taxes,
        "property":          property_tax,
        "general_sales":     general_sales,
        "selective_sales":   selective_sales,
        "individual_income": individual_inc,
        "corporate_income":  corporate_inc,
        "other_taxes":       other_taxes,
    }


# ---------------------------------------------------------------------------
# Constants and label mappings
# ---------------------------------------------------------------------------

income_years_to_run = range(1979, 2023)

# CBO income_group labels as they appear in the raw CSVs
cbo_quintile_keys = [
    "lowest_quintile",
    "second_quintile",
    "middle_quintile",
    "fourth_quintile",
    "highest_quintile",
]

# Display labels (Title Case) and short internal keys
quintile_display_labels = ["Bottom", "Second", "Middle", "Fourth", "Top"]
quintile_short_keys     = ["bottom", "second", "middle", "fourth", "top"]

# Maps the BLS CEX CSV's verbose quintile labels to our short keys
cex_label_to_short_key = {
    "Q1 (Bottom 20%)": "bottom",
    "Q2 (Second 20%)": "second",
    "Q3 (Middle 20%)": "middle",
    "Q4 (Fourth 20%)": "fourth",
    "Q5 (Top 20%)":    "top",
}

# CPS "not in universe" sentinel values — any value at or above these is
# a placeholder (not actual income) and should be treated as zero
niu_sentinels = {
    "INCWAGE":  99999999, "INCBUS":   99999999, "INCFARM":  99999999,
    "INCDIVID":  9999999, "INCINT":    9999999, "INCRENT":   9999999,
    "INCRETIR": 99999999, "HHINCOME":  9999999, "INCDRT":   99999999,
    "STATETAX":  9999997, "PROPTAX":     99997,
}

# Ranking helpers (same in every script that ranks CPS households).
# ECEC: BLS benefits ≈ 21.6% of compensation; used only to rank households,
# so wage earners' employer benefits count toward their rank like in CBO.
ECEC_RATE = 0.216


def ranking_income(people, survey_year):
    """Person-level market income used only to rank households."""
    if survey_year < 1988:
        capital = people["INCDRT"] + people["INCINT"]
    else:
        capital = people["INCDIVID"] + people["INCINT"] + people["INCRENT"]
    benefit_proxy = people["INCWAGE"].clip(lower=0) * ECEC_RATE / (1 - ECEC_RATE)
    return (people["INCWAGE"] + people["INCBUS"] + people["INCFARM"]
            + capital + people["INCRETIR"] + benefit_proxy)


def cbo_style_quintiles(rank_income, n_people, hh_weight):
    """Quintile 0-4 for each household, CBO style: rank by income divided by
    the square root of household size; each quintile holds 20% of people."""
    adjusted = rank_income.values / np.sqrt(np.maximum(n_people.values, 1))
    order  = np.argsort(adjusted, kind="mergesort")
    people = (hh_weight.values * n_people.values)[order]
    cum    = np.cumsum(people)
    q_sorted = np.minimum(((cum - people / 2) / cum[-1] * 5).astype(int), 4)
    q = np.empty(len(order), dtype=int)
    q[order] = q_sorted
    return q

# ---------------------------------------------------------------------------
# Step -1: Load the BLS CEX year-specific expenditure share panel
# ---------------------------------------------------------------------------
# The CEX panel tells us how total household consumption spending is split
# across quintiles in each year. We use this to distribute sales taxes and
# motor-vehicle / other S&L taxes, since consumption is a better proxy for
# those burdens than income.

def load_cex_weights_panel():
    """
    Read the BLS CEX expenditure-share CSV and return a nested dict:
      {income_year -> {quintile_short_key -> normalized_weight}}

    Derivation of weights:
      1984–1992: weight_q = Q_avg_dollars / sum(Q1..Q5 avg dollars)
                 (BLS CEX Table 1 — equal consumer unit counts per quintile)
      1993:      direct percent shares from BLS CEX Table 1100
      1994–2022: direct percent shares from BLS CEX Table 55 / Table 1101
      1979–1983: 1984 proxy weights (no BLS CEX data before 1984)
    """
    cex_file = find_file(
        "cex_sales_tax_distribution_weights_detailed_COMPLETE.csv"
    )
    if cex_file is None or not os.path.exists(cex_file):
        raise FileNotFoundError(
            "CEX weights file not found under DATA_ROOT.\n"
            "Place cex_sales_tax_distribution_weights_detailed_COMPLETE.csv "
            "anywhere under data/raw/ (e.g. data/raw/bls_ce/)."
        )

    df = pd.read_csv(cex_file)
    panel = {}
    for _, row in df.iterrows():
        year    = int(row["year"])
        q_short = cex_label_to_short_key.get(row["quintile"])
        if q_short is None:
            continue
        if year not in panel:
            panel[year] = {}
        panel[year][q_short] = float(row["normalized_weight"])

    return panel


def get_cex_shares_for_year(cex_panel, income_year):
    """
    Return the CEX expenditure shares for a given income year.
    Falls back to the nearest earlier year if this exact year isn't in the panel.
    """
    if income_year in cex_panel:
        return cex_panel[income_year]

    # Try nearest earlier year first (we prefer not to extrapolate forward)
    earlier_years = sorted(y for y in cex_panel if y <= income_year)
    if earlier_years:
        return cex_panel[max(earlier_years)]

    # Last resort: use the earliest available year (shouldn't happen with 1979+ coverage)
    return cex_panel[min(cex_panel)]


print("=" * 70)
print("STEP -1: Loading BLS CEX year-specific expenditure share panel...")
print("=" * 70)

cex_panel = load_cex_weights_panel()
print(f"  Loaded CEX weights for years: {min(cex_panel)}–{max(cex_panel)}")
print(f"  Example 2017 weights: {cex_panel.get(2017)}")

# Keep 2017 shares handy as a last-resort fallback constant
cex_shares_2017_fallback = cex_panel.get(2017, {
    "bottom": 0.087, "second": 0.131, "middle": 0.168,
    "fourth": 0.226, "top":    0.389,
})

# ---------------------------------------------------------------------------
# Helper: safe numeric conversion
# ---------------------------------------------------------------------------

def to_float_safe(raw_value):
    """
    Convert a cell value to float, returning NaN if it can't be parsed.
    Handles comma-formatted numbers (e.g., "1,234") and strips whitespace.
    """
    try:
        cleaned = str(raw_value).replace(",", "").strip()
        if set(cleaned).issubset(set(".-0123456789")):
            return float(cleaned)
        return np.nan
    except Exception:
        return np.nan

# ---------------------------------------------------------------------------
# Step 0: Load the full CPS ASEC panel (done once, reused across all years)
# ---------------------------------------------------------------------------
# The CPS provides person-level income and homeownership data. We use it to
# figure out how property taxes and state income taxes are distributed across
# quintiles, since those burdens track homeownership and wages respectively.

def find_cps_file():
    """Return the full path to the CPS extract file, or None if not found."""
    return find_file("cps_00015.csv")

print("=" * 70)
print("STEP 0: Loading CPS ASEC panel (all survey years)...")
print("=" * 70)

cps_filepath = find_cps_file()
if cps_filepath is None:
    print("ERROR: No CPS ASEC file found.")
    sys.exit(1)

print(f"  File: {cps_filepath}")
raw_cps = pd.read_csv(cps_filepath, low_memory=False)
print(f"  Loaded {len(raw_cps):,} person records")

# Zero out any NIU sentinel values so they don't contaminate income calculations
for col_name, threshold in niu_sentinels.items():
    if col_name in raw_cps.columns:
        raw_cps[col_name] = pd.to_numeric(raw_cps[col_name], errors="coerce").fillna(0)
        raw_cps.loc[raw_cps[col_name] >= threshold, col_name] = 0
    else:
        raw_cps[col_name] = 0.0

# Make sure all income/weight/ownership columns are numeric types
for col_name in list(niu_sentinels.keys()) + ["ASECWTH", "FILESTAT"]:
    if col_name in raw_cps.columns:
        raw_cps[col_name] = pd.to_numeric(raw_cps[col_name], errors="coerce").fillna(0)

print(f"  Survey years: {sorted(raw_cps['YEAR'].unique())[0]}–{sorted(raw_cps['YEAR'].unique())[-1]}")
for needed in ("SERIAL", "STATETAX", "PROPTAX", "FILESTAT"):
    if needed not in pd.read_csv(cps_filepath, nrows=0).columns:
        sys.exit(f"ERROR: CPS extract needs {needed}. Add it to the IPUMS extract.")

# BEA taxes on owner-occupied housing ($B, calendar year) — household property tax
_bea_prop_file = find_file("A2016C1A027NBEA.csv", must_exist=True)
_bea_prop = pd.read_csv(_bea_prop_file)
owner_property_tax_billions = {int(str(d)[:4]): float(v)
                               for d, v in zip(_bea_prop.iloc[:, 0], _bea_prop.iloc[:, 1])}

# Treasury estimates of who pays estate and gift taxes (percent by income group)
_estate_file = find_file("treasury_estate_gift_shares.csv", must_exist=True)
estate_share_table = pd.read_csv(_estate_file)

def estate_source_for_year(year):
    """Which Treasury table to use for a given income year."""
    if year <= 2008:
        return "paper85_2000"
    if year <= 2015:
        return "ota_2016"
    return f"ota_{year}"

def estate_quintile_shares(year):
    """Quintile shares of estate and gift tax for one year, summing to 1."""
    t = estate_share_table[estate_share_table.source_id == estate_source_for_year(year)]
    if t.empty:
        sys.exit(f"ERROR: no Treasury estate shares for {year}")
    g = dict(zip(t.group, t.share_pct))
    top = sum(v for k, v in g.items() if k not in ("p0_20", "p20_40", "p40_60", "p60_80"))
    raw = {"bottom": g["p0_20"], "second": g["p20_40"], "middle": g["p40_60"],
           "fourth": g["p60_80"], "top": top}
    total = sum(raw.values())
    return {q: v / total for q, v in raw.items()}

# ---------------------------------------------------------------------------
# Step 1: Load CBO Tables 01, 07, and 12 (all years at once)
# ---------------------------------------------------------------------------
# We load all three tables up front rather than re-reading the file each year.
# Table 01 gives us household counts, Table 07 gives per-HH federal taxes,
# and Table 12 gives us quintile shares for distributing OMB-only line items.

print("\nSTEP 1: Loading CBO Tables 01, 07, 12...")

def load_full_cbo_table(table_number):
    """Load a multi-year CBO supplemental CSV, normalize column names, return DataFrame."""
    file_path = find_cbo_table(table_number)
    print(f"  T{table_number:02d}: {os.path.basename(file_path)}")
    df = pd.read_csv(file_path)
    df = normalize_cbo_columns(df)
    return df

cbo_table01 = load_full_cbo_table(1)
cbo_table07 = load_full_cbo_table(7)
cbo_table07 = cbo_to_nominal(cbo_table07, find_file("PCEPI_annual*.csv", must_exist=True))   # 2022 $ -> nominal
cbo_table12 = load_full_cbo_table(12)


def slice_cbo_for_year(full_cbo_df, year, household_type="all_households"):
    """
    Filter a CBO DataFrame to a specific year and household type,
    then set income_group as the index for easy row lookups.
    Returns None if no matching rows are found.
    """
    mask = (full_cbo_df["household_type"] == household_type) & (full_cbo_df["year"] == year)
    subset = full_cbo_df[mask].copy()
    if subset.empty:
        return None
    return subset.set_index("income_group")

# ---------------------------------------------------------------------------
# Step 2: Parse OMB Budget Historical Tables (done once for all fiscal years)
# ---------------------------------------------------------------------------
# OMB tables give us national aggregates for tax categories that CBO doesn't
# break out at the quintile level (customs, estate/gift, state UI, etc.).
# We'll use those aggregates alongside CBO quintile shares to distribute them.

print("\nSTEP 2: Parsing OMB Budget Historical Tables...")


def parse_omb_table21(file_path):
    """
    Parse OMB Table 2.1 (Receipts by Source).
    Returns a DataFrame indexed by fiscal year with columns for each receipt category.
    """
    raw = pd.read_excel(file_path, header=None)

    # Column positions for each receipt category (0-based)
    col_positions = {
        "individual_income": 1, "corporate_income": 2,
        "social_insurance":  3, "excise_taxes":     6,
        "other_receipts":    7, "total_receipts":   8,
    }

    records = []
    for _, row in raw.iloc[4:].iterrows():
        year_val = to_float_safe(row[0])
        if np.isnan(year_val) or not (1940 <= year_val <= 2030):
            continue
        record = {"year": int(year_val)}
        for field, col_idx in col_positions.items():
            record[field] = to_float_safe(row[col_idx])
        records.append(record)

    return pd.DataFrame(records).set_index("year")


def parse_omb_table24(file_path):
    """
    Parse OMB Table 2.4 (Social Insurance & Excise Breakdown).
    Returns a DataFrame indexed by fiscal year.

    Key rows used (0-based row indices in the spreadsheet):
      Row 7  = OASI payroll taxes
      Row 8  = DI payroll taxes
      Row 9  = HI (Medicare) payroll taxes
      Row 12 = Railroad retirement trust fund receipts
      Row 13 = Railroad SSA-equivalent receipts
      Row 18 = Unemployment insurance total (FUTA + state deposits + railroad UI)
      Row 22 = Other retirement taxes
      Row 23 = Total social insurance receipts
      Row 53 = Total excise taxes
    """
    raw = pd.read_excel(file_path, header=None)

    # Row 2 of the spreadsheet contains fiscal years as column headers
    year_to_col = {}
    for col_idx in range(1, raw.shape[1]):
        try:
            year_val = int(float(raw.iloc[2, col_idx]))
            if 1940 <= year_val <= 2030:
                year_to_col[year_val] = col_idx
        except (ValueError, TypeError):
            pass

    def clean_cell(raw_value):
        """Convert a cell to float, returning 0.0 for blank or placeholder values."""
        cleaned = str(raw_value).replace(",", "").strip()
        if cleaned in ("nan", "..........", "", "*", "—", "N/A"):
            return 0.0
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    # Map field names to their row index in the spreadsheet
    row_index_map = {
        "oasi":                  7,
        "di":                    8,
        "hi":                    9,
        "railroad_trust":       12,
        "railroad_ssa_equiv":   13,
        "unemployment_insurance": 18,
        "other_retirement":     22,
        "total_social_insurance": 23,
        "total_excise":         53,
    }

    records = []
    for year_val, col_idx in sorted(year_to_col.items()):
        record = {"year": year_val}
        for field, row_idx in row_index_map.items():
            record[field] = clean_cell(raw.iloc[row_idx, col_idx])

        # Derived aggregates
        record["oasdi"]            = record["oasi"] + record["di"]
        record["cbo_payroll"]      = record["oasdi"] + record["hi"]
        record["railroad"]         = record["railroad_trust"] + record["railroad_ssa_equiv"]
        record["non_cbo_social"]   = (record["unemployment_insurance"] +
                                      record["other_retirement"] + record["railroad"])
        records.append(record)

    return pd.DataFrame(records).set_index("year")


def parse_omb_table25(file_path):
    """
    Parse OMB Table 2.5 (Other Receipts Breakdown).
    Returns a DataFrame indexed by fiscal year.
    """
    raw = pd.read_excel(file_path, header=None)

    col_positions = {
        "total_other":    1, "estate_gift":    2,
        "customs_duties": 3, "misc_total":     4,
        "fed_reserve":    5, "misc_other":     6,
    }

    records = []
    for _, row in raw.iloc[4:].iterrows():
        year_val = to_float_safe(row[0])
        if np.isnan(year_val) or not (1940 <= year_val <= 2030):
            continue
        record = {"year": int(year_val)}
        for field, col_idx in col_positions.items():
            record[field] = to_float_safe(row[col_idx])
        records.append(record)

    return pd.DataFrame(records).set_index("year")


def find_omb_file(glob_pattern, table_label):
    """
    Find an OMB file by recursive search under DATA_ROOT. Returns the most
    recent match.  Raises FileNotFoundError if nothing is found.
    """
    found = find_file(glob_pattern)
    if found is None:
        raise FileNotFoundError(
            f"No OMB {table_label} file found under DATA_ROOT "
            f"matching: {glob_pattern}"
        )
    return found


# Patterns are forgiving — the year prefix and "(1)"/"(2)" suffixes added by
# browser re-downloads are all matched.
omb_t21_path = find_omb_file("BUDGET-*-TAB-3-1*.xls*", "Table 2.1")
omb_t24_path = find_omb_file("BUDGET-*-TAB-3-4*.xls*", "Table 2.4")
omb_t25_path = find_omb_file("BUDGET-*-TAB-3-5*.xls*", "Table 2.5")

print(f"  OMB T21: {os.path.basename(omb_t21_path)}")
print(f"  OMB T24: {os.path.basename(omb_t24_path)}")
print(f"  OMB T25: {os.path.basename(omb_t25_path)}")

omb21 = parse_omb_table21(omb_t21_path)
omb24 = parse_omb_table24(omb_t24_path)
omb25 = parse_omb_table25(omb_t25_path)

print(f"  OMB T21 years: {omb21.index.min()}–{omb21.index.max()}")
print(f"  OMB T24 years: {omb24.index.min()}–{omb24.index.max()}")
print(f"  OMB T25 years: {omb25.index.min()}–{omb25.index.max()}")


def get_omb_row(omb_df, year):
    """
    Return the OMB row for a given fiscal year.  Stops if the year is
    missing (e.g., an "estimate" column) rather than using another year.
    """
    if year not in omb_df.index:
        sys.exit(f"ERROR: OMB table has no actual data for FY{year}. "
                 f"Download a newer budget's Historical Tables.")
    return omb_df.loc[year]


# FUTA receipts.  CBO's payroll taxes already include FUTA, so it is taken
# out of the OMB unemployment-insurance total to avoid counting it twice.
#   1984+     : OMB Public Budget Database receipts (BUDGET-*-DB-3.xlsx),
#               accounts 804201 "General Taxes, FUTA, Unemployment Trust Fund"
#               and 012100 "Federal Unemployment Tax Act Taxes". $ thousands.
#   1979-1983 : the database lumps FUTA with state deposits, so BEA NIPA
#               Table 3.6 line 9 "Federal unemployment tax" (series CON150,
#               calendar year, $ millions) is used instead.
omb_db_receipts_path = find_file("BUDGET-*-DB-3.xlsx", must_exist=True)
bea_futa_path        = find_file("NipaDataA_CON150.csv", must_exist=True)
print(f"  OMB receipts DB: {os.path.basename(omb_db_receipts_path)}")

db_receipts = pd.read_excel(omb_db_receipts_path)
db_futa = db_receipts[db_receipts["Account Code"].isin([804201, 12100])]

bea_futa = pd.read_csv(bea_futa_path)
bea_futa["Value"] = pd.to_numeric(bea_futa["Value"].astype(str).str.replace(",", ""))
bea_futa = dict(zip(bea_futa["Period"].astype(int), bea_futa["Value"]))

futa_millions = {}
for yr in income_years_to_run:
    if yr >= 1984:
        futa_millions[yr] = pd.to_numeric(db_futa[str(yr)], errors="coerce").sum() / 1000.0
    else:
        futa_millions[yr] = float(bea_futa[yr])
print(f"  FUTA ($M): 1979={futa_millions[1979]:,.0f}  2000={futa_millions[2000]:,.0f}  2022={futa_millions[2022]:,.0f}")

# ---------------------------------------------------------------------------
# Step 3: Build CPS distributional weights for a single income year
# ---------------------------------------------------------------------------
# State income tax shares follow STATETAX and property tax shares follow
# PROPTAX, both from the Census Bureau's tax model in the ASEC.  Sales and
# motor-vehicle/other taxes follow BLS CEX consumption shares.

STATETAX_FIRST_INCOME_YEAR = 1991   # ASEC 1992+
PROPTAX_FIRST_INCOME_YEAR  = 1991   # ASEC 1992-2018
PROPTAX_LAST_INCOME_YEAR   = 2017


def cps_tax_shares(income_year, col):
    """Each quintile's share of weighted household tax in one ASEC year.
    col is "statetax" or "proptax".  Returns {q: share}."""
    survey_year = income_year + 1
    people = raw_cps[raw_cps["YEAR"] == survey_year].copy()
    if people.empty:
        sys.exit(f"ERROR: no CPS ASEC data for survey year {survey_year}.")
    people["rank_income"] = ranking_income(people, survey_year)

    # STATETAX can be a joint return's liability.  If both spouses carry the
    # same joint amount, count it once (FILESTAT 1-3 = joint filers).
    # Negative STATETAX (ASEC 2004+) is a refundable state credit larger than
    # the tax owed.  Keep it negative so it nets against the household's
    # state tax.  BEA's state and local transfer lines have no refundable
    # credit line, so this is not counted again in the transfer panel.
    people["statetax"] = people["STATETAX"]
    joint = people["FILESTAT"].isin([1, 2, 3])
    state_tax_hh = pd.concat([
        people[~joint].groupby("SERIAL")["statetax"].sum(),
        people[joint].drop_duplicates(["SERIAL", "statetax"]).groupby("SERIAL")["statetax"].sum(),
    ]).groupby(level=0).sum()

    hh = people.groupby("SERIAL").agg(
        rank_income=("rank_income", "sum"),
        n_people=("YEAR", "size"),
        weight=("ASECWTH", "first"),
        proptax=("PROPTAX", "max"),     # household variable
    )
    hh["statetax"] = state_tax_hh.reindex(hh.index).fillna(0)
    hh = hh[hh["weight"] > 0]
    hh["quintile"] = cbo_style_quintiles(hh["rank_income"], hh["n_people"], hh["weight"])

    totals = [(hh.loc[hh["quintile"] == i, col] * hh.loc[hh["quintile"] == i, "weight"]).sum()
              for i in range(5)]
    grand = sum(totals)
    if grand <= 0:
        sys.exit(f"ERROR: {col.upper()} is zero for every household in ASEC {survey_year}.")
    return {q: totals[i] / grand for i, q in enumerate(quintile_short_keys)}


def build_cps_weights_for_year(income_year):
    """Quintile shares for each S&L tax type in one income year.
    Years without STATETAX/PROPTAX use the nearest year that has them."""
    income_source_year   = max(income_year, STATETAX_FIRST_INCOME_YEAR)
    property_source_year = min(max(income_year, PROPTAX_FIRST_INCOME_YEAR),
                               PROPTAX_LAST_INCOME_YEAR)
    income_shares   = cps_tax_shares(income_source_year, "statetax")
    property_shares = cps_tax_shares(property_source_year, "proptax")
    cex_shares = get_cex_shares_for_year(cex_panel, income_year)
    return {
        q: {"income_share":   income_shares[q],
            "property_share": property_shares[q],
            "sales_share":    cex_shares[q],
            "mv_other_share": cex_shares[q]}
        for q in quintile_short_keys
    }

# ---------------------------------------------------------------------------
# Step 4: Build federal taxes for a single income year
# ---------------------------------------------------------------------------
# CBO Table 07 already gives us per-HH PIT, payroll, and excise by quintile.
# For the items CBO doesn't break out (estate/gift, customs, state UI, railroad,
# other retirement), we use OMB aggregate totals and scale them using CBO
# quintile shares from Table 12.

def build_federal_taxes_for_year(income_year):
    """
    Compute per-household federal tax components for each quintile.

    Returns a dict keyed by quintile short key:
      "pit"       — personal income tax per HH
      "payroll"   — payroll taxes (OASDI + HI + FUTA) per HH
      "excise"    — excise taxes per HH
      "other_fed" — excise + estate/gift + customs + state UI + railroad + other retirement per HH
      "total_fed" — sum of all four
    """
    t07 = slice_cbo_for_year(cbo_table07, income_year)
    t12 = slice_cbo_for_year(cbo_table12, income_year)

    if t07 is None or t12 is None:
        print(f"  WARNING: No CBO T07/T12 data for {income_year}; skipping federal taxes")
        return {q: {"pit": 0, "payroll": 0, "excise": 0, "other_fed": 0, "total_fed": 0}
                for q in quintile_short_keys}

    # OMB fiscal year = income year (Oct of prior year → Sep of income year)
    r21 = get_omb_row(omb21, income_year)
    r24 = get_omb_row(omb24, income_year)
    r25 = get_omb_row(omb25, income_year)

    # Pull the OMB national totals for items CBO doesn't distribute by quintile
    omb_estate_gift  = float(r25["estate_gift"])
    omb_customs      = float(r25["customs_duties"])
    # State UI deposits + railroad UI = OMB UI total minus FUTA (FUTA is in CBO payroll)
    omb_state_ui     = float(r24["unemployment_insurance"]) - futa_millions[income_year]
    omb_railroad     = float(r24["railroad"])
    omb_other_ret    = float(r24["other_retirement"])
    omb_excise_total = float(r21["excise_taxes"])

    # CBO Table 07 "all_quintiles" row gives us the national per-HH average for excise/payroll.
    # We'll use the ratio OMB_item / OMB_excise to scale CBO excise into per-HH amounts
    # for each OMB-only item (treating excise as the bridge between the two sources).
    if "all_quintiles" not in t07.index:
        print(f"  WARNING: 'all_quintiles' not in CBO T07 for {income_year}")
        return {q: {"pit": 0, "payroll": 0, "excise": 0, "other_fed": 0, "total_fed": 0}
                for q in quintile_short_keys}

    all_quintiles_row = t07.loc["all_quintiles"]
    avg_excise_per_hh = float(all_quintiles_row.get("excise_taxes",  0))
    avg_payroll_per_hh = float(all_quintiles_row.get("payroll_taxes", 0))

    def scale_omb_to_per_hh(omb_millions):
        """
        Convert an OMB aggregate ($M) into a per-HH average by leveraging the
        ratio of the OMB excise total to the CBO average excise per HH.
        This effectively uses CBO excise as the scaling bridge.
        """
        if omb_excise_total > 0 and avg_excise_per_hh > 0:
            return avg_excise_per_hh * (omb_millions / omb_excise_total)
        return 0.0

    avg_estate_per_hh   = scale_omb_to_per_hh(omb_estate_gift)
    avg_customs_per_hh  = scale_omb_to_per_hh(omb_customs)
    avg_state_ui_per_hh = scale_omb_to_per_hh(omb_state_ui)
    avg_railroad_per_hh = scale_omb_to_per_hh(omb_railroad)
    avg_other_ret_per_hh = scale_omb_to_per_hh(omb_other_ret)

    # Extract quintile shares from CBO Table 12 (values are percentages → divide by 100)
    excise_shares  = {}
    payroll_shares = {}

    for cbo_key, short_q in zip(cbo_quintile_keys, quintile_short_keys):
        if cbo_key not in t12.index:
            excise_shares[short_q]  = 0.2
            payroll_shares[short_q] = 0.2
            continue
        t12_row = t12.loc[cbo_key]
        excise_shares[short_q]  = float(t12_row.get("excise_taxes",          0)) / 100.0
        payroll_shares[short_q] = float(t12_row.get("payroll_taxes",         0)) / 100.0

    # Estate and gift tax shares: Treasury estimates of who pays (decedents)
    estate_shares = estate_quintile_shares(income_year)

    # Compute a household-fraction factor that reconciles CBO payroll per-HH
    # with the OMB aggregate. This is used to scale OMB-only items per quintile.
    hh_scale_factors = {}
    for cbo_key, short_q in zip(cbo_quintile_keys, quintile_short_keys):
        if cbo_key not in t07.index:
            hh_scale_factors[short_q] = 0.2
            continue
        cbo_payroll_this_q = float(t07.loc[cbo_key].get("payroll_taxes", 0))
        if cbo_payroll_this_q > 0:
            hh_scale_factors[short_q] = payroll_shares[short_q] * avg_payroll_per_hh / cbo_payroll_this_q
        else:
            hh_scale_factors[short_q] = 0.2

    # Now compute per-quintile per-HH amounts for each federal tax component
    federal_taxes_by_quintile = {}
    for cbo_key, short_q in zip(cbo_quintile_keys, quintile_short_keys):
        if cbo_key not in t07.index:
            federal_taxes_by_quintile[short_q] = {
                "pit": 0, "payroll": 0, "excise": 0, "other_fed": 0, "total_fed": 0
            }
            continue

        t07_row   = t07.loc[cbo_key]
        pit       = float(t07_row.get("individual_income_tax", 0))
        payroll   = float(t07_row.get("payroll_taxes",         0))
        excise    = float(t07_row.get("excise_taxes",          0))
        hf        = hh_scale_factors[short_q]

        def distribute_omb_item(avg_per_hh, quintile_share):
            """
            Scale a national average OMB item to a quintile-specific per-HH value,
            using the household fraction factor to correct for size differences.
            """
            return (avg_per_hh * quintile_share / hf) if hf > 0 else 0.0

        estate_per_hh    = distribute_omb_item(avg_estate_per_hh,    estate_shares[short_q])
        customs_per_hh   = distribute_omb_item(avg_customs_per_hh,   excise_shares[short_q])
        state_ui_per_hh  = distribute_omb_item(avg_state_ui_per_hh,  payroll_shares[short_q])
        railroad_per_hh  = distribute_omb_item(avg_railroad_per_hh,  payroll_shares[short_q])
        other_ret_per_hh = distribute_omb_item(avg_other_ret_per_hh, payroll_shares[short_q])

        other_fed = excise + estate_per_hh + customs_per_hh + state_ui_per_hh + railroad_per_hh + other_ret_per_hh
        total_fed = pit + payroll + other_fed

        federal_taxes_by_quintile[short_q] = {
            "pit":       round(pit),
            "payroll":   round(payroll),
            "excise":    round(excise),
            "other_fed": round(other_fed),
            "estate":    round(estate_per_hh),
            "total_fed": round(total_fed),
        }

    return federal_taxes_by_quintile

# ---------------------------------------------------------------------------
# Step 5: Build State & Local taxes for a single income year
# ---------------------------------------------------------------------------

def get_households_by_quintile(income_year):
    """Households in each CBO quintile (CBO Table 01, millions → count).
    CBO quintiles hold equal numbers of people, so household counts differ."""
    t01 = slice_cbo_for_year(cbo_table01, income_year)
    if t01 is None:
        sys.exit(f"ERROR: no CBO Table 01 household counts for {income_year}.")
    return {q: float(t01.loc[k, "num_households"]) * 1e6
            for k, q in zip(cbo_quintile_keys, quintile_short_keys)}


def build_sl_taxes_for_year(income_year, quintile_weights):
    """
    Compute per-household State & Local tax components for each quintile.

    Parameters
    ----------
    income_year      : int
    quintile_weights : dict from build_cps_weights_for_year() —
                       contains property, income, sales, and MV/other shares

    Returns a dict keyed by quintile short key:
      "sl_sales"           — general + selective sales taxes per HH
      "sl_income"          — state individual income taxes per HH
      "sl_property"        — property taxes per HH
      "sl_mv_other"        — motor vehicle + other taxes per HH
      "sl_property_other"  — property + MV/other combined (for display)
      "sl_total"           — all S&L taxes per HH
    """
    try:
        sl_totals = load_tpc_sl_finance(
            income_year,
            filepath=(find_file("results.csv")
                      or os.path.join(DATA_ROOT, "results.csv")),
        )
    except Exception as exc:
        print(f"  WARNING: TPC S&L data unavailable for {income_year}: {exc}")
        return {q: {"sl_sales": 0, "sl_income": 0, "sl_property": 0,
                    "sl_mv_other": 0, "sl_property_other": 0, "sl_total": 0}
                for q in quintile_short_keys}

    def get_dollars(key):
        """Retrieve a TPC S&L total in dollars (source is in $thousands → multiply by 1000)."""
        val = sl_totals.get(key, np.nan)
        return 0.0 if (val is None or np.isnan(val)) else float(val) * 1000.0

    # National S&L tax totals (in dollars) by category
    sales_dollars    = get_dollars("general_sales") + get_dollars("selective_sales")
    # Household property tax only: BEA taxes on owner-occupied housing ($B).
    # Business property tax is left out, like the corporate income tax.
    if income_year not in owner_property_tax_billions:
        sys.exit(f"ERROR: no BEA owner-occupied property tax for {income_year}.")
    property_dollars = owner_property_tax_billions[income_year] * 1e9
    mv_other_dollars = get_dollars("other_taxes")
    income_dollars   = get_dollars("individual_income")

    hh_by_quintile = get_households_by_quintile(income_year)

    sl_taxes_by_quintile = {}
    for q in quintile_short_keys:
        weights = quintile_weights[q]
        n_hh    = hh_by_quintile[q]

        # Distribute each S&L category using its appropriate quintile share
        sl_sales    = (sales_dollars    * weights["sales_share"])    / n_hh if n_hh > 0 else 0
        sl_income   = (income_dollars   * weights["income_share"])   / n_hh if n_hh > 0 else 0
        sl_property = (property_dollars * weights["property_share"]) / n_hh if n_hh > 0 else 0
        sl_mv_other = (mv_other_dollars * weights["mv_other_share"]) / n_hh if n_hh > 0 else 0

        sl_taxes_by_quintile[q] = {
            "sl_sales":          round(sl_sales),
            "sl_income":         round(sl_income),
            "sl_property":       round(sl_property),
            "sl_mv_other":       round(sl_mv_other),
            "sl_property_other": round(sl_property + sl_mv_other),
            "sl_total":          round(sl_sales + sl_income + sl_property + sl_mv_other),
        }

    return sl_taxes_by_quintile

# ---------------------------------------------------------------------------
# Step 6: Pre-compute CPS weights for all years (cache to avoid re-running)
# ---------------------------------------------------------------------------

print("\nSTEP 3: Building CPS weights cache (all years)...")
cps_weights_cache = {}

for yr in income_years_to_run:
    cps_weights_cache[yr] = build_cps_weights_for_year(yr)

print(f"  Cached CPS weights for {len(cps_weights_cache)} years.")

# ---------------------------------------------------------------------------
# Step 7: Main loop — process all income years
# ---------------------------------------------------------------------------

print("\nSTEP 4: Building tax distribution panel for 1979–2022...")
print("=" * 70)

all_panel_rows = []

for income_year in income_years_to_run:
    print(f"  Processing {income_year}...", end=" ", flush=True)

    federal_taxes = build_federal_taxes_for_year(income_year)
    sl_taxes      = build_sl_taxes_for_year(income_year, cps_weights_cache[income_year])

    for display_label, short_q in zip(quintile_display_labels, quintile_short_keys):
        fed = federal_taxes[short_q]
        sl  = sl_taxes[short_q]

        all_panel_rows.append({
            "income_year":        income_year,
            "quintile":           display_label,
            "fed_total":          fed["total_fed"],
            "fed_pit":            fed["pit"],
            "fed_payroll":        fed["payroll"],
            "fed_other":          fed["other_fed"],
            "fed_estate":         fed.get("estate", 0),
            "sl_total":           sl["sl_total"],
            "sl_sales":           sl["sl_sales"],
            "sl_income":          sl["sl_income"],
            "sl_property_other":  sl["sl_property_other"],
            "total_taxes":        fed["total_fed"] + sl["sl_total"],
        })

    print("done")

results_panel = pd.DataFrame(all_panel_rows)

# ---------------------------------------------------------------------------
# Step 8: Save the panel CSV
# ---------------------------------------------------------------------------

output_csv_path = os.path.join(OUTPUT_DIR, "tax_distribution_panel.csv")
results_panel.to_csv(output_csv_path, index=False)
print(f"\nPanel saved: {output_csv_path}")
print(f"  Rows: {len(results_panel)} ({len(list(income_years_to_run))} years × 5 quintiles)")


print("Script complete.")
print(f"Output: {output_csv_path}")
