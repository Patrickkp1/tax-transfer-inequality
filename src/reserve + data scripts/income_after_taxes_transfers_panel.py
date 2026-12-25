#!/usr/bin/env python3
"""
income_after_taxes_transfers_panel.py
============================
Builds a long-format panel of household income after transfers and taxes by
income quintile, 1979–2022.

This script is the assembly stage of the tax-and-transfer research pipeline.
It joins three upstream panels — earned income, government transfers, and taxes
— and adds a fourth component estimated here: private transfers. The final
panel reports Income Before Taxes (IBT) and Income After Taxes (IAT) for five
equal-household quintiles in each year.

How the panel is assembled
---------------------------
For each income year and quintile the script reads:

  Earned Income       ← earned_income_panel.csv          (column: total)
  Govt Transfers      ← transfer_distribution_panel.csv  (column: total_govt)
  Taxes               ← tax_distribution_panel.csv       (column: total_taxes)
  Private Transfers   ← computed here (CPS ASEC + Giving USA)

The derived columns are:
  IBT          = Earned + Govt Transfers + Private Transfers
  IAT          = IBT − Taxes
  tax_pct_ibt  = Taxes / IBT × 100

Private Transfer Methodology (three-component approach)
---------------------------------------------------------
Private transfers are split into three components, each distributed across
quintiles using empirically grounded weights from published sources:

COMPONENT A — Child support + alimony (INCCHILD + INCALIM)
  Source: Census CPS Child Support Supplement 2018 (income year 2017).
  Custodial parents cluster at Q2/Q3; Q1 rarely receives consistent support.
  Weights: Q1=15%, Q2=35%, Q3=28%, Q4=14%, Q5=8%

COMPONENT B — Informal household cash assistance (INCASIST / INCOTHER)
  Source: Karen (2023), LIS Working Paper No. 851, Table 2, Model 1.
  Uses bivariate odds ratios of receiving an informal transfer vs. the Q3
  reference group, then normalizes to sum to 1.
  Odds: Q1=4.06, Q2=1.54, Q3=1.00, Q4=0.67, Q5=0.65

COMPONENT C — Giving USA household-directed charitable donations
  Source: Giving USA 2014 Data Tables PDF (pp. 4–5) for 1979–2013;
  Giving USA annual report highlights/press releases for 2014–2022.
  Method: Each Giving USA recipient category has a household-directed fraction
  (the share of that category's donations that flow through to real households
  as a private transfer). Fractions are applied category by category, then
  summed, to get total dollars reaching individual households each year.

  HH-directed fractions by category:
    Religion                5%  (food pantries, emergency cash from congregations)
    Education               5%  (scholarships, direct student aid)
    Human Services         50%  (Feeding America, food banks, emergency cash)
    Foundations             0%  (pass-through vehicles — double-count risk)
    Health                  8%  (hospital charity care, patient assistance)
    Public-Society Benefit  5%  (community development, some direct aid)
    International Affairs  25%  (GiveDirectly, UNICEF, food/medicine transfers)
    Arts/Culture            0%  (institutional — not directly HH-reaching)
    Environment/Animals     0%  (institutional)
    Individuals           100%  (by definition: direct gifts to individuals)

  The quintile distribution of the HH-directed total uses:
    Q1=45%, Q2=30%, Q3=15%, Q4=6%, Q5=4%
  (based on Feeding America client income distribution and CBO means-tested
   transfer data)

CPS column availability by era
---------------------------------
  Pre-1988:  Only INCALOTH available (combined alimony + assistance proxy)
  1988–2018: INCCHILD, INCASIST, INCOTHER, INCALIM all present
  2019+:     INCALIM absorbed into INCOTHER; use INCCHILD + INCASIST + INCOTHER
  1979–1986: Giving USA does not track International Affairs or Env/Animals
             (those category columns are None → treated as $0)
  2004+:     "To Individuals" column first appears in Giving USA data tables

Upstream file dependencies
---------------------------
  earned_income_panel.csv          — from build_earned_income_panel.py
  transfer_distribution_panel.csv  — from transfer_distribution_panel.py
  tax_distribution_panel.csv       — from tax_distribution_panel.py

Output
------
  output/income_after_taxes_transfers_panel.csv — long-format panel:
    income_year × quintile (Bottom / Second / Middle / Fourth / Top / Average)

References
----------
Karen, R. (2023). LIS Working Paper Series No. 851.
Giving USA Annual Reports (1979–2022).
Giving USA 2014 Data Tables PDF, pp. 4–5.
US Census Bureau (2018). CPS Child Support Supplement.
CBO (2020). The Distribution of Household Income, 2017.
"""


import os
import sys
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Path setup — inputs auto-discovered under DATA_ROOT (default <repo>/data/raw),
# upstream panel CSVs read from OUTPUT_DIR (default <repo>/output).  Both can
# be overridden with the DATA_ROOT / OUTPUT_DIR environment variables.
# ---------------------------------------------------------------------------
script_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, script_dir)

from data_loader import (  # noqa: E402
    get_data_root, get_output_dir, find_input_file,
)

DATA_ROOT  = get_data_root(script_dir)
OUTPUT_DIR = get_output_dir(script_dir)

def build_path(filename):
    """Resolve a raw input file by recursive search under DATA_ROOT."""
    found = find_input_file(filename, DATA_ROOT, must_exist=False)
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
# Distributional weights — all sourced from peer-reviewed literature
# ---------------------------------------------------------------------------

# Component A: child support + alimony weights
# Source: Census CPS Child Support Supplement 2018 (income year 2017).
# Custodial parents are concentrated in Q2/Q3; Q1 has low enforcement rates.
child_support_weights = {
    "Bottom": 0.15, "Second": 0.35, "Middle": 0.28, "Fourth": 0.14, "Top": 0.08,
}

# Component B: informal cash assistance weights (INCASIST / INCOTHER)
# Source: Karen (2023), LIS WP 851, Table 2, Model 1 — bivariate odds ratios
# of receiving an informal transfer relative to the Q3 reference group.
# We normalize the raw odds so they sum to 1 and can be used as shares.
karen_raw_odds = {"Bottom": 4.06, "Second": 1.54, "Middle": 1.00, "Fourth": 0.67, "Top": 0.65}
odds_sum = sum(karen_raw_odds.values())
informal_assistance_weights = {q: karen_raw_odds[q] / odds_sum for q in quintile_labels}

# Component C: Giving USA household-directed quintile shares
# Source: Feeding America (94% of clients below 185% FPL) and CBO (2020)
# means-tested transfer distribution. Lower quintiles receive the vast
# majority of direct charitable transfers.
giving_usa_quintile_weights = {
    "Bottom": 0.45, "Second": 0.30, "Middle": 0.15, "Fourth": 0.06, "Top": 0.04,
}

# ---------------------------------------------------------------------------
# Giving USA household-directed fractions by recipient category
# ---------------------------------------------------------------------------
# For each Giving USA category, this fraction represents the share of total
# donations that ultimately flow through to individual US households as a
# direct private transfer (as opposed to funding institutional operations,
# international relief, or endowments).
giving_hh_directed_fractions = {
    "Religion":               0.05,  # ~3–5% of church budgets go to direct aid (FACTS on Finance 2022)
    "Education":              0.05,  # scholarships and student aid paid directly to individuals
    "Human Services":         0.50,  # ~40–50% net of staffing/logistics (Urban Institute Form 990 data)
    "Foundations":            0.00,  # pass-through vehicles — including here would double-count
    "Health":                 0.08,  # hospital charity care + patient assistance programs (0.05–0.10 range)
    "Public-Society Benefit": 0.05,  # community development grants, some direct aid
    "International Affairs":  0.25,  # GiveDirectly, UNICEF, food/medicine cash transfers (0.20–0.40 range)
    "Arts/Culture/Humanities":0.00,  # institutional — does not reach individual households
    "Environment/Animals":    0.00,  # institutional
    "Individuals":            1.00,  # by definition: these are direct gifts to individuals
}

# ---------------------------------------------------------------------------
# Giving USA annual totals by recipient category (in $billions)
# ---------------------------------------------------------------------------
# Sources:
#   1979–2013: Giving USA 2014 Data Tables PDF, pp. 4–5
#              "Contributions by type of recipient organization, 1973–2013"
#   2014–2022: Giving USA annual report highlights / press releases
#
# Notes on column coverage:
#   • "International Affairs" and "Environment/Animals" not tracked before 1987 → None
#   • "Individuals" (direct gifts) not tracked separately before 2004 → None
#   • None values are treated as $0 in giving_usa_hh_directed_dollars()
giving_usa_by_recipient = {
    1979: {"Religion": 20.17, "Education": 4.70,  "Human Services": 4.31,
           "Health": 4.28,  "Public-Society Benefit": 1.82,
           "Arts/Culture/Humanities": 1.98, "Foundations": 3.64,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1980: {"Religion": 22.23, "Education": 5.07,  "Human Services": 4.45,
           "Health": 4.48,  "Public-Society Benefit": 2.28,
           "Arts/Culture/Humanities": 2.12, "Foundations": 6.02,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1981: {"Religion": 25.05, "Education": 5.93,  "Human Services": 4.59,
           "Health": 4.63,  "Public-Society Benefit": 2.13,
           "Arts/Culture/Humanities": 2.28, "Foundations": 8.28,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1982: {"Religion": 28.06, "Education": 4.94,  "Human Services": 2.88,
           "Health": 3.06,  "Public-Society Benefit": 3.21,
           "Arts/Culture/Humanities": 0.97, "Foundations": 10.29,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1983: {"Religion": 31.84, "Education": 5.33,  "Human Services": 3.04,
           "Health": 3.46,  "Public-Society Benefit": 3.77,
           "Arts/Culture/Humanities": 1.41, "Foundations": 10.06,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1984: {"Religion": 35.55, "Education": 6.37,  "Human Services": 3.34,
           "Health": 3.87,  "Public-Society Benefit": 4.68,
           "Arts/Culture/Humanities": 1.69, "Foundations": 7.90,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1985: {"Religion": 38.21, "Education": 6.75,  "Human Services": 3.68,
           "Health": 4.59,  "Public-Society Benefit": 4.09,
           "Arts/Culture/Humanities": 1.89, "Foundations": 5.98,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1986: {"Religion": 41.68, "Education": 8.46,  "Human Services": 3.77,
           "Health": 4.37,  "Public-Society Benefit": 7.66,
           "Arts/Culture/Humanities": 2.50, "Foundations": 7.59,
           "International Affairs": None,   "Environment/Animals": None, "Individuals": None},
    1987: {"Religion": 43.51, "Education": 8.08,  "Human Services": 3.99,
           "Health": 4.71,  "Public-Society Benefit": 4.86,
           "Arts/Culture/Humanities": 2.60, "Foundations": 7.00,
           "International Affairs": 1.45,  "Environment/Animals": 0.84, "Individuals": None},
    1988: {"Religion": 45.15, "Education": 8.79,  "Human Services": 4.45,
           "Health": 5.59,  "Public-Society Benefit": 5.20,
           "Arts/Culture/Humanities": 3.01, "Foundations": 3.93,
           "International Affairs": 1.46,  "Environment/Animals": 0.94, "Individuals": None},
    1989: {"Religion": 47.77, "Education": 11.31, "Human Services": 6.52,
           "Health": 6.42,  "Public-Society Benefit": 6.02,
           "Arts/Culture/Humanities": 3.42, "Foundations": 4.41,
           "International Affairs": 1.64,  "Environment/Animals": 1.08, "Individuals": None},
    1990: {"Religion": 49.79, "Education": 11.83, "Human Services": 6.69,
           "Health": 7.75,  "Public-Society Benefit": 6.56,
           "Arts/Culture/Humanities": 3.69, "Foundations": 3.83,
           "International Affairs": 2.06,  "Environment/Animals": 1.29, "Individuals": None},
    1991: {"Religion": 50.00, "Education": 12.10, "Human Services": 7.50,
           "Health": 7.63,  "Public-Society Benefit": 6.73,
           "Arts/Culture/Humanities": 3.82, "Foundations": 4.46,
           "International Affairs": 1.62,  "Environment/Animals": 1.49, "Individuals": None},
    1992: {"Religion": 50.95, "Education": 13.21, "Human Services": 9.14,
           "Health": 8.52,  "Public-Society Benefit": 7.15,
           "Arts/Culture/Humanities": 4.16, "Foundations": 5.01,
           "International Affairs": 2.12,  "Environment/Animals": 1.59, "Individuals": None},
    1993: {"Religion": 52.89, "Education": 14.36, "Human Services": 9.67,
           "Health": 8.79,  "Public-Society Benefit": 8.27,
           "Arts/Culture/Humanities": 4.26, "Foundations": 6.26,
           "International Affairs": 1.94,  "Environment/Animals": 1.79, "Individuals": None},
    1994: {"Religion": 56.43, "Education": 14.09, "Human Services": 9.67,
           "Health": 8.98,  "Public-Society Benefit": 8.11,
           "Arts/Culture/Humanities": 4.60, "Foundations": 6.33,
           "International Affairs": 2.47,  "Environment/Animals": 1.99, "Individuals": None},
    1995: {"Religion": 58.07, "Education": 16.47, "Human Services": 10.67,
           "Health": 17.92, "Public-Society Benefit": 8.76,
           "Arts/Culture/Humanities": 5.29, "Foundations": 8.46,
           "International Affairs": 2.63,  "Environment/Animals": 2.23, "Individuals": None},
    1996: {"Religion": 61.90, "Education": 17.94, "Human Services": 11.97,
           "Health": 18.35, "Public-Society Benefit": 9.40,
           "Arts/Culture/Humanities": 5.98, "Foundations": 12.63,
           "International Affairs": 2.99,  "Environment/Animals": 2.60, "Individuals": None},
    1997: {"Religion": 64.69, "Education": 22.00, "Human Services": 14.35,
           "Health": 13.62, "Public-Society Benefit": 11.23,
           "Arts/Culture/Humanities": 7.18, "Foundations": 13.96,
           "International Affairs": 3.14,  "Environment/Animals": 2.91, "Individuals": None},
    1998: {"Religion": 68.25, "Education": 23.98, "Human Services": 16.32,
           "Health": 12.77, "Public-Society Benefit": 12.51,
           "Arts/Culture/Humanities": 8.10, "Foundations": 19.92,
           "International Affairs": 4.11,  "Environment/Animals": 3.79, "Individuals": None},
    1999: {"Religion": 71.25, "Education": 26.63, "Human Services": 17.56,
           "Health": 13.58, "Public-Society Benefit": 13.58,
           "Arts/Culture/Humanities": 8.80, "Foundations": 28.76,
           "International Affairs": 5.36,  "Environment/Animals": 4.52, "Individuals": None},
    2000: {"Religion": 76.95, "Education": 28.81, "Human Services": 20.79,
           "Health": 15.30, "Public-Society Benefit": 15.00,
           "Arts/Culture/Humanities": 10.56,"Foundations": 24.71,
           "International Affairs": 6.28,  "Environment/Animals": 4.87, "Individuals": None},
    2001: {"Religion": 79.87, "Education": 28.07, "Human Services": 24.28,
           "Health": 16.41, "Public-Society Benefit": 16.56,
           "Arts/Culture/Humanities": 9.73, "Foundations": 25.67,
           "International Affairs": 6.68,  "Environment/Animals": 5.30, "Individuals": None},
    2002: {"Religion": 82.98, "Education": 27.25, "Human Services": 22.71,
           "Health": 15.70, "Public-Society Benefit": 14.22,
           "Arts/Culture/Humanities": 9.93, "Foundations": 19.16,
           "International Affairs": 7.97,  "Environment/Animals": 4.66, "Individuals": None},
    2003: {"Religion": 84.12, "Education": 29.59, "Human Services": 23.49,
           "Health": 17.78, "Public-Society Benefit": 15.96,
           "Arts/Culture/Humanities": 11.11,"Foundations": 21.62,
           "International Affairs": 9.44,  "Environment/Animals": 4.98, "Individuals": None},
    2004: {"Religion": 87.51, "Education": 31.66, "Human Services": 26.10,
           "Health": 19.06, "Public-Society Benefit": 17.66,
           "Arts/Culture/Humanities": 11.23,"Foundations": 20.32,
           "International Affairs": 11.52, "Environment/Animals": 5.78, "Individuals": 1.74},
    2005: {"Religion": 90.86, "Education": 34.99, "Human Services": 30.35,
           "Health": 20.33, "Public-Society Benefit": 20.76,
           "Arts/Culture/Humanities": 12.43,"Foundations": 24.46,
           "International Affairs": 12.71, "Environment/Animals": 6.47, "Individuals": 3.11},
    2006: {"Religion": 94.63, "Education": 40.07, "Human Services": 30.74,
           "Health": 24.22, "Public-Society Benefit": 23.16,
           "Arts/Culture/Humanities": 13.92,"Foundations": 27.10,
           "International Affairs": 13.51, "Environment/Animals": 7.39, "Individuals": 3.83},
    2007: {"Religion": 97.79, "Education": 42.69, "Human Services": 31.45,
           "Health": 25.28, "Public-Society Benefit": 19.99,
           "Arts/Culture/Humanities": 14.92,"Foundations": 37.67,
           "International Affairs": 15.78, "Environment/Animals": 8.05, "Individuals": 3.37},
    2008: {"Religion": 98.22, "Education": 35.89, "Human Services": 35.44,
           "Health": 24.14, "Public-Society Benefit": 17.95,
           "Arts/Culture/Humanities": 12.29,"Foundations": 30.14,
           "International Affairs": 20.57, "Environment/Animals": 7.71, "Individuals": 3.60},
    2009: {"Religion": 99.56, "Education": 34.96, "Human Services": 35.95,
           "Health": 26.08, "Public-Society Benefit": 17.31,
           "Arts/Culture/Humanities": 12.59,"Foundations": 32.39,
           "International Affairs": 16.39, "Environment/Animals": 7.32, "Individuals": 4.20},
    2010: {"Religion": 97.54, "Education": 42.22, "Human Services": 36.78,
           "Health": 27.68, "Public-Society Benefit": 19.21,
           "Arts/Culture/Humanities": 13.38,"Foundations": 27.51,
           "International Affairs": 13.89, "Environment/Animals": 7.93, "Individuals": 3.21},
    2011: {"Religion": 101.78,"Education": 45.05, "Human Services": 38.91,
           "Health": 28.59, "Public-Society Benefit": 21.03,
           "Arts/Culture/Humanities": 14.34,"Foundations": 32.05,
           "International Affairs": 15.38, "Environment/Animals": 8.41, "Individuals": 4.25},
    2012: {"Religion": 105.77,"Education": 47.82, "Human Services": 40.63,
           "Health": 30.06, "Public-Society Benefit": 22.01,
           "Arts/Culture/Humanities": 15.45,"Foundations": 42.30,
           "International Affairs": 16.00, "Environment/Animals": 9.04, "Individuals": 3.65},
    2013: {"Religion": 105.53,"Education": 52.07, "Human Services": 41.51,
           "Health": 31.86, "Public-Society Benefit": 23.89,
           "Arts/Culture/Humanities": 16.66,"Foundations": 35.74,
           "International Affairs": 14.93, "Environment/Animals": 9.72, "Individuals": 3.70},
    2014: {"Religion": 114.90,"Education": 54.60, "Human Services": 42.10,
           "Health": 30.37, "Public-Society Benefit": 26.29,
           "Arts/Culture/Humanities": 17.23,"Foundations": 41.62,
           "International Affairs": 15.10, "Environment/Animals": 10.50,"Individuals": 6.42},
    2015: {"Religion": 119.30,"Education": 57.48, "Human Services": 45.21,
           "Health": 29.81, "Public-Society Benefit": 26.95,
           "Arts/Culture/Humanities": 17.07,"Foundations": 42.26,
           "International Affairs": 15.75, "Environment/Animals": 10.68,"Individuals": 6.56},
    2016: {"Religion": 122.94,"Education": 59.77, "Human Services": 46.80,
           "Health": 33.14, "Public-Society Benefit": 29.89,
           "Arts/Culture/Humanities": 18.21,"Foundations": 40.56,
           "International Affairs": 22.03, "Environment/Animals": 11.05,"Individuals": 7.12},
    2017: {"Religion": 127.37,"Education": 58.90, "Human Services": 50.06,
           "Health": 38.27, "Public-Society Benefit": 29.59,
           "Arts/Culture/Humanities": 19.51,"Foundations": 45.89,
           "International Affairs": 22.97, "Environment/Animals": 11.83,"Individuals": 8.20},
    2018: {"Religion": 124.52,"Education": 58.72, "Human Services": 51.54,
           "Health": 40.78, "Public-Society Benefit": 31.21,
           "Arts/Culture/Humanities": 19.49,"Foundations": 50.29,
           "International Affairs": 22.88, "Environment/Animals": 12.70,"Individuals": 9.06},
    2019: {"Religion": 128.17,"Education": 64.11, "Human Services": 55.99,
           "Health": 41.46, "Public-Society Benefit": 37.16,
           "Arts/Culture/Humanities": 21.64,"Foundations": 53.51,
           "International Affairs": 28.89, "Environment/Animals": 14.16,"Individuals": 10.11},
    2020: {"Religion": 131.08,"Education": 71.34, "Human Services": 65.14,
           "Health": 42.12, "Public-Society Benefit": 48.00,
           "Arts/Culture/Humanities": 19.47,"Foundations": 58.17,
           "International Affairs": 25.89, "Environment/Animals": 16.14,"Individuals": 16.22},
    2021: {"Religion": 135.78,"Education": 70.79, "Human Services": 65.33,
           "Health": 40.58, "Public-Society Benefit": 55.85,
           "Arts/Culture/Humanities": 23.50,"Foundations": 64.26,
           "International Affairs": 27.44, "Environment/Animals": 16.32,"Individuals": 11.74},
    2022: {"Religion": 143.57,"Education": 70.07, "Human Services": 71.98,
           "Health": 51.08, "Public-Society Benefit": 46.86,
           "Arts/Culture/Humanities": 24.67,"Foundations": 56.84,
           "International Affairs": 33.71, "Environment/Animals": 16.10,"Individuals": 12.98},
}


def giving_usa_hh_directed_dollars(income_year):
    """
    Compute the total household-directed Giving USA amount (in billions of dollars)
    for a given income year, using the category-weighted fraction methodology.

    For each Giving USA recipient category, we multiply that category's total
    reported giving ($B) by the fraction of those donations that ultimately
    flow to individual households as a private transfer. Summing across all
    categories gives the national HH-directed total.

    This replaces the simpler "15% of total giving" heuristic used in v4/v5.
    The category-weighted approach matters because the Giving USA recipient mix
    shifts significantly over time — Foundation giving (0% HH-directed) grew
    from ~8% in 1979 to ~14% by 2012, which the flat-rate approach would
    incorrectly count as household income.

    Returns
    -------
    (hh_total_billions, breakdown_dict)
      hh_total_billions  — total HH-directed giving in $B for this year
      breakdown_dict     — per-category detail for diagnostic printing
    Returns (None, {}) if the year isn't in our data.
    """
    year_data = giving_usa_by_recipient.get(income_year)
    if year_data is None:
        return None, {}

    breakdown = {}
    total_hh_billions = 0.0

    for category, amount_billions in year_data.items():
        if amount_billions is None:
            # This category wasn't tracked yet in this year (see notes above)
            continue
        hh_fraction = giving_hh_directed_fractions.get(category, 0.0)
        hh_amount   = amount_billions * hh_fraction
        breakdown[category] = {
            "amount_b": amount_billions,
            "frac":     hh_fraction,
            "hh_b":     hh_amount,
        }
        total_hh_billions += hh_amount

    return total_hh_billions, breakdown

# ---------------------------------------------------------------------------
# External benchmark 2017 values — used only for a cross-check snapshot
# These values are from a published independent source and are used solely
# to check the order-of-magnitude reasonableness of this panel's estimates.
# ---------------------------------------------------------------------------
external_benchmark_2017 = {
    "Bottom":  {"earned":   4_908, "govt": 45_389, "priv": 3_313, "taxes":   3_996},
    "Second":  {"earned":  30_931, "govt": 29_793, "priv": 2_041, "taxes":   8_841},
    "Middle":  {"earned":  66_148, "govt": 17_850, "priv":   947, "taxes":  19_314},
    "Fourth":  {"earned": 112_563, "govt":  9_738, "priv":   865, "taxes":  35_034},
    "Top":     {"earned": 295_904, "govt":  7_282, "priv":   845, "taxes": 106_997},
    "Average": {"earned": 102_093, "govt": 22_010, "priv": 1_602, "taxes":  34_837},
}
benchmark_2017_total_households = 128_579_000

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
for _, row in t22_raw.iterrows():
    yr    = int(row["income_year"])
    qname = str(row["quintile"]).strip().capitalize()
    if qname == "Average":
        continue
    val = float(row["total_govt"])
    if yr not in govt_transfer_lookup:
        govt_transfer_lookup[yr] = {}
    govt_transfer_lookup[yr][qname] = val

    # Also capture households-per-quintile for CPS scaling (v17 uses n_hh_per_q;
    # earlier versions used n_q — try both column names)
    for col_candidate in ("n_hh_per_q", "n_q"):
        if col_candidate in row.index:
            try:
                govt_transfer_lookup[yr]["_n_q"] = float(row[col_candidate])
            except (ValueError, TypeError):
                pass
            break
    for col_candidate in ("n_hh_total", "n_total"):
        if col_candidate in row.index:
            try:
                govt_transfer_lookup[yr]["_n_total"] = float(row[col_candidate])
            except (ValueError, TypeError):
                pass
            break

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
for col_name in ["INCWAGE", "INCBUS", "INCFARM"]:
    if col_name in raw_cps.columns:
        raw_cps[col_name] = pd.to_numeric(raw_cps[col_name], errors="coerce").fillna(0)
        niu_count = (raw_cps[col_name] >= 99999999).sum()
        if niu_count > 0:
            raw_cps.loc[raw_cps[col_name] >= 99999999, col_name] = 0

raw_cps["ASECWTH"] = pd.to_numeric(raw_cps["ASECWTH"], errors="coerce").fillna(0)
raw_cps["YEAR"]    = pd.to_numeric(raw_cps["YEAR"], errors="coerce").fillna(0).astype(int)

# ===========================================================================
# STEP 3: Define private transfer computation function
# ===========================================================================

print()
print("=" * 72)
print("STEP 3  Private Transfer Three-Component Model")
print("=" * 72)
print("""
Component A weights (Census Child Support Supplement 2018):
  Bottom: 15%  Second: 35%  Middle: 28%  Fourth: 14%  Top: 8%

Component B weights (Karen 2023, LIS WP 851 — normalized odds ratios):""")
for q in quintile_labels:
    print(f"  {q}: odds={karen_raw_odds[q]:.2f}  share={informal_assistance_weights[q]:.1%}")
print("""
Giving USA HH-directed weights (Feeding America + CBO 2020):
  Bottom: 45%  Second: 30%  Middle: 15%  Fourth: 6%  Top: 4%

HH-directed amount = Σ(category_$B × category_fraction)
  Religion 5%, Education 5%, Human Services 50%, Health 8%,
  Public-Society 5%, International 25%, Foundations 0%,
  Arts 0%, Environment 0%, Individuals 100%
""")


def compute_private_transfers(income_year, all_years_cps, households_per_quintile):
    """
    Compute per-household private transfer amounts for each quintile.

    The Giving USA component uses the category-weighted HH-directed fractions
    (defined in giving_hh_directed_fractions) rather than a flat multiplier.

    Parameters
    ----------
    income_year             : int
    all_years_cps           : pd.DataFrame — full multi-year CPS ASEC extract
    households_per_quintile : float — actual HH count per quintile from Table 2.2
                              (used to scale CPS sample weights to national totals)

    Returns
    -------
    (priv_per_hh, debug_info)  — or None if no CPS data for this year

    priv_per_hh : dict {quintile -> per-HH private transfer dollars}
    debug_info  : dict with intermediate values for diagnostics
    """
    survey_year = income_year + 1
    year_cps    = all_years_cps[all_years_cps["YEAR"] == survey_year].copy()

    if year_cps.empty:
        return None

    # ── Aggregate person records to household level ───────────────────────
    # We sum private transfer income across all members of each household
    # (SERIAL is the household identifier in IPUMS CPS)
    for col_name in ["INCWAGE", "INCBUS", "INCFARM",
                     "INCCHILD", "INCASIST", "INCOTHER", "INCALIM", "INCALOTH"]:
        if col_name not in year_cps.columns:
            year_cps[col_name] = 0.0

    household_df = year_cps.groupby("SERIAL").agg(
        hh_weight = ("ASECWTH",  "first"),  # household weight (same for all members)
        hh_child  = ("INCCHILD", "sum"),    # child support income
        hh_asist  = ("INCASIST", "sum"),    # informal cash assistance
        hh_other  = ("INCOTHER", "sum"),    # other miscellaneous transfer income
        hh_alim   = ("INCALIM",  "sum"),    # alimony (reported separately pre-2019)
        hh_aloth  = ("INCALOTH", "sum"),    # combined alimony+other (pre-1988 only)
    ).reset_index()

    total_cps_weight = household_df["hh_weight"].sum()

    # Scale CPS sample weights to match the actual national household count
    # from Table 2.2. This ensures our aggregate private transfer totals are
    # nationally representative rather than CPS-sample-specific.
    if households_per_quintile and households_per_quintile > 0 and total_cps_weight > 0:
        national_total_hh = households_per_quintile * 5
        cps_scaling_factor = national_total_hh / total_cps_weight
    else:
        cps_scaling_factor = 1.0

    def weighted_national_sum(col_name):
        """Compute the weighted national aggregate for a given CPS column."""
        return (household_df[col_name] * household_df["hh_weight"]).sum() * cps_scaling_factor

    # ── Component A: child support + alimony ────────────────────────────
    if income_year >= 1988:
        # From 1988 onward CPS reports INCCHILD and INCALIM separately
        child_support_national = weighted_national_sum("hh_child")
        informal_assist_national = weighted_national_sum("hh_asist")
        other_transfer_national  = weighted_national_sum("hh_other")

        if income_year < 2019:
            # INCALIM reported separately through 2018; from 2019 it's rolled into INCOTHER
            alimony_national = weighted_national_sum("hh_alim")
        else:
            alimony_national = 0.0

        # Merge alimony into child support — both are court-ordered transfers
        # and share the same distributional pattern
        child_support_national += alimony_national
    else:
        # Pre-1988: INCALOTH is the only available proxy for informal transfers
        child_support_national   = 0.0
        informal_assist_national = weighted_national_sum("hh_aloth")
        other_transfer_national  = 0.0

    # ── Component C: Giving USA household-directed amount ───────────────
    giving_hh_billions, giving_breakdown = giving_usa_hh_directed_dollars(income_year)

    if giving_hh_billions is None:
        # Should not happen for years 1979–2022, but handle gracefully
        giving_national_dollars = 0.0
        giving_hh_billions = 0.0
        print(f"  WARNING: No Giving USA data for {income_year} — component set to $0")
    else:
        giving_national_dollars = giving_hh_billions * 1e9

    # ── Distribute each component to quintiles ──────────────────────────
    # Each component gets allocated using its own distributional weights,
    # then divided by households-per-quintile to get a per-HH dollar amount.
    households_per_q = (households_per_quintile
                        if households_per_quintile and households_per_quintile > 0
                        else total_cps_weight / 5.0)

    # National totals and their corresponding quintile weight vectors
    component_nationals = {
        "INCCHILD":    child_support_national,
        "INCASIST":    informal_assist_national,
        "INCOTHER":    other_transfer_national,
        "GivingUSA_HH": giving_national_dollars,
    }
    component_weight_vectors = {
        "INCCHILD":     child_support_weights,
        "INCASIST":     informal_assistance_weights,
        "INCOTHER":     informal_assistance_weights,   # same distribution as INCASIST
        "GivingUSA_HH": giving_usa_quintile_weights,
    }

    raw_priv_per_hh = {q: 0.0 for q in quintile_labels}
    for component, national_total in component_nationals.items():
        for q in quintile_labels:
            raw_priv_per_hh[q] += (national_total
                                   * component_weight_vectors[component][q]
                                   / households_per_q)

    priv_per_hh = {q: round(raw_priv_per_hh[q]) for q in quintile_labels}
    priv_per_hh["Average"] = round(sum(priv_per_hh[q] for q in quintile_labels) / 5)

    return priv_per_hh, {
        "total_cps_hh_weight": total_cps_weight,
        "hh_per_quintile_cps": total_cps_weight / 5.0,
        "hh_per_quintile_ref": households_per_q,
        "cps_scaling_factor":  cps_scaling_factor,
        "child_support_national": child_support_national,
        "informal_assist_national": informal_assist_national,
        "other_transfer_national": other_transfer_national,
        "giving_hh_billions":  giving_hh_billions,
        "giving_national_dollars": giving_national_dollars,
        "giving_breakdown":    giving_breakdown,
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

    # Pull household count from Table 2.2 (needed to scale CPS to national totals)
    n_q = govt_yr.get("_n_q", None)
    if n_q is None:
        n_total = govt_yr.get("_n_total", None)
        n_q = n_total / 5 if n_total else None

    # Compute private transfers for this year
    result = compute_private_transfers(income_year, raw_cps, n_q)

    if result is None:
        # CPS data not available — use Giving USA component only (category-weighted)
        cps_missing_years.append(income_year)
        giving_hh_billions, _ = giving_usa_hh_directed_dollars(income_year)
        giving_national = (giving_hh_billions * 1e9) if giving_hh_billions else 0.0
        fallback_n_q = n_q if n_q else 100_000_000 / 5

        priv_per_hh = {
            q: round(giving_national * giving_usa_quintile_weights[q] / fallback_n_q)
            for q in quintile_labels
        }
        priv_per_hh["Average"] = round(sum(priv_per_hh[q] for q in quintile_labels) / 5)
        debug_info = {
            "total_cps_hh_weight": 0,
            "hh_per_quintile_cps": fallback_n_q,
            "child_support_national": 0, "informal_assist_national": 0,
            "other_transfer_national": 0,
            "giving_hh_billions": giving_hh_billions or 0.0,
            "giving_national_dollars": giving_national,
            "cps_scaling_factor": 0,
        }
    else:
        priv_per_hh, debug_info = result

    # ── Compute averages across quintiles (used for the "Average" row) ──
    earned_avg = round(sum(earned_yr[q] for q in quintile_labels) / 5)
    govt_avg   = round(sum(govt_yr[q]   for q in quintile_labels) / 5)
    priv_avg   = priv_per_hh["Average"]
    taxes_avg  = round(sum(taxes_yr[q]  for q in quintile_labels) / 5)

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
        # Income after taxes & transfers, as percentage of earned income.
        # Mirrors Gramm Table 2.4 final column: ~1,000% Bottom, ~99% Middle.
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
          f"scale={debug_info.get('cps_scaling_factor', 0):.0f}x  "
          f"GivingUSA_HH=${debug_info['giving_hh_billions']:.2f}B")

if skipped_years:
    print(f"\n  Skipped (incomplete upstream data): {skipped_years}")
if cps_missing_years:
    print(f"  Years with no CPS data (Giving USA component only): {cps_missing_years}")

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
# STEP 6: Validate 2017 results against the benchmark's published Table 2.4 values
# ===========================================================================
# This is a sanity check — not an expectation of exact replication, since our
# methodology makes several improvements over what the book describes.

print()
print("=" * 72)
print("STEP 6  Validation: 2017 vs. the benchmark Published Table 2.4")
print("=" * 72)

panel_2017 = results_panel[results_panel["income_year"] == 2017].set_index("quintile")

if not panel_2017.empty:
    SEP = "=" * 112
    sep = "─" * 112
    print()
    print(SEP)
    print("TABLE 2.4  Average Annual Household Earned Income, Transfer Payments,")
    print("           and Taxes, and Resulting Income After Taxes — 2017")
    print(SEP)
    print(f"{'Quintile':<12} {'Earned':>10} {'Govt':>10} {'Private':>10} "
          f"{'IBT':>10} {'Taxes':>10} {'IAT':>10} {'Tax%IBT':>8}")
    print(sep)

    for q in quintile_labels + ["Average"]:
        if q not in panel_2017.index:
            continue
        r = panel_2017.loc[q]
        print(f"  {q:<10} {int(r['earned']):>10,} {int(r['govt_transfers']):>10,} "
              f"{int(r['priv_transfers']):>10,} {int(r['ibt']):>10,} "
              f"{int(r['taxes']):>10,} {int(r['iat']):>10,} "
              f"{r['tax_pct_ibt']:>8.1f}")
    print(sep)
    print()

    # Delta table shows how our estimates compare to the benchmark's published values.
    # Positive = our estimate is higher; negative = our estimate is lower.
    print("─" * 112)
    print("DELTA vs. the benchmark Published (our estimate − published)")
    print("─" * 112)
    print(f"{'Quintile':<12} {'ΔEarned':>10} {'ΔGovt':>10} {'ΔPriv':>10} "
          f"{'ΔIBT':>10} {'ΔTaxes':>10} {'ΔIAT':>10} {'ΔTax%':>8}")
    print("─" * 112)

    for q in quintile_labels + ["Average"]:
        if q not in panel_2017.index:
            continue
        our   = panel_2017.loc[q]
        pub   = external_benchmark_2017[q]
        ibt_pub = pub["earned"] + pub["govt"] + pub["priv"]
        iat_pub = ibt_pub - pub["taxes"]
        tax_pct_pub = round(pub["taxes"] / ibt_pub * 100, 1) if ibt_pub > 0 else 0.0

        delta_earned = int(our["earned"])        - pub["earned"]
        delta_govt   = int(our["govt_transfers"]) - pub["govt"]
        delta_priv   = int(our["priv_transfers"]) - pub["priv"]
        delta_ibt    = int(our["ibt"])            - ibt_pub
        delta_taxes  = int(our["taxes"])          - pub["taxes"]
        delta_iat    = int(our["iat"])            - iat_pub
        delta_tax_pct = our["tax_pct_ibt"]        - tax_pct_pub

        print(f"  {q:<10} {delta_earned:>+10,} {delta_govt:>+10,} {delta_priv:>+10,} "
              f"{delta_ibt:>+10,} {delta_taxes:>+10,} {delta_iat:>+10,} {delta_tax_pct:>+8.1f}")
    print("─" * 112)

# ===========================================================================
# STEP 7: Giving USA category-weighted breakdown — diagnostic for select years
# ===========================================================================
# This shows exactly how the HH-directed total was computed for each benchmark
# year, which makes the methodology transparent and easy to audit.

print()
print("=" * 72)
print("STEP 7  Giving USA HH-Directed Breakdown (category-weighted, select years)")
print("=" * 72)
print()
print("  Method: HH_directed_$B = Σ(category_$B × HH_directed_fraction)")
print("  Fractions used: Religion 5%, Education 5%, Human Services 50%,")
print("                  Health 8%, Public-Society 5%, Foundations 0%,")
print("                  International 25%, Arts 0%, Environment 0%, Individuals 100%")
print()

diagnostic_years = {1979, 1990, 2000, 2005, 2010, 2017, 2020, 2022}
for year in sorted(giving_usa_by_recipient.keys()):
    if year not in diagnostic_years:
        continue

    hh_billions, breakdown = giving_usa_hh_directed_dollars(year)
    total_giving_billions  = sum(
        v for v in giving_usa_by_recipient[year].values() if v is not None
    )
    effective_rate = hh_billions / total_giving_billions if total_giving_billions > 0 else 0.0

    print(f"  {year}  Total giving: ${total_giving_billions:.2f}B  →  "
          f"HH-directed: ${hh_billions:.2f}B  "
          f"({effective_rate:.1%} effective HH rate)")

    # Print only categories that actually contribute something
    for cat, details in sorted(breakdown.items(), key=lambda x: -x[1]["hh_b"]):
        if details["hh_b"] > 0:
            print(f"    {cat:<30}: ${details['amount_b']:>6.2f}B × {details['frac']:.0%} "
                  f"= ${details['hh_b']:>6.2f}B")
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
