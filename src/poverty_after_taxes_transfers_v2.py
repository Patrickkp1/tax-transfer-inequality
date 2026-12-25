"""
poverty_after_taxes_transfers_v2.py

v2 changes (vs poverty_after_taxes_transfers.py)
------------------------------------------------
1. Starts in 1979 instead of 1991.  Uses an IPUMS CPS ASEC extract for all
   years (1980-2023 surveys) instead of the Census API, which starts in 1992.
2. IPUMS has the Census tax variables only from the 1992 survey on.  For
   income years 1979-1990, taxes come from NBER TAXSIM
   (src/taxsim_poverty_taxes.py).
3. Unemployment insurance is a separate CPS variable only from the 1988
   survey on, so it is scaled up to the BEA total only from income year 1987.
4. The 2014 survey has two half-samples (old and new income questions), each
   weighted to the full population.  Both are used, at half weight.

Share of people in poverty, 1979-2022, three ways:

  1. Official      Census's official rate: family money income before taxes
                   (cash only) against the official poverty threshold.
                   
  2. After taxes   The same thresholds, but family income is income after
     and transfers taxes and all transfers this paper counts that the CPS
                   can place on a family (see below).
                   
  3. After taxes   As in 2, but the thresholds rise with the bias-adjusted
     and transfers, CPI instead of the CPI-U from 1979 on.
     bias-adjusted
     CPI

Data
----
data/raw/cps_poverty_1980_2023.csv.gz   IPUMS CPS ASEC 1980-2023, person records
    (IPUMS extract cps_00021, renamed; not stored in the repo under IPUMS terms of use).
    Variables: YEAR SERIAL ASECWTH ASECWT ASECFLAG HFLAG PERNUM RELATE AGE FAMSIZE FAMUNIT
    OFFPOV OFFPOVUNIV OFFTOTVAL OFFCUTOFF INCSS INCSSI INCWELFR INCUNEMP STAMPVAL
    FRELUNCH HEATVAL PUBHOUS RENTSUB HIMCAIDLY HIMCARELY FEDTAX FEDTAXAC EITCRED
    ACTCCRD FICA STATETAX
output/taxsim_poverty_taxes_1979_1990.csv       taxes for 1979-1990, from TAXSIM

Income after taxes and transfers for each family:
    money income (already includes Social Security, SSI, welfare,
                  unemployment insurance and other cash benefits)
  + cash benefits people forgot to report: each program's CPS dollars are
    scaled up to its national total (BEA NIPA Table 3.12: Social Security
    line 5, unemployment insurance line 7, SSI line 23, family assistance
    line 35).  Surveys miss a large share of benefit dollars (Meyer, Mok
    and Sullivan 2015), so this puts the CPS on the same footing as the
    paper's administrative totals.
  + SNAP, scaled the same way to BEA line 21
  + free and reduced-price school meals: USDA federal cost (cncost.xlsx)
    split evenly across the children the CPS reports getting them
  + rental assistance: the paper's OMB housing total split evenly across
    households in public housing or paying lower rent because of government
  + energy assistance as reported (from the 1982 survey on)
  + Medicare and Medicaid at average government cost per person covered:
    the paper's national totals (Medicare net of premiums, BEA line 32 for
    Medicaid/CHIP) divided by the CPS count of people covered
  - federal income tax after credits (the EITC and the refundable child
    credit make it negative for many low-income families)
  - state income tax
  - employee payroll tax
Household amounts (SNAP, meals, housing, energy) go to the householder's family.

Bias-adjusted thresholds: official thresholds rise each year with the CPI-U.
Version 3 multiplies them by (bias-adjusted CPI / CPI-U), both set to 1 in
1979, from output/cpi_adjusted_v3_dbpi_1979_2022.csv.  In 1979 the two
after-tax lines are the same by construction.

The column after_taxes_transfers_no_health repeats measure 2 without
Medicare and Medicaid, to show how much of the drop comes from counting
health coverage at cost.

Output: output/poverty_rates_v2.csv (the chart is made by src/fig_inflation_and_poverty_v2.py)
"""

import os, glob
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RAW = os.path.join(REPO, "data", "raw")
OUT = os.path.join(REPO, "output")


def find_file(pattern):
    hits = sorted(glob.glob(os.path.join(RAW, "**", pattern), recursive=True))
    if not hits:
        raise SystemExit(f"ERROR: no file matching {pattern} under {RAW}")
    return hits[-1]


# ---------------------------------------------------------------- national totals ($ millions)
bea_raw = pd.read_excel(find_file("Table-1.xlsx"), header=None)
bea_years = pd.to_numeric(bea_raw.iloc[5, :], errors="coerce")
bea_lines = pd.to_numeric(bea_raw.iloc[:, 0], errors="coerce")
bea_col = {int(y): c for c, y in bea_years.items() if pd.notna(y)}
bea_row = {int(n): r for r, n in bea_lines.items() if pd.notna(n) and r >= 7}


def bea(line, year):
    return float(pd.to_numeric(bea_raw.iloc[bea_row[line], bea_col[year]], errors="coerce"))


# school meals, USDA federal cost (same reader as the transfer panel)
raw = pd.read_excel(find_file("cncost.xlsx"), sheet_name=0, header=None)
school_meals = {}
for label, value in zip(raw.iloc[:, 0], pd.to_numeric(raw.iloc[:, -1], errors="coerce")):
    s = str(label).strip()
    if s[:4].isdigit() and pd.notna(value):
        school_meals[int(s[:4])] = float(value)

# rental assistance, OMB outlays (same accounts as the transfer panel)
HUD = "Department of Housing and Urban Development"
USDA = "Department of Agriculture"
HOUSING_ACCOUNTS = {(HUD, 164), (HUD, 319), (HUD, 302), (HUD, 303), (HUD, 195), (HUD, 163),
                    (HUD, 304), (HUD, 481), (HUD, 218), (HUD, 320), (HUD, 237), (HUD, 206),
                    (USDA, 137), (USDA, 2002)}
omb = pd.read_excel(find_file("outlays_fy*.xlsx"))
omb = omb[omb["Subfunction Code"] == 604]
omb = omb[[(a, int(c)) in HOUSING_ACCOUNTS for a, c in zip(omb["Agency Name"], omb["Account Code"])]]
housing = {y: pd.to_numeric(omb[str(y)].astype(str).str.replace(",", ""), errors="coerce").fillna(0).sum() / 1000
           for y in range(1979, 2023)}

# Medicare (net of premiums) and Medicaid totals from the paper's transfer panel
panel = pd.read_csv(os.path.join(OUT, "transfer_distribution_panel.csv"))
panel = panel[panel["quintile"].isin(["bottom", "second", "middle", "fourth", "top"])]
medicare_total = (panel["medicare"] * panel["hh_per_quintile"]).groupby(panel["income_year"]).sum() / 1e6
medicaid_total = (panel["medicaid_chip"] * panel["hh_per_quintile"]).groupby(panel["income_year"]).sum() / 1e6

# CPI: bias-adjusted index / CPI-U index, both 1 in 1979
cpi = pd.read_csv(os.path.join(OUT, "cpi_adjusted_v3_dbpi_1979_2022.csv")).set_index("year")
threshold_factor = cpi["True_CPI_idx"] / cpi["CPI_U_idx"]

# ---------------------------------------------------------------- CPS data
cps = pd.read_csv(find_file("cps_poverty_1980_2023.csv*"))
cps = cps[cps["ASECFLAG"] == 1]
half = cps["HFLAG"].notna()                                       # 2014: two half-samples
cps.loc[half, "ASECWT"] = cps.loc[half, "ASECWT"] / 2
cps.loc[half, "ASECWTH"] = cps.loc[half, "ASECWTH"] / 2

# IPUMS "not in universe" codes.  Values at or above the code are set to 0.
NIU_CODES = {"INCSS": 999999, "INCSSI": 999999, "INCWELFR": 999999, "INCUNEMP": 999999,
             "EITCRED": 9999, "ACTCCRD": 99999, "FEDTAX": 99999999, "FEDTAXAC": 99999999,
             "FICA": 99999, "STATETAX": 9999999, "FRELUNCH": 98}
for col, code in NIU_CODES.items():
    cps[col] = cps[col].where(cps[col] < code, 0)
cps = cps.fillna(0)

taxsim = pd.read_csv(os.path.join(OUT, "taxsim_poverty_taxes_1979_1990.csv"))

# ---------------------------------------------------------------- each year
results = []
for survey_year in range(1980, 2024):
    year = survey_year - 1                     # income year
    df = cps[(cps["YEAR"] == survey_year) & (cps["ASECWT"] > 0)].copy()
    df["hh_id"] = df["SERIAL"]
    df["fam_pos"] = df["FAMUNIT"]
    df["weight"] = df["ASECWT"]

    # ---- taxes ----
    if survey_year < 1992:                     # TAXSIM, on the person each return is named after
        t = taxsim[taxsim["YEAR"] == survey_year].set_index(["SERIAL", "PERNUM"])
        key = pd.MultiIndex.from_arrays([df["SERIAL"], df["PERNUM"]])
        df["fed_net"]   = t["fed_tax"].reindex(key).fillna(0).values
        df["state_tax"] = t["state_tax"].reindex(key).fillna(0).values
        df["payroll"]   = t["payroll_tax"].reindex(key).fillna(0).values
    else:                                      # Census tax model, as reported in the CPS
        if survey_year < 2005:                 # FEDTAX is before the EITC; no child credit yet in the file
            df["fed_net"] = df["FEDTAX"] - df["EITCRED"]
        else:                                  # FEDTAXAC is after all credits
            df["fed_net"] = df["FEDTAXAC"]
        df["state_tax"] = df["STATETAX"]
        df["payroll"] = df["FICA"]

    # ---- scale-ups for underreported cash benefits and SNAP ----
    def cps_total(col):                        # $ millions
        return (df[col] * df["weight"]).sum() / 1e6

    hh = df[df["RELATE"] == 101]               # householders
    scale = {"INCSS": bea(5, year) / cps_total("INCSS"),
             "INCSSI": bea(23, year) / cps_total("INCSSI"),
             "INCWELFR": bea(35, year) / cps_total("INCWELFR")}
    if survey_year >= 1988:                    # unemployment insurance reported on its own
        scale["INCUNEMP"] = bea(7, year) / cps_total("INCUNEMP")
    hh_weight = hh["ASECWTH"]
    snap_scale = bea(21, year) / ((hh["STAMPVAL"] * hh_weight).sum() / 1e6)

    # ---- per-unit values for in-kind benefits ----
    meal_value = school_meals[year] * 1e6 / (hh["FRELUNCH"] * hh_weight).sum()
    subsidized = (hh["PUBHOUS"] == 2) | (hh["RENTSUB"] == 2)
    rent_value = housing[year] * 1e6 / hh_weight[subsidized].sum()
    medicare_value = medicare_total[year] * 1e6 / df.loc[df["HIMCARELY"] == 2, "weight"].sum()
    medicaid_value = medicaid_total[year] * 1e6 / df.loc[df["HIMCAIDLY"] == 2, "weight"].sum()

    # ---- person amounts, added up to families ----
    df["extra_cash"] = sum((scale[c] - 1) * df[c] for c in scale)
    df["health"] = medicare_value * (df["HIMCARELY"] == 2) + medicaid_value * (df["HIMCAIDLY"] == 2)
    df["taxes"] = df["fed_net"] + df["state_tax"] + df["payroll"]
    fam = df.groupby(["hh_id", "fam_pos"])[["extra_cash", "health", "taxes"]].sum()
    fam.columns = ["extra_cash_fam", "health_fam", "taxes_fam"]

    # household in-kind benefits go to the householder's family
    hh_kind = pd.DataFrame({
        "hh_id": hh["hh_id"],
        "fam_pos": hh["fam_pos"],
        "in_kind": snap_scale * hh["STAMPVAL"] + meal_value * hh["FRELUNCH"]
                   + rent_value * subsidized + hh["HEATVAL"],
    }).set_index(["hh_id", "fam_pos"])
    fam = fam.join(hh_kind, how="left").fillna(0)

    people = df[df["OFFPOVUNIV"] == 1].join(fam, on=["hh_id", "fam_pos"])
    resources = (people["OFFTOTVAL"] + people["extra_cash_fam"] + people["health_fam"]
                 + people["in_kind"] - people["taxes_fam"])
    w = people["weight"]
    official = (w * (people["OFFPOV"] == 1)).sum() / w.sum()
    after = (w * (resources < people["OFFCUTOFF"])).sum() / w.sum()
    after_bias = (w * (resources < people["OFFCUTOFF"] * threshold_factor[year])).sum() / w.sum()
    # check: same as "after" but leaving out Medicare and Medicaid
    no_health = (w * (resources - people["health_fam"] < people["OFFCUTOFF"])).sum() / w.sum()
    results.append({"year": year,
                    "official": round(100 * official, 2),
                    "after_taxes_transfers": round(100 * after, 2),
                    "after_taxes_transfers_bias_cpi": round(100 * after_bias, 2),
                    "after_taxes_transfers_no_health": round(100 * no_health, 2),
                    "threshold_factor": round(threshold_factor[year], 3),
                    "medicaid_per_person": round(medicaid_value),
                    "medicare_per_person": round(medicare_value),
                    "taxes_billions": round((df["taxes"] * df["weight"]).sum() / 1e9, 1),
                    "snap_scale": round(snap_scale, 2),
                    "soc_sec_scale": round(scale["INCSS"], 2),
                    "ssi_scale": round(scale["INCSSI"], 2),
                    "welfare_scale": round(scale["INCWELFR"], 2),
                    "unemp_scale": round(scale.get("INCUNEMP", float("nan")), 2)})
    r = results[-1]
    print(year, r["official"], r["after_taxes_transfers"], r["after_taxes_transfers_bias_cpi"],
          r["after_taxes_transfers_no_health"], r["taxes_billions"])

out = pd.DataFrame(results)
out.to_csv(os.path.join(OUT, "poverty_rates_v2.csv"), index=False)
print("Saved output/poverty_rates_v2.csv")
