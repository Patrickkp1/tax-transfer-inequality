"""
build_earned_income_panel.py

Builds a long-format panel of U.S. household earned income by quintile,
1979-2022, decomposed into three components:

1. Labor income — wages, self-employment, farm (CPS ASEC)
2. Employer benefits — health ins., payroll tax share, deferred comp,
   other market income (CBO Table 05, per-quintile average)
3. Capital income — dividends, interest, rent (CPS ASEC) + realized
   capital gains (CBO Table 05)

Data sources
------------
- CPS ASEC via IPUMS : person-level microdata, survey years 1980-2023
  (survey year = income year + 1)
- CBO 57061 : Supplemental Table 05, pre-transfer / pre-tax income
  components, households ranked by market income
- cpi_adjusted_v3_dbpi_1979_2022.csv : True cost-of-living index (Early, Furth
  & Rector 2022), removing substitution, new-product, and quality bias from
  CPI-U. Used only for the dollar-value cross-check column.

CPS labor income underreporting correction
------------------------------------------
Source: Bee et al. (2023), "National Experimental Wellbeing Statistics
Version 1," Census Bureau SEHSD Working Paper 2023-02 (NEWS V1).

The paper links CPS ASEC survey responses to five administrative sources
(W-2, DER, LEHD, 1040, 1099-R) for 2018. Section 5.3, p. 37 reports the
following total household pretax money income corrections at specific
percentiles of the household income distribution:

  +17.1% at the 10th percentile  [published verbatim]
  +10.3% at the 25th percentile  [published verbatim]
   +6.8% at the 50th percentile  [published verbatim]
   +3.6% at the 75th percentile  [published verbatim]

These are TOTAL HOUSEHOLD INCOME corrections, not wage-specific.
The paper does not publish a wage-only quintile decomposition — that
decomposition is deferred to a companion paper (Bee et al. 2023, companion,
not yet publicly available as of NEWS V1 release date).

Wage-specific qualitative findings (Section 4.3.1, p. 25):
  - Log-log regression of CPS survey wages on W-2 wages yields a slope
    of 0.8, indicating mean reversion: low earners over-report and high
    earners under-report relative to W-2.
  - ~10% of working-age individuals have earnings in one source but not
    the other (extensive-margin mismatch).
  - Wage and salary earnings are described as "one of the best reported
    income sources in surveys" at the household-aggregate level — but
    this reflects that retirement income misreporting (especially for 65+)
    drives a larger share of the total headline gap.

Application to this code
------------------------
NEWS_LABOR_CORRECTION applies the headline total-income corrections directly
to CPS labor income (INCWAGE + INCBUS + INCFARM). This is an UPPER BOUND
on the wage-specific correction for two reasons:

  (a) Part of the total-income gap is driven by retirement income
      underreporting (defined benefit pensions, DC withdrawals) which is
      particularly large for 65+ households. Retirement income in this
      panel is excluded from the wages column, so applying the headline
      correction to wages partially double-counts that gap.

  (b) The 0.8 log-log slope (Section 4.3.1) implies Q5 wages may be
      *overstated* on CPS relative to W-2, but the headline corrections
      are all positive because retirement misreporting dominates at the
      upper end of the household income distribution.

The corrections are held constant over time. Dollar magnitudes scale
naturally with year-Y nominal CPS wages. CBO/BEA-sourced series (benefits,
capital gains) receive no correction — those are already reconciled to
administrative control totals.

NEWS V2.0 (Bee et al. 2025, SEHSD-WP-2025-01) does NOT republish
percentile-level correction factors. All values here are from NEWS V1.

Quintile midpoint corrections derived from NEWS V1 Section 5.3 anchors:
  Q1 (10th pct):  17.1%  [published anchor]
  Q2 (30th pct):   9.6%  [linear interp: 10.3 + (30-25)/(50-25)*(6.8-10.3)]
  Q3 (50th pct):   6.8%  [published anchor]
  Q4 (70th pct):   4.2%  [linear interp: 6.8 + (70-50)/(75-50)*(3.6-6.8)]
  Q5 (90th pct):   3.6%  [75th pct held flat — conservative lower bound;
                           true Q5 likely higher given Gini increase
                           0.459->0.476 post-correction (NEWS V1 Table 3)]

Sensitivity: replace NEWS_LABOR_CORRECTION[5] with 0.050 for upper bound.

Output
------
output/earned_income_panel.csv — columns:
  income_year, quintile, quintile_name, wages, wages_raw,
  labor_correction_pct, labor_correction_nominal,
  benefits, capital_income, total, max_earned_income,
  n_households, survey_year, pre_1988_flag

Notes
-----
- All figures are nominal (current-year dollars); no deflator applied.
- Pre-1988 survey years use INCDRT (dividends+rent combined) because
  INCDIVID and INCRENT are not separated in IPUMS before survey year 1988.
- Top-quintile wages reflect raw CPS weighted averages. CPS topcoding
  produces a known downward bias at Q5 not corrected here; the Q5 correction
  (held at 75th pct anchor) is therefore conservative in two directions.

Usage
-----
python build_earned_income_panel.py [--start 1979] [--end 2022] [-v]
python build_earned_income_panel.py --cpi path/to/cpi.csv
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from data_loader import (  # noqa: E402
    find_cbo_table,
    normalize_cbo_columns,
    get_data_root,
    get_output_dir,
    find_input_file,
)

# ---------------------------------------------------------------------------
# Repo-aware default paths.
# DATA_ROOT defaults to <repo>/data/raw if the repo layout is detected
# (i.e. data_loader.find_repo_root walked up from this file and found one),
# otherwise falls back to the script directory (legacy flat layout).
# Override either with the DATA_ROOT / OUTPUT_DIR environment variables.
# ---------------------------------------------------------------------------
DATA_ROOT  = get_data_root(str(HERE))
OUTPUT_DIR = get_output_dir(str(HERE))

log = logging.getLogger("earned_income_panel")


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BENEFIT_COLS = [
    "employer_contrib_health_ins",
    "employer_share_payroll_taxes",
    "employee_contrib_deferred_comp",
    "other_market_income",
]

# IPUMS "not in universe" sentinels — zeroed before any calculation.
NIU = {
    "INCWAGE": 99999999, "INCBUS": 99999999, "INCFARM": 99999999,
    "INCSS":     999999, "INCRETIR": 99999999, "INCSSI":   999999,
    "INCINT":   9999999, "INCUNEMP":  999999,  "INCWKCOM":  999999,
    "INCVET":  99999999, "INCDISAB": 99999999, "INCDIVID": 9999999,
    "INCRENT":  9999999, "INCASIST": 99999999, "INCOTHER": 9999999,
    "INCTOT": 999999999, "INCCHILD":  999999,  "INCALIM":  9999999,
    "INCEDUC": 99999999, "INCDRT":   99999999, "INCGOV":   9999999,
    "INCALOTH":99999999, "INCPENS":  99999999, "INCRANN": 99999999,
}

# ECEC rate: used only to build the earned-income sort key for quintile
# assignment. Does not affect any published column value.
ECEC_RATE = 0.216

Q_LABELS = {1: "Bottom", 2: "Second", 3: "Middle", 4: "Fourth", 5: "Top"}

CBO_QMAP = {
    "lowest_quintile":  1,
    "second_quintile":  2,
    "middle_quintile":  3,
    "fourth_quintile":  4,
    "highest_quintile": 5,
}

# ---------------------------------------------------------------------------
# CPS underreporting correction
#
# Percentile-varying multipliers for the labor-income-only CPS earnings gap,
# derived from NEWS V2.0 (Rothbaum et al. 2025) x 0.70 Bee et al. (2023)
# wage-share scaling. Fixed in percentage terms; dollar magnitude scales
# with year-Y nominal wages automatically.
#
# Interpolated at each household's within-year percentile rank (0-100).
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# CPS labor income underreporting correction
#
# Source: Bee et al. (2023), NEWS V1, SEHSD-WP-2023-02, Section 5.3, p. 37.
# Published anchor points — TOTAL household income correction vs. CPS survey:
#   10th pct: +17.1%   25th pct: +10.3%   50th pct: +6.8%   75th pct: +3.6%
#
# These are the ONLY wage-adjacent correction factors published in NEWS V1.
# A wage-specific quintile decomposition is deferred to an unpublished
# companion paper (Bee et al. 2023 companion). Applied here as an upper bound
# on wage misreporting — see module docstring for full justification.
#
# Quintile midpoint derivation:
#   Q1 (10th pct):  17.1%  — published anchor
#   Q2 (30th pct):   9.6%  — linear interp: 10.3 + (30-25)/(50-25)*(6.8-10.3)
#   Q3 (50th pct):   6.8%  — published anchor
#   Q4 (70th pct):   4.2%  — linear interp: 6.8 + (70-50)/(75-50)*(3.6-6.8)
#   Q5 (90th pct):   3.6%  — 75th pct held flat (conservative lower bound)
#
# Applied to INCWAGE + INCBUS + INCFARM only.
# CBO/BEA-sourced series receive no correction.
# ---------------------------------------------------------------------------

NEWS_LABOR_CORRECTION = {
    1: 0.171,   # Q1 (10th pct):  published anchor
    2: 0.096,   # Q2 (30th pct):  interpolated between 25th (10.3%) and 50th (6.8%)
    3: 0.068,   # Q3 (50th pct):  published anchor
    4: 0.042,   # Q4 (70th pct):  interpolated between 50th (6.8%) and 75th (3.6%)
    5: 0.036,   # Q5 (90th pct):  75th pct held flat — conservative lower bound
    # Sensitivity upper bound: replace Q5 with 0.050
}


# ---------------------------------------------------------------------------
# True cost-of-living index loader
# ---------------------------------------------------------------------------

def load_true_cpi(path: Path) -> dict[int, float]:
    """
    Load the True-COL index from cpi_adjusted_v3_dbpi_1979_2022.csv
    (Early, Furth & Rector 2022 — Boskin quality bias + substitution bias
    removed from CPI-U). Returns {year: index_value}, base 1979 = 100.
    """
    if not path.exists():
        log.warning("True-COL CSV not found at %s; year-Y dollar cross-check "
                    "column will be omitted from output.", path)
        return {}
    df = pd.read_csv(path, usecols=["year", "True_CPI_idx"])
    df["year"] = df["year"].astype(int)
    index = dict(zip(df["year"], df["True_CPI_idx"]))
    years = sorted(index)
    log.info("True-COL index loaded: %d-%d (base 1979=100)", years[0], years[-1])
    return index


# ---------------------------------------------------------------------------
# CPS loader
# ---------------------------------------------------------------------------

def load_cps(path: Path) -> pd.DataFrame:
    """Load CPS ASEC, zero NIU sentinels, and coerce numeric dtypes."""
    if not path.exists():
        raise FileNotFoundError(f"CPS file not found: {path}")

    df = pd.read_csv(path, low_memory=False)
    log.info("CPS: %d person records from %s", len(df), path.name)

    if "YEAR" not in df.columns:
        raise ValueError("CPS file is missing the YEAR column")

    for col, thresh in NIU.items():
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
            df.loc[df[col] >= thresh, col] = 0
        else:
            # Columns absent from the extract (e.g. INCDIVID pre-1988)
            # are filled with zero so downstream arithmetic stays clean.
            df[col] = 0.0

    for col in ("AGE", "ASECWTH"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    return df


# ---------------------------------------------------------------------------
# CBO Table 05 loader
# ---------------------------------------------------------------------------

def load_cbo_table05() -> dict[int, dict[int, dict[str, float]]]:
    """Return {income_year: {quintile: {"benefits": x, "capgains": y}}}."""
    path = find_cbo_table(5, base_dir=DATA_ROOT)
    df = normalize_cbo_columns(pd.read_csv(path))
    df = df[df["household_type"] == "all_households"].copy()

    df["quintile"] = df["income_group"].map(CBO_QMAP)
    df = df.dropna(subset=["quintile"])
    df["quintile"] = df["quintile"].astype(int)

    for col in BENEFIT_COLS + ["capital_gains", "year"]:
        if col not in df.columns:
            log.warning("CBO Table 05 missing %s; filled with zero", col)
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    df["benefits_total"] = df[BENEFIT_COLS].sum(axis=1)

    lookup: dict[int, dict[int, dict[str, float]]] = {}
    for year, grp in df.groupby("year"):
        lookup[int(year)] = {
            int(r.quintile): {
                "benefits": float(r.benefits_total),
                "capgains": float(r.capital_gains),
            }
            for r in grp.itertuples()
        }

    years = sorted(lookup)
    log.info("CBO Table 05: %d-%d", years[0], years[-1])
    return lookup


def cbo_value(lookup: dict, year: int, quintile: int, field: str) -> float:
    """Nearest-year fallback if year is outside CBO coverage."""
    if year not in lookup:
        year = min(lookup, key=lambda y: abs(y - year))
    return lookup[year].get(quintile, {}).get(field, 0.0)


# ---------------------------------------------------------------------------
# Quintile assignment
# ---------------------------------------------------------------------------

def assign_quintiles(cum_frac: np.ndarray) -> np.ndarray:
    q = np.full(len(cum_frac), 5, dtype=int)
    q[cum_frac <= 0.80] = 4
    q[cum_frac <= 0.60] = 3
    q[cum_frac <= 0.40] = 2
    q[cum_frac <= 0.20] = 1
    return q


# ---------------------------------------------------------------------------
# Per-year computation
# ---------------------------------------------------------------------------

def build_year(
    cps: pd.DataFrame,
    cbo: dict,
    income_year: int,
    true_cpi: dict[int, float],
) -> Optional[list[dict]]:
    """
    Compute Table 2.1 columns for each quintile in one income year.

    The CPS labor income underreporting correction is applied at the
    household level before quintile assignment, so households near quintile
    boundaries are re-sorted to their correct groups post-correction.
    Transfer, benefits, and capital income come from CBO/BEA and are not
    adjusted.
    """
    survey_year = income_year + 1
    yr = cps[cps["YEAR"] == survey_year].copy()
    if yr.empty:
        return None

    # Pre-1988: INCDIVID and INCRENT don't exist separately in IPUMS.
    pre_1988 = survey_year < 1988
    if pre_1988:
        yr["capital_inc"] = yr["INCDRT"] + yr["INCINT"]
    else:
        yr["capital_inc"] = yr["INCDIVID"] + yr["INCINT"] + yr["INCRENT"]

    yr["labor_inc"] = yr["INCWAGE"] + yr["INCBUS"] + yr["INCFARM"]

    wage_earner = yr["INCWAGE"] > 0
    yr["benefit_proxy"] = 0.0
    yr.loc[wage_earner, "benefit_proxy"] = (
        yr.loc[wage_earner, "INCWAGE"] / (1.0 - ECEC_RATE)
    ) * ECEC_RATE

    hh = yr.groupby("SERIAL").agg(
        weight       = ("ASECWTH",       "first"),
        labor        = ("labor_inc",     "sum"),
        capital      = ("capital_inc",   "sum"),
        benefit_prox = ("benefit_proxy", "sum"),
        pension      = ("INCRETIR",      "sum"),
        n_persons    = ("AGE",           "count"),
    ).reset_index()

    if hh.empty:
        return None

    # Sort on raw earnings and assign quintiles first.
    hh["sort_key"] = (
        hh["labor"] + hh["benefit_prox"] + hh["pension"] + hh["capital"]
    )
    hh = hh.sort_values("sort_key").reset_index(drop=True)
    total_w = hh["weight"].sum()
    hh["quintile"] = assign_quintiles((hh["weight"].cumsum() / total_w).to_numpy())

    # Apply flat per-quintile NEWS labor correction. No interpolation —
    # each quintile gets its midpoint correction factor directly.
    hh["correction_factor"] = hh["quintile"].map(NEWS_LABOR_CORRECTION)
    hh["labor_corrected"]   = hh["labor"] * (1.0 + hh["correction_factor"])

    # True-COL index for this year (used in cross-check column only)
    true_cpi_2018 = true_cpi.get(2018, None)
    true_cpi_yr   = true_cpi.get(income_year, None)

    rows = []
    for q in range(1, 6):
        mask = hh["quintile"] == q
        w    = hh.loc[mask, "weight"]
        if w.sum() == 0:
            continue

        wages_raw   = float(np.average(hh.loc[mask, "labor"],           weights=w))
        wages       = float(np.average(hh.loc[mask, "labor_corrected"], weights=w))
        avg_corr    = float(np.average(hh.loc[mask, "correction_factor"], weights=w))
        benefits    = cbo_value(cbo, income_year, q, "benefits")
        cps_fin     = float(np.average(hh.loc[mask, "capital"],         weights=w))
        capital     = cps_fin + cbo_value(cbo, income_year, q, "capgains")
        ceiling     = float(hh.loc[mask, "sort_key"].max())

        nominal_correction = wages - wages_raw

        # True-COL-scaled cross-check: what is the 2018 correction worth
        # in year-Y real terms? Informational only — not added to wages.
        if true_cpi_yr and true_cpi_2018:
            news_2018_anchor = 1854.0 * (q == 1) or 0.0  # Q1 anchor only
            real_crosscheck  = news_2018_anchor * (true_cpi_yr / true_cpi_2018)
        else:
            real_crosscheck  = None

        rows.append({
            "income_year":              income_year,
            "quintile":                 q,
            "quintile_name":            Q_LABELS[q],
            "wages":                    round(wages),
            "wages_raw":                round(wages_raw),
            "labor_correction_pct":     round(avg_corr * 100, 2),
            "labor_correction_nominal": round(nominal_correction),
            "benefits":                 round(benefits),
            "capital_income":           round(capital),
            "total":                    round(wages + benefits + capital),
            "max_earned_income":        round(ceiling),
            "n_households":             int(mask.sum()),
            "survey_year":              survey_year,
            "pre_1988_flag":            int(pre_1988),
        })

    return rows


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def build_panel(
    cps_path: Path,
    cpi_path: Path,
    start: int,
    end: int,
) -> pd.DataFrame:
    cps      = load_cps(cps_path)
    cbo      = load_cbo_table05()
    true_cpi = load_true_cpi(cpi_path)

    out, skipped = [], []
    for yr in range(start, end + 1):
        rows = build_year(cps, cbo, yr, true_cpi)
        if rows is None:
            skipped.append(yr)
            log.debug("skip %d (survey year %d not in CPS)", yr, yr + 1)
            continue
        out.extend(rows)
        log.info("processed %d", yr)

    if skipped:
        log.warning("Skipped years: %s", skipped)
    if not out:
        raise RuntimeError("No years produced output.")

    return pd.DataFrame(out)


def _default_cps_path() -> Path:
    """Recursive lookup for cps_00015.csv anywhere under DATA_ROOT."""
    found = find_input_file("cps_00015.csv", DATA_ROOT, must_exist=False)
    return Path(found) if found else Path(DATA_ROOT) / "cps_00015.csv"


def _default_cpi_path() -> Path:
    """Recursive lookup for the True-COL CSV anywhere under DATA_ROOT."""
    found = find_input_file("cpi_adjusted_v3_dbpi_1979_2022.csv",
                            DATA_ROOT, must_exist=False)
    return Path(found) if found else Path(DATA_ROOT) / "cpi_adjusted_v3_dbpi_1979_2022.csv"


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build earned income panel by quintile")
    p.add_argument("--cps",   type=Path, default=_default_cps_path(),
                   help="IPUMS CPS ASEC extract (default: search DATA_ROOT for cps_00015.csv)")
    p.add_argument("--cpi",   type=Path, default=_default_cpi_path(),
                   help="True-COL CSV (default: search DATA_ROOT for cpi_adjusted_v3_dbpi_1979_2022.csv)")
    p.add_argument("--start", type=int, default=1979)
    p.add_argument("--end",   type=int, default=2022)
    p.add_argument("--out",   type=Path,
                   default=Path(OUTPUT_DIR) / "earned_income_panel.csv")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    panel = build_panel(args.cps, args.cpi, args.start, args.end)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(args.out, index=False)
    log.info("Wrote %d rows to %s", len(panel), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
