# U.S. Household Income After Taxes and Transfers, 1979–2022

How much of what a U.S. household earns is left once taxes are paid and government benefits arrive, and how has that changed since 1979? This project answers for five income groups. It then divides the top fifth into four smaller household groups and makes separate estimates for tax returns with the highest incomes.

The companion paper is Who Pays More Than They Get Back?. The scripts write their data, tables and charts to `output/` and never edit the paper.

## What the measures mean

| Measure | Calculation | Interpretation |
|---|---|---|
| Household income after taxes and transfers | Earnings + government transfers + private receipts − taxes | Includes benefits in kind and gross private receipts. |
| Net fiscal balance (Figure 2) | Government transfers − taxes | Positive means the group received more from government than it paid. |
| Net tax rate | 100 × (taxes − government transfers) / earnings | Negative means government benefits exceeded taxes. |
| Final income as a percentage of earnings | 100 × final income / earnings | At 100%, final income equals earnings. The fiscal balance can still be negative. |
| Average tax rate (Figure A2) | 100 × taxes / (earnings + government transfers + private receipts) | Transfers enter only the denominator. The separate top 1% tax chart uses earnings alone. |

Private receipts, such as child support or help from a charity, count as household income but not as government benefits. Suppose a household earns $40,000 and pays $5,000 in taxes. It receives $3,000 in government benefits and $2,000 in private support, so it ends up with $40,000, exactly what it earned. Its fiscal balance is still −$2,000, and its net tax rate is 5%.

We do not deduct private payments from the households that make them, which means the same dollars can appear in both the payer's income and the recipient's receipts. Do not interpret the sum as newly created national income. The fiscal balance has a limit of its own: it does not measure the value of all public services.

## Reproduce the results

Run everything from the project root on macOS or Linux. A local launcher handles both TAXSIM scripts (TAXSIM is the NBER's tax calculator) and the poverty calculation, then puts the three finished CSVs in `output/`. You do not need an SSH connection, and there are no files to copy by hand.

### Standard layout

Keep all 23 analysis scripts and the launcher, `run_taxsim_local.py`, directly in `src/`. Put the medical workbook there too if you want that comparison. The launcher finds the project from its own location, so `data/` and `output/` belong beside `src/`, not inside it.

```text
tax-transfer-inequality/
  requirements.txt
  notebooks/                        Jupyter notebooks and run order
  tools/py_to_nb.py                 rebuilds the notebooks from the scripts
  src/                              23 analysis scripts plus the launcher
    run_taxsim_local.py             local TAXSIM launcher
    tax_shares_and_rates.py         Appendix D charts and tax shares
    dbpis-for-17-broad-categories.xlsx   optional medical comparison
  data/raw/
    cps_00015.csv
    cps_taxsim_1980_1992.csv
    cps_poverty_1980_2023.csv.gz
    cps_oct/cps_oct_ipums.csv.gz
    ...                             agency files listed below
  output/                           generated files
```

If you use `Raw-Inputs.zip`, unpack it at the project root and merge its `data/raw/` folders with yours. The four [IPUMS CPS](https://cps.ipums.org/) extracts are not included and must be supplied separately. These are Current Population Survey records, and the variables to request are listed near the end of this file. Do not unpack the CBO researchers' ZIP or the SCF ZIPs. Keep them alongside the required CBO CSVs.

### Jupyter notebooks

If you prefer Jupyter, run the `pip install` line from the block below once, then follow the numbered notebooks 01 through 21 in order (skip 04a, 04b and 04c) instead of the other commands. The notebooks are built from the scripts, so make your edits in the scripts. Then run `python3 tools/py_to_nb.py` from the project root to rebuild the matching notebooks. Anything you changed in those notebooks directly will be overwritten.

### Run all 23 analysis scripts

The 21 commands below run 20 analysis scripts directly and call the launcher once. The launcher runs the other three. Keep the order shown: Table A5, for instance, needs the CSV from Table A4. The sequence stops at the first error.

```bash
(
  set -e
  mkdir -p output
  python3 -m pip install -r requirements.txt
  export DATA_ROOT="$PWD/data/raw"
  export OUTPUT_DIR="$PWD/output"

  # Prices and main panels
  python3 src/cpi_bias_adjusted_dbpi.py
  python3 src/build_earned_income_panel.py
  python3 src/transfer_distribution_panel.py
  python3 src/run_taxsim_local.py
  python3 src/tax_distribution_panel.py
  python3 src/income_after_taxes_transfers_panel.py
  python3 src/top_percentile_taxes_transfers_panel.py

  # Tables, figures and supplementary outputs
  python3 src/sensitivity_table.py
  python3 src/report_figures.py
  python3 src/fig_inflation_and_poverty.py
  python3 src/income_visualizations.py
  python3 src/charts_5_6_ultra_top.py
  python3 src/per_person_figures.py
  python3 src/top1_share_comparison.py
  python3 src/inequality_decomposition.py
  python3 src/appendix_group_tables.py
  python3 src/appendix_table_A5_size_adjusted.py
  python3 src/tax_rate_and_gini_figures.py
  python3 src/group_summary_table.py
  python3 src/top1_effective_tax_rate.py
  python3 src/tax_shares_and_rates.py
)
```

### Appendix D: tax shares and average rates

The last command, `python3 src/tax_shares_and_rates.py`, produces Figures D1–D3. It reads `output/top_percentile_taxes_transfers_panel.csv` and saves the charts and four CSVs in `output/`: `tax_shares_by_quintile.csv`, `tax_shares_inside_top_quintile.csv`, `tax_mix_and_effective_rates.csv` and `tax_share_basis_check.csv`.

### Local TAXSIM and poverty

The command `python3 src/run_taxsim_local.py` runs the three scripts below in order, so do not run them again separately. The last one needs `transfer_distribution_panel.csv` and `cpi_adjusted_dbpi_1979_2022.csv` from the earlier steps.

| Script | File written to `output/` | Used by |
|---|---|---|
| `state_income_tax_taxsim.py` | `state_income_tax_shares_taxsim.csv` | Tax distribution, combined income, top groups and their tables and figures |
| `taxsim_poverty_taxes.py` | `taxsim_poverty_taxes_1979_1990.csv` | The poverty script |
| `poverty_after_taxes_transfers.py` | `poverty_rates.csv` | Figure 3 |

Before replacing any CSV, the launcher checks the annual state shares, return IDs, missing taxes and poverty coverage. It reads the CPI and transfer panels without changing them. To refresh the two tax files and leave the poverty rates unchanged, add `--taxes-only`.

Keep `output/taxsim_poverty_taxes_1979_1990.csv` private. It contains one record per tax return. Leave it, `output/taxsim_warnings.txt` and the entire `output/backups/` folder out of public archives and off GitHub. The launcher creates these local files as needed. The state shares and poverty rates are aggregates.

The first run uses `curl` to download the [taxsim.app](https://taxsim.app/) [JavaScript loader](https://taxsim.app/taxsim.js) and [WebAssembly calculator](https://taxsim.app/taxsim.wasm) dated `250113`. We check both SHA-256 hashes and cache the files locally. [MiniRacer](https://pypi.org/project/mini-racer/0.14.1/) then runs the calculator inside Python, so no CPS records are uploaded. Results from this [WebAssembly implementation](https://github.com/tmm1/taxsim.js) can differ from those of the older [NBER TAXSIM](https://taxsim.nber.org/taxsim35/) service, which the original scripts contact by default if you run them on their own.

When the launcher finishes, review `output/taxsim_warnings.txt`. Labels `d1` through `d6` count diagnostic messages, not failed returns. In our reference run, both tax scripts flagged two returns for their dependent counts. The calculator returned taxes for both. We did not cap dependents or substitute saved amounts.

### Inflation and poverty

The CPI script downloads its data from [FRED](https://fred.stlouisfed.org/) and joins two price indexes. It uses the PCE price index through 1999 and chained CPI-U from 2000 on, with PCE rescaled so that the two have the same annual average in 2000. An alternative scenario subtracts 0.60 percentage points from annual log growth in 1980–1999 and 0.37 in 2000–2022. These are assumptions, not measured annual errors. The [BEA comparison](https://www.bea.gov/help/faq/555) explains why the PCE–CPI gap is not purely substitution bias.

If the optional [BLS workbook](https://www.bls.gov/pir/diseasehome.htm) is present, the same script also draws a medical price comparison, `cpi_medical.png`. We rebase 2000–2018 and 2019–2022 separately because diagnosis coding changed. The [BLS technical guide](https://www.bls.gov/pir/disease/technical-documentation_2024.pdf) describes the three-year lag in the utilization data and why the index does not measure changes in treatment outcomes. Without the workbook the main CPI series still runs, though an old medical PNG may remain in the folder.

The poverty script estimates the share of people, not households, whose family income falls below the threshold for their family. To decide who belongs to which family, it combines [family type](https://cps.ipums.org/cps-action/variables/FTYPE) and [family number](https://cps.ipums.org/cps-action/variables/FAMID) within each household. Related subfamilies are pooled and unrelated units stay separate. Taxes come from TAXSIM through 1990 and from CPS tax fields starting in 1991. None of this feeds the quintile income panel, which is calculated separately.

Income year 1999 needs a correction. Some members of the primary family and its related subfamilies have the same family income as the householder but a different threshold. For those in the poverty universe, we use the householder's threshold if it is valid. The script stops if any family income or threshold conflicts remain that year, and it leaves `OFFPOV` unchanged. See [IPUMS OFFCUTOFF](https://cps.ipums.org/cps-action/variables/OFFCUTOFF) and the [1999 Census thresholds](https://www2.census.gov/programs-surveys/cps/tables/time-series/historical-poverty-thresholds/thresh99.xlsx).

The finished `poverty_rates.csv` holds official and post-transfer rates, alternative thresholds and a comparison excluding health benefits. Figure 3 reads it together with the CPI file and displays the Supplemental Poverty Measure when available. It does not apply the price adjustment a second time.

## Panel methods and outputs

The raw-data inventory uses the step numbers below to show which script reads each file. They are not the running order, which is in the command block above.

### 0. `state_income_tax_taxsim.py`

Output: `output/state_income_tax_shares_taxsim.csv`

The CPS has no state income tax estimates before income year 1991, so this script calculates its own. It builds tax returns from CPS households, runs each one through TAXSIM with that year's state law and adds up the tax by quintile.

- Married couples file jointly. A person under 19 is a dependent if they live with a parent aged 15 or older and have neither a spouse nor a child of their own in the household. Dependents with their own income also file a return.
- TAXSIM gets zeros for capital gains and itemized deductions, because the CPS has neither.
- Step 3 starts from the 1991 shares based on CPS `STATETAX`. For each earlier year it adds the percentage-point difference between that year's TAXSIM share and the 1991 TAXSIM share. Negative results are set to zero and the five shares are rescaled to 100%.

### 1. `build_earned_income_panel.py`

Output: `output/earned_income_panel.csv`

Earned income combines two sources. Wages, self-employment and farm income, interest, dividends and rent come from the CPS. Employer benefits, pension and other market income and realized capital gains come from CBO Table 5.

We use reported CPS wages without scaling them to a national total. They are pay before deductions, so they already include employees' retirement contributions and we do not add CBO's figure for those.

Households are ranked by income divided by the square root of their own household size. Each quintile therefore represents approximately 20% of people, not households. (Table A5 uses a group-level approximation instead.) CBO includes realized capital gains when it ranks households. The CPS does not ask about them, so we add CBO's capital gains after the ranking.

Two survey changes need handling:

- For 2014, only the redesigned 3/8 CPS sample is kept (`HFLAG == 1`).
- From the 2019 survey on, IPUMS `INCRETIR` no longer includes pensions and annuities. The ranking rebuilds retirement income from `INCPEN1`, `INCPEN2`, `INCRANN`, `INCRET1` and `INCRET2`.

### 2. `transfer_distribution_panel.py`

Output: `output/transfer_distribution_panel.csv`

We start with national totals and divide each one among the quintiles. BEA NIPA Table 3.12 supplies the total for every program BEA counts as a social benefit. Other sources fill in what BEA leaves out:

- rental and public housing aid, internet discounts, flood insurance net cost (OMB)
- school, child care and summer meals, and donated food (USDA)
- Lifeline (USAC)
- FEMA home repair grants (OpenFEMA)
- public transit and Amtrak operating losses (BEA Tables 3.8 and 3.17)
- 2021 rent and mortgage relief (BEA Table 5.11)
- net cost of state and local government hospitals (Census State and Local Government Finances)
- state and local funding of public colleges, without research and medical schools (SHEEO)
- the subsidy value of federal loans: student loans, USDA home loans, SBA disaster home loans, and FHA, VA and USDA mortgage guarantees (OMB Federal Credit Supplement)

Appendix B of the paper checks the panel against the Congressional Research Service's list of federal low-income programs ([R46986](https://www.congress.gov/crs_external_products/R/PDF/R46986/R46986.3.pdf), FY2008–2020). Table B1 shows where each program is counted or why it is not.

Most programs are split across quintiles using CBO Tables 5 and 6. The exceptions rely on the Survey of Consumer Finances (loans, FEMA, flood insurance), the Consumer Expenditure Survey (transit) or the CPS October School Enrollment Supplement (public colleges). Household counts come from CBO Table 1.

A few programs need extra treatment:

- Social Security is split into retirement (OASI) and disability (DI) using the SSA trust fund reports. CBO gives only the sum by quintile, so every quintile gets the same OASI/DI mix.
- Medicare is net of the premiums enrollees pay, taken from the Medicare Trustees.
- Medicaid is split into federal and state parts with OMB outlays for Medicaid and CHIP grants (075-0512, 075-0515). The federal part counts in `total_fed`. The state part appears in `total_govt` only.
- State workers' compensation and temporary disability (BEA line 28) are split like social insurance, the same as federal workers' compensation.
- Refundable credits (EITC, child tax credit) are counted once, as lower income taxes, not as transfers.

The script also writes `credit_subsidy.csv`, `student_loan_subsidy.csv` and `supplementary_transfer_totals.csv`.

### 3. `tax_distribution_panel.py`

Output: `output/tax_distribution_panel.csv`

CBO Table 7 supplies federal income, payroll, corporate and excise taxes. OMB totals cover customs, estate and gift taxes, and other social insurance taxes. We split estate and gift taxes using shares from Treasury's Office of Tax Analysis.

Both federal and state corporate income taxes are assigned the way CBO does it, with 75% on owners of capital and 25% on workers.

State and local taxes start from Census totals. How each is split depends on what the surveys can show:

- Sales and other taxes follow consumer spending shares (BLS Consumer Expenditure Survey, or CEX).
- Income tax follows CPS `STATETAX` for income years 1991–2003 and `STATAXAC`, which is after state credits, for 2004–2022. For 1979–1990 we use the TAXSIM estimates from step 0, tied to the CPS in 1991.
- Property tax on homes takes its total from BEA and follows CPS `PROPTAX` for income years 1991–2017. For 2018–2022 the shares move with average property tax by income fifth in the CEX, tied to the CPS in 2017. The 1991 shares are held for 1979–1990.
- Property tax on businesses, farms and rental housing is Census property tax minus BEA's tax on owner-occupied homes. Each quintile pays according to its share of capital income (CBO Table 5). None falls on wages, as in Piketty-Saez-Zucman and Auten-Splinter.

### 4. `income_after_taxes_transfers_panel.py`

Output: `output/income_after_taxes_transfers_panel.csv`

This script combines steps 1–3. It also adds the corporate tax and business property tax to earned income, so that the same dollars appear in income and in taxes.

Private transfers enter here too, in two parts. The first is what CPS households report receiving: child support, alimony, help from outside the household and other income. The second is an estimate of charitable support, equal to 30.6% of Giving USA giving after subtracting gifts to foundations. We allocate it by each quintile's share of households whose householder is poor.

The 30.6% comes from an [Indiana University study, Table 26](https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content), which measures household giving in 2005. Applying that share to all donors in every year is an assumption, and the underlying category includes some international aid.

Besides household totals, the output reports income per person (divided by CBO's average household size for the quintile) and size-adjusted income (divided by the square root of that size).

### 5. `top_percentile_taxes_transfers_panel.py`

Output: `output/top_percentile_taxes_transfers_panel.csv`

One average for the top fifth hides how much incomes differ inside it, so this script divides it further. It uses three kinds of groups:

- CBO household groups inside the top 20%: the 81–90th, 91–95th and 96–99th percentiles, and the top 1%.
- IRS groups of tax returns: the top 0.1%, 0.01% and 0.001% (2001–2022).
- The 400 highest-income returns (IRS, 1992–2014, estimated after 2014).

For the IRS groups and the Top 400, earned income starts from adjusted gross income (AGI). We add federal and state corporate taxes, business property tax and the employer's share of payroll tax. We then subtract the unemployment benefits and taxable Social Security already in AGI, since full benefits are counted as transfers. The taxable part of Social Security is taken as 85%, or 50% in 1992–1993.

IRS data give federal income tax directly, but most other taxes have to be estimated:

- Payroll tax applies the Social Security cap once per return that reports wages. Before 2014, a group's wages are the actual wages of the group inside it (starting from the Top 400) plus the rest of the group at the 2014 wage share of that same band.
- Corporate tax uses the top 1%'s own capital/labor split (CBO Table 5). The capital part scales with non-wage income and the labor part with wages.
- Business property tax follows CBO capital income inside the top 20%. For the IRS groups it scales with non-wage income.
- Estate tax for the three IRS percentile groups is passed down from the next broader group. Each gets its share of that group's estate tax according to Piketty, Saez and Zucman (PSZ): the ratio of the two groups' PSZ estate tax rates x the smaller group's share of the larger one's income, on PSZ's income including pure capital gains. The Top 400 use a ratio of tax rates instead, because PSZ do not publish their income.
- Other state and local taxes follow the rates in ITEP's Who Pays? 7th edition by income group. Above the top 1%, state income tax and the remaining state and local taxes keep the top 1%'s rate. Sales tax and property tax on homes are adjusted with PSZ's rates.

Private transfers are simply the top-20% amount for every top group. As a final check, no group may pay more in total than the broader group it sits inside, for any single tax or for all taxes combined. There are no exceptions.

### 6. `sensitivity_table.py`

Output: `output/sensitivity_table.csv`, `output/sensitivity_table_top_groups.csv`

How much do the results depend on our choices? The first file recalculates the top/bottom ratio after taxes and transfers in 1979 and 2022 under each of these changes:

- income size-adjusted, then per person
- Medicaid counted at 50% and 20% of its cost
- no Medicaid or Medicare

It also gives a 95% range for CPS sampling error, from 300 independent draws per year. The range for the change uses percentiles of draw-by-draw differences.

The second file covers the top groups. It replaces only the ITEP rates, preserving the panel's tax bases and adjustments. The historical Top 400 range is a stress test, not a new estimate.

## Figures and tables

| Script | Makes | In the paper |
|---|---|---|
| `report_figures.py` | top/bottom ratio; 2022 government transfers minus taxes, excluding private receipts | Figures 1, 2 |
| `cpi_bias_adjusted_dbpi.py` | `cpi_adjusted_dbpi_1979_2022.csv`, price index chart | Input to Figure 3 |
| `fig_inflation_and_poverty.py` | inflation scenarios and poverty rates from `poverty_rates.csv` | Figure 3 |
| `income_visualizations.py` | real earned income, real income after taxes and transfers, net tax rate (taxes less government transfers divided by earnings), by quintile | Figures 4, 5, 6 |
| `charts_5_6_ultra_top.py` | real income per household through the top 1%, then per return; Top 400 estimated after 2014 | Figure 7 |
| `per_person_figures.py` | ratio measured three ways; real income per person | Figures 8, 9 |
| `sensitivity_table.py` | sensitivity to health coverage values, household size, sampling and tax assumptions | Tables 1, 2 |
| `top1_share_comparison.py` | top 1% share using eight nonoverlapping household groups, next to CBO, Piketty–Saez–Zucman and Auten–Splinter | Figure 10, Table 3 |
| `inequality_decomposition.py` | Shapley contributions from earnings, transfers, taxes and household composition | Table 4 |
| `appendix_group_tables.py` | income, transfers and taxes by group (student loans included once in Other federal), 1979 and 2022 | Tables A1–A4 |
| `appendix_table_A5_size_adjusted.py` | Table A4 size-adjusted (group mean ÷ √ mean household size); top 1% size is approximate | Table A5 |
| `tax_rate_and_gini_figures.py` | eight-group Gini; tax rate by household or return | Figures A1, A2 |
| `src/tax_shares_and_rates.py` | shares of income and taxes, average tax rates and the top fifth’s share over time | Figures D1–D3 |
| `group_summary_table.py` | 1979 and 2022 group averages and top-to-bottom ratios | Supplement |
| `top1_effective_tax_rate.py` | Total taxes and federal subtotal as shares of earnings; the subtotal includes state unemployment insurance deposits | Supplement |

Real-dollar charts are in 2022 dollars, using the alternative price scenario in `output/cpi_adjusted_dbpi_1979_2022.csv`.

---

## Raw data (`data/raw/`)

| Folder | File(s) | Used by | Source |
|---|---|---|---|
| (top level) | `cps_00015.csv` | 1, 3, 4, 6 | IPUMS CPS ASEC, survey years 1980–2023. Not in the repo: download it yourself (see below). |
| (top level) | `cps_taxsim_1980_1992.csv` | 0, poverty | IPUMS CPS ASEC, survey years 1980–1992. Not in the repo (see below). |
| (top level) | `cps_poverty_1980_2023.csv.gz` | poverty | IPUMS CPS ASEC, survey years 1980–2023, person records. Not in the repo (see below). |
| `cbo/` | `households_ranked_by_market_inc_table_01/03/05/06/07/12_*.csv` | 1–5, appendix tables | [CBO, The Distribution of Household Income, 2022](https://www.cbo.gov/publication/61911) (January 2026), Additional Data for Researchers |
| `cbo/` | `61911-additional-data-for-researchers.zip` | top 1% share (Table 10 is read from the zip) | same |
| `bea/` | `Table-1.xlsx` (NIPA Table 3.12) | 2 | BEA |
| `bea/` | `NipaDataQ_W027RC.csv` (rent and mortgage relief) | 2 | BEA |
| `bea/` | `NipaDataA_transit.csv` (transit and rail series from Tables 3.8, 3.13, 3.17) | 2 | BEA |
| `bea/` | `A2016C1A027NBEA.csv` (property tax on owner-occupied homes) | 3 | BEA via FRED |
| `bea/` | `NipaDataA_CON150.csv` | 3 | BEA |
| `bea/` | `PCEPI_annual.csv` | 1, 3, 5 | BEA PCE price index via FRED |
| `oasdi/` | `OASI_Trust_Fund_Cost_*.csv`, `DI_Trust_Fund_Cost_*.csv` | 2 | SSA |
| `meds/` | `Operations of the Hospital Insurance (HI) Trust Fund*.xlsx`, `...Part B Account*.xlsx`, `...Part D Account*.xlsx` | 2 | Medicare Trustees Report 2025, Expanded and Supplementary Tables |
| `omb/` | `outlays_fy2027.xlsx` | 2 | OMB Public Budget Database, FY2027 |
| `omb/` | `BUDGET-2027-FCS.xlsx` | 2 | OMB Federal Credit Supplement, FY2027 |
| `omb/` | `BUDGET-2027-DB-3.xlsx`, `BUDGET-2027-TAB-3-4.xlsx`, `BUDGET-2027-TAB-3-5.xlsx` | 3 | OMB Historical Tables 2.4 and 2.5, FY2027 |
| `dol/` | `job_corps_appropriations.csv` | 2 | Job Corps appropriations FY1985–2022 (DOL ETA history, CRS R43611, DOL budget justifications; source listed on each row) |
| `usda/` | `cncost.xlsx`, `ccsummar.xlsx`, `sfsummar.xlsx`, `fdfoodcosts-sum*.xlsx` | 2 | USDA FNS (school, child care and summer meals; food distribution) |
| `usac/` | `USAC_USF_Disbursements_1998_2022.xlsx` | 2 | USAC annual reports |
| `fema/` | `HousingAssistanceOwners*.csv`, `DisasterDeclarationsSummaries*.csv`, `NfipClaims_v3_selected_columns*.csv*` | 2 | [OpenFEMA](https://www.fema.gov/about/openfema/data-sets) |
| `sba/` | `*Disaster_Loan_Data_FY*.xlsx` or `sba_disaster_loan_data_fy*.xlsx` | 2 | [SBA Disaster Loan Data](https://data.sba.gov/dataset/disaster-loan-data) |
| `scf/` | `scfp1989excel.zip` … `scfp2022excel.zip` | 2 | [Federal Reserve, Survey of Consumer Finances](https://www.federalreserve.gov/econres/scfindex.htm), summary extract |
| `census_sl/` | `results.csv` | 2, 3 | Census State and Local Government Finances (Tax Policy Center query system) |
| `bls_ce/` | `cex_sales_tax_distribution_weights_detailed_COMPLETE.csv` | 3 | [BLS Consumer Expenditure Survey](https://www.bls.gov/cex/tables.htm), each quintile's share of spending, 1984–2022 (the `source` column names the table for each year). The CEX starts in 1984, so the 1979–1983 rows repeat 1984. |
| `bls_ce/` | `cex_property_tax_by_quintile_2017_2022.csv` | 3 | [BLS Consumer Expenditure Survey, Table 1101](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-income-quintiles-before-taxes-2022.xlsx) |
| `bls_ce/` | `cx_530311_intracity_transit_quintiles.csv` | 2 | [BLS CE time series](https://download.bls.gov/pub/time.series/cx/) |
| `sheeo/` | `SHEEO_SHEF_FY22_Report_Data.xlsx` | 2 | [SHEEO State Higher Education Finance](https://shef.sheeo.org/), Report Data FY1980–2022 |
| `cps_oct/` | `cps_oct_ipums.csv.gz` | 2 | IPUMS CPS October School Enrollment Supplement, 1994–2022. Not in the repo (see below). |
| `treasury_ota/` | `Authors_Compilation-treasury_estate_gift_shares.csv` | 3, 5 | Treasury Office of Tax Analysis distribution tables |
| `giving_USA/` | `giving_usa_recipients_1979_2022.csv` | 4 | Giving USA |
| `irs_soi/` | `22in41ts.xls`, `09in01etr.xls`, `*in03etr.xls`, `*in43ts.xls` | 5 | [IRS Statistics of Income](https://www.irs.gov/statistics/soi-tax-stats-individual-statistical-tables-by-tax-rate-and-income-percentile), Tables 4.1 and 4.3, and Table 1 for returns with positive AGI, 1986–2009 ([09in01etr.xls](https://www.irs.gov/pub/irs-soi/09in01etr.xls)) |
| `forbes-400-irs/` | `14intop400.pdf` | 5 (typed into the script) | [IRS, The 400 Individual Income Tax Returns Reporting the Largest Adjusted Gross Incomes](https://www.irs.gov/pub/irs-soi/14intop400.pdf); the figures are embedded in the script |
| `itep/` | `ITEP_WhoPays7_Data_Jan2024rev.xlsx` | 5 | [ITEP, Who Pays? 7th edition](https://itep.org/wp-content/uploads/ITEP-Who-Pays-7th-edition.pdf) |
| `psz/` | `PSZ2022AppendixTablesII(Distrib).xlsx` | 5 (sheet "taxrates"), top 1% share (sheet "TC1") | [Piketty, Saez and Zucman](https://gabriel-zucman.eu/usdina/), Tables II, February 2022 update |
| `auten_splinter/` | `AS2024_TableA1_top1.csv` | top 1% share | [Auten and Splinter (2024)](http://davidsplinter.com/AutenSplinter-Tax_Data_and_Inequality.pdf), Table A1 |
| `src/` | `dbpis-for-17-broad-categories.xlsx` | price index | [BLS Disease-Based Price Indexes](https://www.bls.gov/pir/disease/dbpis-for-17-broad-categories.xlsx) |

### CPS extract (IPUMS)

Register at [cps.ipums.org](https://cps.ipums.org). The main extract is ASEC only (the CPS's annual income supplement), in CSV format, saved as `data/raw/cps_00015.csv`. Request survey years 1980–2023, including both 2014 samples, with these variables:

`YEAR SERIAL RELATE ASECWTH ASECFLAG HFLAG INCWAGE INCBUS INCFARM INCDIVID INCINT INCRENT INCRETIR INCDRT INCCHILD INCASIST INCOTHER INCALIM INCALOTH OFFPOV FILESTAT STATETAX STATAXAC PROPTAX INCPEN1 INCPEN2 INCRANN INCRET1 INCRET2`

### TAXSIM extract (IPUMS)

A second ASEC-only CSV extract covers survey years 1980–1992 and is saved as `data/raw/cps_taxsim_1980_1992.csv`.

Keep exactly one file matching `cps_taxsim*.csv*` anywhere under `data/raw/`. It must be the full, uncompressed file with all 13 survey years, not a preview. Move truncated copies and compressed duplicates outside `data/raw/`. In our original downloads, `cps_00020.csv.gz` was the ASEC tax extract and `cps_00022.csv.gz` was the October education extract. IPUMS numbers vary by account, so verify years and columns before renaming.

For income years 1987–1990, the poverty TAXSIM script reads unemployment benefits (`INCUNEMP`) from this file if present. Otherwise it matches people to the poverty extract below by `YEAR`, `SERIAL` and `PERNUM`, which works only if the two extracts cover the same people. [IPUMS](https://cps.ipums.org/cps-action/variables/GOTUNEMP) does not separately identify benefit amounts in earlier years, so taxes may be understated then.

Variables:

`YEAR SERIAL PERNUM ASECWTH ASECFLAG STATEFIP AGE SPLOC MOMLOC POPLOC INCWAGE INCBUS INCFARM INCSS INCRETIR INCINT INCDIVID INCRENT INCDRT`

### Poverty extract (IPUMS)

A third ASEC-only CSV extract (person records), gzipped and saved as `data/raw/cps_poverty_1980_2023.csv.gz`. Request survey years 1980–2023, including both 2014 samples, with these variables:

`YEAR SERIAL ASECWTH ASECWT ASECFLAG HFLAG PERNUM RELATE AGE FAMSIZE FAMUNIT FTYPE FAMID OFFPOV OFFPOVUNIV OFFTOTVAL OFFCUTOFF INCSS INCSSI INCWELFR INCUNEMP STAMPVAL FRELUNCH HEATVAL PUBHOUS RENTSUB HIMCAIDLY HIMCARELY FEDTAX FEDTAXAC EITCRED ACTCCRD FICA STATETAX STATAXAC SPMPOV SPMWT`

### CPS October extract (IPUMS)

A fourth CSV extract, from the October basic monthly samples (not ASEC), gzipped and saved as `data/raw/cps_oct/cps_oct_ipums.csv.gz`. Request October 1994–2022 with these variables:

`YEAR WTFINL FAMINC EDGRADE EDPUPR EDSUPPWT`

IPUMS data cannot be reposted, so none of these files is in the repo.

---

## Main assumptions

- Medicare and Medicaid are counted at what the government spends. The sensitivity table shows the ratio with Medicaid at 50% and 20% of cost.
- Headline results are per household. Per-person and size-adjusted results are reported alongside.
- State income tax shares for 1979–1990 come from NBER TAXSIM, without capital gains or itemized deductions.
- Property tax shares before 1991 are held at their 1991 level. After 2017 they follow the Consumer Expenditure Survey, tied to the CPS in 2017.
- Sales and excise taxes are split by consumer spending, as CBO does for federal excise taxes.
- OMB, USDA and Census fiscal-year figures are used as calendar years.
- Inside the top 20%, the ITEP state and local tax rates reflect 2024 law and are used for every year.
- Top 400 estimates start in 2015. Earlier wage estimates use the nested-group calculation described in step 5.
- Pandemic loans and relief payments to nonprofits (2020–2022) are counted as transfers, as BEA counts them.

## Checks before using the results

Start with the row counts. Excluding headers, expect 220 rows in both the earned-income and tax panels, 264 in both the transfer and combined panels, 493 in the top-group panel and 44 in `poverty_rates.csv`. A correct count alone does not validate the inputs.

Then review the family mismatch warnings and the top-group reconciliation messages. The earnings comparison uses different sources for the top fifth and its parts, so the two will not match exactly. Do not add the overlapping IRS groups to the household totals.

Watch for stale files too. If a run stops, later files may still be from an earlier run.

Two errors have known causes. If `sl_business_property` is absent, check that the tax distribution script completed with `STATAXAC` before rerunning combined income. If an error points to `src/data/raw/`, use the standard layout rather than duplicating the raw files.

Some results are easy to overread. The eight-group Gini omits inequality within groups. Table 4 assigns changes across four inputs using all 24 orders, and its contributions are accounting results, not causal estimates. The sampling ranges in Table 1 do not include all sources of uncertainty.

---

## License

The MIT license covers the code and published aggregate outputs. Raw data keep each publisher's terms, and the CPS extracts require an IPUMS account.

## Citation

```
Poleshuk, Patrick. (2026). U.S. Household Income After Taxes and Transfers, 1979–2022.
https://github.com/Patrickkp1/tax-transfer-inequality
```

NBER TAXSIM: Feenberg, D., and E. Coutts. (1993). An Introduction to the TAXSIM Model. Journal of Policy Analysis and Management 12(1): 189–194.

IPUMS CPS: Flood, S., et al. (2024). IPUMS CPS: Version 12.0 [dataset]. Minneapolis, MN: IPUMS. https://doi.org/10.18128/D030.V12.0
