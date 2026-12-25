"""
income_after_taxes_transfers_panel_v4.py
========================================

Builds a long-format panel of household income before and after taxes &
transfers, by quintile, 1979-2022.  This is the assembly stage of the
pipeline — it stitches together three upstream panels and adds a fourth
component (private transfers) estimated here.

Inputs read from output/:
    earned_income_panel.csv             column: total
    transfer_distribution_panel.csv     column: total_govt
    tax_distribution_panel.csv          column: total_taxes

Derived columns:
    Income Before Taxes (IBT) = earned + govt transfers + private transfers
    Income After Taxes  (IAT) = IBT − taxes
    tax_pct_ibt               = taxes / IBT × 100

Private transfer methodology
-----------------------------
Private transfers have two parts.

    CPS-reported transfers — child support (INCCHILD), alimony (INCALIM),
        financial assistance from outside the household (INCASIST), and
        other income (INCOTHER); before 1988 the combined variable INCALOTH.
        Person amounts are summed to the household (YEAR + SERIAL).
        Households are ranked by household market income (wages, business,
        farm, dividends, interest, rent, retirement) into five quintiles with
        20% of ASEC-weighted households each, and the per-household value
        for a quintile is the ASECWTH-weighted mean within that quintile.
        Amounts are used as reported (no adjustment for underreporting).

    Giving USA charitable giving that reaches the poor.
        Source: Giving USA 2014 Data Tables (1979-2013) and annual report
        highlights (2014-2022).  Each year:
            poor-focused giving = 30.6% x (total giving - gifts to foundations)
        30.6% is the share of all 2005 giving "focused on the needs of the
        poor" from Center on Philanthropy at Indiana University (2007),
        Table 26, p. 31.  Gifts to foundations are excluded because that
        money is counted again when foundations make grants, and IU's
        estimate excludes it (p. 14).
        The resulting total is split across quintiles in proportion to each
        quintile's ASECWTH-weighted share of poor households (householder's
        OFFPOV == 1), computed from the CPS every year.

v4 changes (vs v3)
------------------
1. CPS households are ranked the CBO way, the same as the earned-income and
   tax scripts: labor + capital + retirement income + an employer-benefit
   proxy, divided by the square root of household size, with each quintile
   holding 20% of people.
2. Giving USA dollars per household divide by the households in each
   quintile (hh_per_quintile from transfer_distribution_panel.csv, the
   Census total split by CBO Table 01), not total households / 5.
3. The "Average" row is weighted by households in each quintile
   (hh_per_quintile from transfer_distribution_panel.csv), not a simple
   mean of five quintiles.

v3 changes (vs v2)
------------------
The category-by-category IU shares are replaced by IU's single 30.6%
figure.  IU's categories do not line up with Giving USA's Human Services
and Public-Society Benefit categories, so the single figure is easier to
defend.  It is held at its 2005 value for all years.

v2 changes (vs v1)
------------------
The fixed quintile weights for child support (15/35/28/14/8) and the
normalized Karen (2023) odds ratios for informal assistance were not
calculated from data.  They are replaced by direct ASEC-weighted sums of
what CPS households in each quintile report.  The Giving USA category
fractions now come from Indiana University (2007), and the assumed
45/30/15/6/4 quintile split is replaced by each quintile's CPS share of
poor households.  The CPS extract must include RELATE and OFFPOV.

CPS column availability by era:
    Pre-1988:  Only INCALOTH (combined alimony + assistance proxy)
    1988-2018: INCCHILD, INCASIST, INCOTHER, INCALIM all present
    (by survey year) 1988-2014: INCALIM separate; 2015+: alimony is
    inside INCOTHER

Output: output/income_after_taxes_transfers_panel.csv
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
# input files.  Upstream panel CSVs are read from <repo>/output/ and the
# final panel is written there too.
#
# Override either folder by setting the DATA_ROOT or OUTPUT_DIR env vars.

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


def find_file(pattern):
    """Recursively search DATA_ROOT for a file matching `pattern`.
    Returns the latest match (alphabetical sort) or None."""
    matches = sorted(glob.glob(os.path.join(DATA_ROOT, "**", pattern),
                               recursive=True))
    return matches[-1] if matches else None


def build_path(filename):
    """Resolve a raw input file by recursive search under DATA_ROOT.
    Falls back to DATA_ROOT/<filename> if no match — the caller can decide
    whether the missing file is fatal."""
    found = find_file(filename)
    return found if found else os.path.join(DATA_ROOT, filename)


def upstream_path(filename):
    """Return the full path to an upstream panel CSV in OUTPUT_DIR."""
    return os.path.join(OUTPUT_DIR, filename)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

income_years_to_run = range(1979, 2023)
quintile_labels = ["Bottom", "Second", "Middle", "Fourth", "Top"]

# ---------------------------------------------------------------------------
# Share of charitable giving that reaches the poor
# ---------------------------------------------------------------------------
# Source: Center on Philanthropy at Indiana University (2007), "Giving
# focused on meeting needs of the poor, by income group, 2005," Table 26,
# p. 31: 30.6% of all giving went to activities focused on the needs of the
# poor.  Applied to Giving USA total giving minus gifts to foundations.
# https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content
GIVING_SHARE_TO_POOR = 0.306

# ---------------------------------------------------------------------------
# Giving USA annual totals by recipient category (in $billions)
# ---------------------------------------------------------------------------
# Loaded from data/raw/giving_USA/giving_usa_recipients_*.csv.
#
# Source provenance (CSV column source_ref):
#   1979-2013 (A): Giving USA 2014 Data Tables PDF, page 4-5
#                  ("Contributions by type of recipient organization,
#                  1973-2013, in billions of current dollars")
#   2014-2022 (B-J): Giving USA 2015-2023 annual report releases, one per
#                    publication year. The 2023 report covers data year 2022
#                    and confirms the most recent row.
#
# Coverage caveats inherited from the source data:
#   * "International Affairs" and "Environment/Animals" not tracked before
#     1987; CSV records NaN, which is treated as $0 by the helper below.
#   * "Individuals" (direct gifts) only broken out from 2004 forward; same.
#   * 2017 "Individuals" is NaN in the CSV because the 2018 release did not
#     publish it as a separate line item; treated as $0 here.
#   * "unallocated_B" is NOT mapped to any recipient category. It represents
#     reporting residuals (early years had positive values; from ~1995 the
#     residual flips negative as Giving USA refines methodology). Treating it
#     as a recipient would double-count.

def _load_giving_usa_csv():
    """Locate the Giving USA CSV under DATA_ROOT.
    Returns ({year: (total_giving_B, gifts_to_foundations_B)}, csv_path)."""
    matches = sorted(glob.glob(
        os.path.join(DATA_ROOT, "**", "giving_usa_recipients_*.csv"),
        recursive=True))
    if not matches:
        raise FileNotFoundError(
            "No giving_usa_recipients_*.csv found under DATA_ROOT.\n"
            f"Expected location: {DATA_ROOT}/giving_USA/"
            "giving_usa_recipients_1979_2022.csv"
        )
    csv_path = matches[-1]
    df = pd.read_csv(csv_path)
    out = {}
    for _, row in df.iterrows():
        foundations = row["gifts_to_foundations_B"]
        out[int(row["year"])] = (float(row["total_giving_B"]),
                                 0.0 if pd.isna(foundations) else float(foundations))
    return out, csv_path


giving_usa_by_year, _giving_usa_csv_path = _load_giving_usa_csv()
print(f"  Loaded Giving USA totals from "
      f"{os.path.relpath(_giving_usa_csv_path, DATA_ROOT)} "
      f"({len(giving_usa_by_year)} years: "
      f"{min(giving_usa_by_year)}-{max(giving_usa_by_year)})")


def giving_to_poor_billions(income_year):
    """30.6% x (total giving - gifts to foundations), in $B.  None if no data."""
    if income_year not in giving_usa_by_year:
        return None
    total, foundations = giving_usa_by_year[income_year]
    return GIVING_SHARE_TO_POOR * (total - foundations)


# ---------------------------------------------------------------------------
# CPS "not in universe" sentinel values (from IPUMS CPS codebook)
# ---------------------------------------------------------------------------
# Any CPS value at or above these thresholds is a placeholder code, not real
# income data. We zero these out before any calculations.
private_transfer_niu_sentinels = {
    "INCCHILD": 999999,
    "INCASIST": 9999999,
    "INCOTHER": 9999999,
    "INCALIM":  999999,
    "INCALOTH": 99999,
}

# ===========================================================================
# STEP 0: Verify that all upstream panel CSVs exist before we begin
# ===========================================================================
# This script depends on outputs from the three prior scripts. If any are
# missing, we print a clear error message and exit rather than producing
# garbage results with silent zeros.

print("=" * 72)
print("income_after_taxes_panel.py — Income After Transfers and Taxes")
print("All income years 1979–2022")
print("=" * 72)

required_upstream_files = {
    "earned_income_panel.csv": "Earned Income panel",
    "transfer_distribution_panel.csv": "Government Transfer panel",
    "tax_distribution_panel.csv": "Tax Distribution panel",
}

missing_files = []
for fname, label in required_upstream_files.items():
    if not os.path.exists(upstream_path(fname)):
        missing_files.append(f"  ✗ {fname}  [{label}]")

if missing_files:
    print()
    print("ERROR: Required upstream panel CSVs not found.")
    print("Run the following scripts first:")
    for msg in missing_files:
        print(msg)
    print()
    print("  python build_earned_income_panel.py")
    print("  python transfer_distribution_panel.py")
    print("  python tax_distribution_panel.py")
    sys.exit(1)

print()
for fname, label in required_upstream_files.items():
    print(f"  ✓ {fname}  [{label}]")

# ===========================================================================
# STEP 1: Load the three upstream panel CSVs into lookup dicts
# ===========================================================================
# We index each panel by (income_year, quintile) so per-year lookups are O(1).

print()
print("=" * 72)
print("STEP 1  Loading upstream table panels")
print("=" * 72)

# ── Table 2.1: Earned Income ─────────────────────────────────────────────
t21_raw = pd.read_csv(upstream_path("earned_income_panel.csv"))
earned_lookup = {}
for _, row in t21_raw.iterrows():
    yr    = int(row["income_year"])
    qname = str(row["quintile_name"]).strip().capitalize()
    val   = float(row["total"])
    if yr not in earned_lookup:
        earned_lookup[yr] = {}
    earned_lookup[yr][qname] = val
print(f"  Table 2.1: {len(earned_lookup)} income years, "
      f"{min(earned_lookup)}–{max(earned_lookup)}")

# ── Table 2.2: Government Transfers ──────────────────────────────────────
t22_raw = pd.read_csv(upstream_path("transfer_distribution_panel.csv"))
govt_transfer_lookup = {}
households_lookup = {}     # households in each CBO quintile (Giving USA divisor, Average row)
for _, row in t22_raw.iterrows():
    yr    = int(row["income_year"])
    qname = str(row["quintile"]).strip().capitalize()
    if qname == "Average":
        continue
    val = float(row["total_govt"])
    if yr not in govt_transfer_lookup:
        govt_transfer_lookup[yr] = {}
        households_lookup[yr] = {}
    govt_transfer_lookup[yr][qname] = val
    households_lookup[yr][qname] = float(row["hh_per_quintile"])


print(f"  Table 2.2: {len(govt_transfer_lookup)} income years, "
      f"{min(govt_transfer_lookup)}–{max(govt_transfer_lookup)}")

# ── Table 2.3: Taxes ──────────────────────────────────────────────────────
t23_raw = pd.read_csv(upstream_path("tax_distribution_panel.csv"))
taxes_lookup = {}
for _, row in t23_raw.iterrows():
    yr    = int(row["income_year"])
    qname = str(row["quintile"]).strip().capitalize()
    val   = float(row["total_taxes"])
    if yr not in taxes_lookup:
        taxes_lookup[yr] = {}
    taxes_lookup[yr][qname] = val
print(f"  Table 2.3: {len(taxes_lookup)} income years, "
      f"{min(taxes_lookup)}–{max(taxes_lookup)}")

# Identify years present in all three panels — these are the years we can assemble
years_with_all_data = sorted(set(earned_lookup) & set(govt_transfer_lookup) & set(taxes_lookup))
print(f"\n  Years with complete data across all three panels: {len(years_with_all_data)} "
      f"({years_with_all_data[0]}–{years_with_all_data[-1]})")

missing_from_run = [y for y in income_years_to_run if y not in years_with_all_data]
if missing_from_run:
    print(f"  Skipping years not in all three panels: {missing_from_run}")

# ===========================================================================
# STEP 2: Load the CPS ASEC panel (once, all years)
# ===========================================================================
# The CPS provides private transfer income at the household level. We load
# the full multi-year file once rather than re-reading it inside the year loop.

print()
print("=" * 72)
print("STEP 2  Loading CPS ASEC panel (all survey years)")
print("=" * 72)

cps_candidate_files = ["cps_00015.csv", "cps_00010.csv"]

def find_cps_file():
    """Search for the CPS ASEC extract in the script directory."""
    for filename in cps_candidate_files:
        full_path = build_path(filename)
        if os.path.exists(full_path):
            return full_path
    return None

cps_filepath = find_cps_file()
if cps_filepath is None:
    print("ERROR: No CPS ASEC file found. Tried:")
    for c in cps_candidate_files:
        print(f"  {build_path(c)}")
    sys.exit(1)

print(f"  File: {cps_filepath}")
raw_cps = pd.read_csv(cps_filepath, low_memory=False)
print(f"  Loaded {len(raw_cps):,} person records")

# ASECFLAG==1 filters to March supplement records only (excludes basic monthly CPS)
if "ASECFLAG" in raw_cps.columns:
    raw_cps = raw_cps[raw_cps["ASECFLAG"] == 1].copy()
    print(f"  After ASECFLAG==1 filter: {len(raw_cps):,} records")

if "YEAR" not in raw_cps.columns:
    print("ERROR: CPS file has no YEAR column.")
    sys.exit(1)

survey_years_available = sorted(raw_cps["YEAR"].unique())
print(f"  Survey years present: {survey_years_available[0]}–{survey_years_available[-1]}")
income_years_in_cps = set(int(y) - 1 for y in survey_years_available)
print(f"  Income years covered: {min(income_years_in_cps)}–{max(income_years_in_cps)}")

# Zero out NIU sentinel values so they don't inflate private transfer totals
print("  Zeroing NIU sentinel values...")
for col_name, threshold in private_transfer_niu_sentinels.items():
    if col_name in raw_cps.columns:
        raw_cps[col_name] = pd.to_numeric(raw_cps[col_name], errors="coerce").fillna(0)
        niu_count = (raw_cps[col_name] >= threshold).sum()
        if niu_count > 0:
            raw_cps.loc[raw_cps[col_name] >= threshold, col_name] = 0
            print(f"    {col_name}: zeroed {niu_count:,} NIU rows (threshold ≥ {threshold:,})")
    else:
        raw_cps[col_name] = 0.0

# Similarly zero NIU values for market income columns used to rank households
for required_col in ["SERIAL", "RELATE", "ASECWTH", "OFFPOV"]:
    if required_col not in raw_cps.columns:
        sys.exit(f"ERROR: CPS extract is missing {required_col}. Add it to the IPUMS extract and re-download.")

market_income_niu_sentinels = {
    "INCWAGE":  99999999, "INCBUS":  99999999, "INCFARM":  99999999,
    "INCDIVID":  9999999, "INCINT":   9999999, "INCRENT":   9999999,
    "INCRETIR": 99999999, "INCDRT":  99999999,
}
for col_name, threshold in market_income_niu_sentinels.items():
    if col_name in raw_cps.columns:
        raw_cps[col_name] = pd.to_numeric(raw_cps[col_name], errors="coerce").fillna(0)
        raw_cps.loc[raw_cps[col_name] >= threshold, col_name] = 0
    else:
        raw_cps[col_name] = 0.0

raw_cps["ASECWTH"] = pd.to_numeric(raw_cps["ASECWTH"], errors="coerce").fillna(0)
raw_cps["YEAR"]    = pd.to_numeric(raw_cps["YEAR"], errors="coerce").fillna(0).astype(int)

# ===========================================================================
# STEP 3: Define private transfer computation function
# ===========================================================================

print()
print("=" * 72)
print("STEP 3  Private Transfers (CPS-reported + Giving USA)")
print("=" * 72)
print("""
CPS-reported transfers (child support, alimony, outside assistance, other):
  ASEC-weighted mean per household within each market-income quintile.

Giving USA amount reaching poor households = Σ(category_$B × fraction)
  Religion 20.1%, Education 15.7%, Human Services 100%, Health 9.9%,
  Public-Society 77%, Individuals 100%, Arts/Env/Intl/Foundations 0%
  (Center on Philanthropy at Indiana University, 2007)

Split across quintiles by each quintile's CPS share of poor households
(householder OFFPOV == 1, weighted by ASECWTH), recomputed every year.
""")


def compute_private_transfers(income_year, all_years_cps):
    """
    Compute per-household private transfer amounts for each quintile.

    CPS-reported transfers are the ASEC-weighted mean per household within
    each market-income quintile.  The Giving USA amount reaching the poor is
    split by each quintile's ASEC-weighted share of poor households and
    divided by the households in that quintile.

    Parameters
    ----------
    income_year             : int
    all_years_cps           : pd.DataFrame — full multi-year CPS ASEC extract

    Returns
    -------
    (priv_per_hh, debug_info)  — or None if no CPS data for this year
    """
    survey_year = income_year + 1
    year_cps    = all_years_cps[all_years_cps["YEAR"] == survey_year].copy()

    if year_cps.empty:
        return None
    if "SERIAL" not in year_cps.columns:
        sys.exit("ERROR: CPS extract needs SERIAL to group people into households.")

    # ── Which CPS variables count as private transfers in this year ──────
    # Cutoffs are by ASEC survey year (income year + 1), per IPUMS:
    #   INCCHILD, INCASIST, INCOTHER: ASEC 1988+
    #   INCALIM: ASEC 1988-2014 only
    #   INCALOTH (combined residual): ASEC 1968-1987
    if survey_year >= 1988:
        transfer_cols = ["INCCHILD", "INCASIST", "INCOTHER"]
        if survey_year <= 2014:
            transfer_cols.append("INCALIM")
    else:
        transfer_cols = ["INCALOTH"]

    # Ranking income, same as build_earned_income_panel_v2.py and tax v4:
    # labor + capital + retirement + employer-benefit proxy (21.6% of comp).
    if survey_year < 1988:
        capital = year_cps["INCDRT"] + year_cps["INCINT"]
    else:
        capital = year_cps["INCDIVID"] + year_cps["INCINT"] + year_cps["INCRENT"]
    benefit_proxy = year_cps["INCWAGE"].clip(lower=0) * 0.216 / (1 - 0.216)
    year_cps["market_income"] = (year_cps["INCWAGE"] + year_cps["INCBUS"] + year_cps["INCFARM"]
                                 + capital + year_cps["INCRETIR"] + benefit_proxy)
    year_cps["priv_reported"]  = year_cps[transfer_cols].clip(lower=0).sum(axis=1)
    # Household is poor if the householder is below the official poverty line
    # (IPUMS OFFPOV: 1 = below poverty, 2 = above, 99 = NIU).
    year_cps["householder_poor"] = ((year_cps["RELATE"] == 101) & (year_cps["OFFPOV"] == 1)).astype(int)

    # ── Sum person records to the household ──────────────────────────────
    household_df = year_cps.groupby("SERIAL").agg(
        hh_weight        = ("ASECWTH",       "first"),  # same for all members
        hh_market_income = ("market_income", "sum"),
        hh_priv          = ("priv_reported", "sum"),
        hh_poor          = ("householder_poor", "max"),
        hh_size          = ("YEAR",          "size"),
    ).reset_index()
    household_df = household_df[household_df["hh_weight"] > 0]

    # ── Rank households CBO style ───────────────────────────────────────
    # Income divided by sqrt(household size); each quintile holds 20% of
    # people.  Position in the ranking (midpoint rule), so ties at zero
    # income don't all land in the bottom quintile.
    household_df["size_adjusted"] = household_df["hh_market_income"] / np.sqrt(household_df["hh_size"])
    household_df = household_df.sort_values("size_adjusted", kind="mergesort").reset_index(drop=True)
    total_cps_weight = household_df["hh_weight"].sum()
    people = household_df["hh_weight"] * household_df["hh_size"]
    midpoint_pct = (people.cumsum() - people / 2) / people.sum()
    quintile_index = np.minimum((midpoint_pct * 5).astype(int), 4)
    household_df["quintile"] = [quintile_labels[k] for k in quintile_index]

    # ── CPS-reported transfers: weighted mean per household in each quintile
    cps_priv_per_hh = {}
    for q in quintile_labels:
        in_q = household_df[household_df["quintile"] == q]
        cps_priv_per_hh[q] = (in_q["hh_priv"] * in_q["hh_weight"]).sum() / in_q["hh_weight"].sum()

    # ── Each quintile's share of poor households (weights for Giving USA) ─
    poor_hh = household_df[household_df["hh_poor"] == 1]
    poor_weight_total = poor_hh["hh_weight"].sum()
    if poor_weight_total <= 0:
        sys.exit(f"ERROR: no poor households found in ASEC {survey_year} — check OFFPOV.")
    poor_share = {q: poor_hh.loc[poor_hh["quintile"] == q, "hh_weight"].sum() / poor_weight_total
                  for q in quintile_labels}

    # ── Giving USA amount reaching poor households ───────────────────────
    giving_hh_billions = giving_to_poor_billions(income_year)
    if giving_hh_billions is None:
        print(f"  WARNING: No Giving USA data for {income_year} — component set to $0")
        giving_hh_billions = 0.0
    giving_national_dollars = giving_hh_billions * 1e9

    # Households in each quintile: same counts as the government transfer
    # panel (Census HH-1 total x CBO Table 01 household shares).
    households_per_q = households_lookup[income_year]

    priv_per_hh = {}
    for q in quintile_labels:
        giving_per_hh = giving_national_dollars * poor_share[q] / households_per_q[q]
        priv_per_hh[q] = round(cps_priv_per_hh[q] + giving_per_hh)

    return priv_per_hh, {
        "total_cps_hh_weight":     total_cps_weight,
        "hh_per_quintile_ref":     households_per_q,
        "cps_priv_per_hh":         cps_priv_per_hh,
        "cps_transfer_cols":       transfer_cols,
        "poor_share":              poor_share,
        "giving_hh_billions":      giving_hh_billions,
        "giving_national_dollars": giving_national_dollars,
    }

# ===========================================================================
# STEP 4: Main loop — assemble Table 2.4 for all years
# ===========================================================================

print()
print("=" * 72)
print("STEP 4  Assembling Table 2.4 for all years")
print("=" * 72)

all_panel_rows = []
skipped_years  = []
cps_missing_years = []

for income_year in years_with_all_data:

    # Check that all five quintiles are present in each upstream table
    earned_yr = earned_lookup.get(income_year, {})
    if len([q for q in quintile_labels if q in earned_yr]) < 5:
        skipped_years.append(income_year)
        print(f"  SKIP {income_year}: incomplete Table 2.1 data")
        continue

    govt_yr = govt_transfer_lookup.get(income_year, {})
    if len([q for q in quintile_labels if q in govt_yr]) < 5:
        skipped_years.append(income_year)
        print(f"  SKIP {income_year}: incomplete Table 2.2 data")
        continue

    taxes_yr = taxes_lookup.get(income_year, {})
    if len([q for q in quintile_labels if q in taxes_yr]) < 5:
        skipped_years.append(income_year)
        print(f"  SKIP {income_year}: incomplete Table 2.3 data")
        continue

    # Compute private transfers for this year
    result = compute_private_transfers(income_year, raw_cps)

    if result is None:
        sys.exit(f"ERROR: no CPS ASEC data for income year {income_year} "
                 f"(survey year {income_year + 1}). Add that year to the IPUMS extract.")
    priv_per_hh, debug_info = result

    # ── Household-weighted averages (used for the "Average" row) ─────────
    # CBO quintiles hold equal people, not equal households, so weight each
    # quintile by its household count.
    hh_yr = households_lookup[income_year]
    def hh_average(values):
        return round(sum(values[q] * hh_yr[q] for q in quintile_labels)
                     / sum(hh_yr[q] for q in quintile_labels))
    earned_avg = hh_average(earned_yr)
    govt_avg   = hh_average(govt_yr)
    priv_avg   = hh_average(priv_per_hh)
    taxes_avg  = hh_average(taxes_yr)

    # ── Assemble per-quintile rows ───────────────────────────────────────
    for q in quintile_labels:
        earned = earned_yr[q]
        govt   = govt_yr[q]
        priv   = priv_per_hh[q]
        taxes  = taxes_yr[q]

        income_before_taxes = earned + govt + priv
        income_after_taxes  = income_before_taxes - taxes
        # Signed net effective tax rate: (taxes − transfers) / earned × 100.
        # Negative for net recipients (bottom quintiles — households whose IAT
        # exceeds their earned income because received transfers exceed paid
        # taxes); positive for net payers (upper quintiles).  Matches the
        # formula used in Chart 3 of income_visualizations.py.
        tax_share_of_ibt = (round((taxes - govt - priv) / earned * 100, 2)
                            if earned > 0 else 0.0)
        # Income after taxes & transfers expressed as a percentage of earned
        # income. A value above 100 means net transfers received exceed taxes
        # paid (typical for the bottom of the distribution); a value below 100
        # means the household keeps less than it earned after the fiscal system.
        iat_pct_earned   = (round(income_after_taxes / earned * 100, 1)
                            if earned > 0 else 0.0)

        all_panel_rows.append({
            "income_year":    income_year,
            "quintile":       q,
            "earned":         round(earned),
            "govt_transfers": round(govt),
            "priv_transfers": round(priv),
            "ibt":            round(income_before_taxes),
            "taxes":          round(taxes),
            "iat":            round(income_after_taxes),
            "iat_pct_earned": iat_pct_earned,
            "tax_pct_ibt":    tax_share_of_ibt,
        })

    # ── Average row ──────────────────────────────────────────────────────
    ibt_avg = earned_avg + govt_avg + priv_avg
    iat_avg = ibt_avg - taxes_avg
    # Signed net rate uses earned in the denominator (same as quintile rows)
    tax_pct_avg = (round((taxes_avg - govt_avg - priv_avg) / earned_avg * 100, 2)
                   if earned_avg > 0 else 0.0)
    iat_pct_avg = (round(iat_avg / earned_avg * 100, 1)
                   if earned_avg > 0 else 0.0)

    all_panel_rows.append({
        "income_year":    income_year,
        "quintile":       "Average",
        "earned":         round(earned_avg),
        "govt_transfers": round(govt_avg),
        "priv_transfers": round(priv_avg),
        "ibt":            round(ibt_avg),
        "taxes":          round(taxes_avg),
        "iat":            round(iat_avg),
        "iat_pct_earned": iat_pct_avg,
        "tax_pct_ibt":    tax_pct_avg,
    })

    print(f"  {income_year}: earned={earned_avg:>8,}  govt={govt_avg:>8,}  "
          f"priv={priv_avg:>6,}  taxes={taxes_avg:>8,}  "
          f"IAT={iat_avg:>8,}  "
          f"GivingUSA_poor=${debug_info['giving_hh_billions']:.2f}B  "
          f"poor_share=" + "/".join(f"{debug_info['poor_share'][q]*100:.0f}" for q in quintile_labels))

if skipped_years:
    print(f"\n  Skipped (incomplete upstream data): {skipped_years}")


# ===========================================================================
# STEP 5: Build the panel DataFrame and save to CSV
# ===========================================================================

print()
print("=" * 72)
print("STEP 5  Building panel CSV")
print("=" * 72)

results_panel = pd.DataFrame(all_panel_rows)
print(f"  Panel shape: {results_panel.shape}")

output_csv_path = os.path.join(OUTPUT_DIR, "income_after_taxes_transfers_panel.csv")
results_panel.to_csv(output_csv_path, index=False)
print(f"  Saved → {output_csv_path}")

# ===========================================================================
# STEP 7: Giving USA amount reaching the poor — select years
# ===========================================================================

print()
print("=" * 72)
print("STEP 7  Giving USA giving to the poor (30.6% of total minus foundations)")
print("=" * 72)
print()
for year in sorted(giving_usa_by_year):
    if year not in {1979, 1990, 2000, 2005, 2010, 2017, 2020, 2022}:
        continue
    total, foundations = giving_usa_by_year[year]
    print(f"  {year}  Total ${total:7.2f}B - foundations ${foundations:6.2f}B "
          f"-> to poor ${giving_to_poor_billions(year):6.2f}B")
print()

# ===========================================================================
# STEP 8: Print panel summary — "Average" row for selected benchmark years
# ===========================================================================

print()
print("=" * 72)
print("STEP 8  Panel Summary — Average row, selected years")
print("=" * 72)

avg_panel = results_panel[results_panel["quintile"] == "Average"].sort_values("income_year")
print()
print(f"  {'Year':>6} {'Earned':>10} {'Govt':>10} {'Priv':>8} {'IBT':>10} "
      f"{'Taxes':>10} {'IAT':>10} {'Tax%':>7}")
print("  " + "─" * 76)

benchmark_years_to_show = {1979, 1985, 1990, 1995, 2000, 2005, 2010, 2015, 2017, 2020, 2022}
for _, row in avg_panel.iterrows():
    yr = int(row["income_year"])
    if yr in benchmark_years_to_show:
        print(f"  {yr:>6} {int(row['earned']):>10,} "
              f"{int(row['govt_transfers']):>10,} "
              f"{int(row['priv_transfers']):>8,} {int(row['ibt']):>10,} "
              f"{int(row['taxes']):>10,} {int(row['iat']):>10,} "
              f"{row['tax_pct_ibt']:>7.1f}")

print("  " + "─" * 76)
print()
print("=" * 72)
print(f"COMPLETE — income_after_taxes_transfers_panel.csv "
      f"({len(results_panel)} rows, "
      f"{results_panel['income_year'].nunique()} income years × "
      f"{results_panel['quintile'].nunique()} quintile rows)")
print("=" * 72)
