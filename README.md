# U.S. Household Income After Taxes and Transfers, 1979–2022

This project compares what U.S. households earn with what they have after taxes and transfers. It covers five income groups, divides the top fifth into four smaller household groups and reports separate estimates for high-income tax returns.

The companion paper is `Who Pays More Than They Get Back?`. The scripts produce data, tables and charts in `output/`. They do not edit the paper.

## What the measures mean

| Measure | Calculation | Interpretation |
|---|---|---|
| Household income after taxes and transfers | Earnings + government transfers + private receipts − taxes | Includes benefits in kind and gross private receipts. |
| Net fiscal balance (Figure 2) | Government transfers − taxes | Positive means the group received more from government than it paid. |
| Net tax rate | 100 × (taxes − government transfers) / earnings | Negative means government benefits exceeded taxes. |
| Final income as a percentage of earnings | 100 × final income / earnings | At 100%, final income equals earnings. The fiscal balance can still be negative. |
| Average tax rate (Figure A1) | 100 × taxes / (earnings + government transfers + private receipts) | Transfers enter only the denominator. The separate top 1% tax chart uses earnings alone. |

**Private receipts count as household income, not government benefits.** For example, a household that earns $40,000, pays $5,000 in taxes and receives $3,000 in government benefits and $2,000 in private support ends up with $40,000. Its fiscal balance is −$2,000 and its net tax rate is 5%.

We do not deduct private payments from the households that make them. The same dollars can appear in both the payer’s income and the recipient’s receipts. Do not interpret the sum as newly created national income or the fiscal balance as the value of all public services.

## Reproduce the results

**Run from the project root on macOS or Linux.** The local launcher runs both TAXSIM scripts and the poverty calculation. It puts the three finished CSVs in `output/` automatically. No SSH connection or manual file copying is needed.

### Standard layout

Place the 22 analysis scripts and `run_taxsim_local.py` directly in `src/`. The launcher locates the project from its own path. Keep `data/` and `output/` beside `src/`, not inside it.

```text
tax-transfer-inequality/
  requirements.txt
  src/                              9 pipeline scripts and 13 figure/table scripts
    run_taxsim_local.py             local TAXSIM launcher
    dbpis-for-17-broad-categories.xlsx   optional medical comparison
  Short-Writing-Sample/
    tax_shares_and_rates.py         optional writing sample charts
  data/raw/
    cps_00015.csv
    cps_taxsim_1980_1992.csv
    cps_poverty_1980_2023.csv.gz
    cps_oct/cps_oct_ipums.csv.gz
    ...                             agency files listed below
  output/                           generated files
```

If using `Raw-Inputs.zip`, unpack it at the project root and merge its `data/raw/` folders with yours. Supply the four [IPUMS CPS](https://cps.ipums.org/) extracts separately. Keep the CBO researchers’ ZIP and the SCF ZIPs intact alongside the required CBO CSVs.

### Run all 22 scripts

These 20 commands run all 22 analysis scripts because the launcher runs three of them. The sequence stops on error. Table A5 reads the CSV from Table A4, so run them in the order shown.

```bash
(
  set -e
  mkdir -p output
  python3 -m pip install -r requirements.txt mini-racer==0.14.1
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
)
```

### Optional writing sample charts

After the main run, use `python3 Short-Writing-Sample/tax_shares_and_rates.py` from the project root. This script reads `output/top_percentile_taxes_transfers_panel.csv` and saves its charts and tables in `output/`.

### Local TAXSIM and poverty

The command `python3 src/run_taxsim_local.py` runs these scripts in order. Do not run them again separately. The last script needs `transfer_distribution_panel.csv` and `cpi_adjusted_v3_dbpi_1979_2022.csv` from the earlier steps.

| Script | File written to `output/` | Used by |
|---|---|---|
| `state_income_tax_taxsim.py` | `state_income_tax_shares_taxsim.csv` | Tax distribution, combined income, top groups and their tables and figures |
| `taxsim_poverty_taxes.py` | `taxsim_poverty_taxes_1979_1990.csv` | The poverty script |
| `poverty_after_taxes_transfers.py` | `poverty_rates.csv` | Figure 3 |

The launcher checks annual state shares, return IDs, missing taxes and poverty coverage before replacing any CSV. Previous versions go to `output/backups/`. The CPI and transfer panels are inputs and are never replaced. To refresh only the two tax files, add `--taxes-only`. This leaves the poverty rates unchanged.

**Calculator version.** The first run uses `curl` to download the [taxsim.app](https://taxsim.app/) [JavaScript loader](https://taxsim.app/taxsim.js) and [WebAssembly calculator](https://taxsim.app/taxsim.wasm) dated `250113`. We check both SHA-256 hashes and cache the files locally. [MiniRacer](https://pypi.org/project/mini-racer/0.14.1/) runs the calculator inside Python. No CPS records are uploaded. This [WebAssembly implementation](https://github.com/tmm1/taxsim.js) can differ from the older [NBER TAXSIM](https://taxsim.nber.org/taxsim35/) service, which the original scripts contact by default if run separately.

**Warnings.** Review `output/taxsim_warnings.txt`. Labels `d1` through `d6` count diagnostic messages, not failed returns. In the reference run, both tax scripts reported “More than 25 dependents” for two Arizona returns with 18 and 17 dependents in 1983 and 1984, respectively. The calculator returned taxes for both. We did not cap dependents or substitute saved amounts.

### Script locations

Keep all 22 analysis scripts and the TAXSIM launcher directly in `src/`. The optional medical workbook belongs there too.

### Inflation and poverty

- **Prices.** The CPI script downloads data from [FRED](https://fred.stlouisfed.org/). It rescales PCE to equal chained CPI-U at their 2000 annual averages, uses PCE through 1999 and chained CPI-U from 2000 on. The alternative scenario subtracts 0.60 percentage points from annual log growth in 1980–1999 and 0.37 in 2000–2022. These are assumptions, not measured annual errors. The [BEA comparison](https://www.bea.gov/help/faq/555) explains why the PCE–CPI gap is not purely substitution bias.
- **Medical comparison.** The optional [BLS workbook](https://www.bls.gov/pir/diseasehome.htm) produces `cpi_medical_v3.png`. We rebase 2000–2018 and 2019–2022 separately because diagnosis coding changed. The [BLS technical guide](https://www.bls.gov/pir/disease/technical-documentation_2024.pdf) describes the three-year utilization lag and why the index does not measure changes in treatment outcomes. Without the workbook the main CPI series still runs and an old medical PNG may remain.
- **Poverty.** The poverty script estimates the share of people below their family threshold, not the share of households. It combines [family type](https://cps.ipums.org/cps-action/variables/FTYPE) and [family number](https://cps.ipums.org/cps-action/variables/FAMID) within households, pools related subfamilies and keeps unrelated units separate. It uses TAXSIM through 1990 and CPS tax fields from 1991. This calculation is separate from the quintile income panel.
- **1999 exception.** For income year 1999 only, members of the primary family and related subfamilies in the poverty universe with the same family income as the householder use the householder’s valid threshold if theirs differs. The script stops if any family income or threshold conflicts remain that year. It leaves `OFFPOV` unchanged. See [IPUMS OFFCUTOFF](https://cps.ipums.org/cps-action/variables/OFFCUTOFF) and the [1999 Census thresholds](https://www2.census.gov/programs-surveys/cps/tables/time-series/historical-poverty-thresholds/thresh99.xlsx).
- **Figure 3.** `poverty_rates.csv` includes official and post-transfer rates, alternative thresholds and a comparison excluding health benefits. Figure 3 reads the CPI and poverty CSVs and displays the Supplemental Poverty Measure when available. It does not apply the price adjustment a second time.

## Panel methods and outputs

The numbers below identify the scripts in the raw-data inventory. Use the command block above for execution order.

### 0. `state_income_tax_taxsim.py`

Output: `output/state_income_tax_shares_taxsim.csv`

- Builds tax returns from the CPS (married couples file jointly; children under 19 living with a parent are dependents, and dependents with their own income also file a dependent return), runs each through NBER TAXSIM 35 with that year's state law, and adds them up by quintile.
- The CPS has no capital gains or itemized deductions, so TAXSIM gets zeros for those.
- Step 3 uses the year-to-year change in these shares, tied to the CPS `STATETAX` shares in 1991.

### 1. `build_earned_income_panel.py`

Output: `output/earned_income_panel.csv`

- Earned income = wages, self-employment and farm income, interest, dividends and rent (CPS), plus employer benefits, pension and other market income and realized capital gains (CBO Table 5).
- We use reported CPS wages without scaling them to a national total.
- CBO ranks with realized capital gains included; the CPS doesn't ask about them, so CBO's capital gains are added after the ranking.
- We rank each household by its income divided by the square root of its own household size. Each quintile represents approximately 20% of people, not households. This differs from the group-level approximation in Table A5.
- For 2014, only the redesigned 3/8 CPS sample is kept (`HFLAG == 1`).
- From the 2019 survey on, IPUMS `INCRETIR` no longer includes pensions and annuities, so the ranking rebuilds retirement income from `INCPEN1`, `INCPEN2`, `INCRANN`, `INCRET1` and `INCRET2`.
- CBO's employee retirement contributions are not added: CPS wages are pay before deductions, so they already include them.

### 2. `transfer_distribution_panel.py`

Output: `output/transfer_distribution_panel.csv`

- National totals: BEA NIPA Table 3.12 for every program BEA counts as a social benefit.
- Program checklist: [`docs/crs_program_checklist.md`](docs/crs_program_checklist.md) checks every program on CRS's list of federal low-income programs ([R46986](https://www.congress.gov/crs_external_products/R/PDF/R46986/R46986.3.pdf), FY2008–2020) and shows where each one is counted, or why it is not.
- Other sources fill in what BEA leaves out:
  - rental and public housing aid, internet discounts, flood insurance net cost (OMB)
  - school, child care and summer meals, and donated food (USDA)
  - Lifeline (USAC)
  - FEMA home repair grants (OpenFEMA)
  - public transit and Amtrak operating losses (BEA Tables 3.8 and 3.17)
  - 2021 rent and mortgage relief (BEA Table 5.11)
  - net cost of state and local government hospitals (Census State and Local Government Finances)
  - state and local funding of public colleges, without research and medical schools (SHEEO)
  - the subsidy value of federal loans: student loans, USDA home loans, SBA disaster home loans, and FHA, VA and USDA mortgage guarantees (OMB Federal Credit Supplement)
- Social Security is split into retirement (OASI) and disability (DI) using the SSA trust fund reports. CBO gives only the sum by quintile, so every quintile gets the same OASI/DI mix.
- Medicaid is split into federal and state parts with OMB outlays for Medicaid and CHIP grants (075-0512, 075-0515); the federal part counts in `total_fed`, the state part in `total_govt` only.
- State workers' compensation and temporary disability (BEA line 28) are split like social insurance, the same as federal workers' compensation.
- Medicare is net of the premiums enrollees pay (Medicare Trustees).
- Each program is split across quintiles using CBO Tables 5 and 6, the Survey of Consumer Finances (loans, FEMA, flood insurance) the Consumer Expenditure Survey (transit) or the CPS October School Enrollment Supplement (public colleges). Household counts come from CBO Table 1.
- Refundable credits (EITC, child tax credit) are counted once, as lower income taxes, not as transfers.
- Also writes `credit_subsidy.csv`, `student_loan_subsidy.csv` and `v21_additions.csv`.

### 3. `tax_distribution_panel.py`

Output: `output/tax_distribution_panel.csv`

- **Federal income, payroll, corporate and excise taxes:** CBO Table 7.
- **Customs, estate and gift taxes, and other social insurance taxes:** OMB totals. Estate and gift taxes are split using Treasury's Office of Tax Analysis shares.
- **Corporate income tax:** federal and state, assigned the way CBO does it, with 75% on owners of capital and 25% on workers.
- **State and local taxes** (Census totals), split by:
  - sales and other taxes: consumer spending shares (BLS CEX)
  - income tax: CPS `STATETAX` (income years 1991–2003) and `STATAXAC`, after state credits (2004–2022); for 1979–1990, NBER TAXSIM (step 0), tied to the CPS in 1991
  - property tax on homes: CPS `PROPTAX` (income years 1991–2017), with the total from BEA; 2018–2022 follow average property tax by income fifth in the CEX, tied to the CPS in 2017; the 1991 shares are held for 1979–1990
  - property tax on businesses, farms and rental housing (Census property tax minus BEA's tax on owner-occupied homes): each quintile's share of capital income (CBO Table 5), none on wages, as in Piketty-Saez-Zucman and Auten-Splinter

### 4. `income_after_taxes_transfers_panel.py`

Output: `output/income_after_taxes_transfers_panel.csv`

- Combines steps 1–3 and adds the corporate tax and business property tax to earned income, so the same dollars appear in income and in taxes.
- **Private transfers** have two parts:
  - what CPS households report receiving: child support, alimony, help from outside the household, other income;
  - an estimate of charitable support: 30.6% of Giving USA giving after subtracting gifts to foundations. We allocate it by each quintile’s share of households whose householder is poor. The [Indiana University study, Table 26](https://archives.indianapolis.iu.edu/server/api/core/bitstreams/ce0a85d4-0af4-492c-824a-e2d7d3e51294/content) measures household giving in 2005. Applying that share to all donors in every year is an assumption, and the underlying category includes some international aid.
- **Per person.** Also reports income per person (divided by CBO's average household size for the quintile) and size-adjusted income (divided by the square root of that size).

### 5. `top_percentile_taxes_transfers_panel.py`

Output: `output/top_percentile_taxes_transfers_panel.csv`

- **Groups:**
  - CBO groups inside the top 20%: 81–90th, 91–95th and 96–99th percentiles, and the top 1%;
  - IRS groups: top 0.1%, 0.01% and 0.001% (2001–2022);
  - the 400 highest-income returns (IRS, 1992–2014; estimated after 2014).
- **Business property tax** inside the top 20% follows CBO capital income; for the IRS groups it scales with non-wage income.
- **Other state and local taxes** follow ITEP's Who Pays? 7th edition rates by income group. Above the top 1%, the top-1% rate is held.
- **Private transfers** are the top-20% amount for every top group.
- **Corporate tax** for the IRS groups uses the top 1%'s own capital/labor split (CBO Table 5): the capital part scales with non-wage income, the labor part with wages.
- **Estate tax** for the IRS groups is each group's PSZ share of the group just below it (PSZ estate tax rate x the group's share of its parent's income, both on PSZ's income including pure capital gains).
- **Payroll tax** for the IRS groups applies the Social Security cap per return that reports wages. Before 2014, each group's wages = the actual wages of the group inside it (starting from the top 400) + the rest of the group at the 2014 wage share of that same band.
- **Earned income** for the IRS groups is AGI minus the taxable Social Security (85%) and unemployment benefits already in it, since full benefits are counted as transfers.
- **Check:** no group pays more total tax than the group it sits inside (no exceptions).

### 6. `sensitivity_table.py`

Output: `output/sensitivity_table.csv`, `output/sensitivity_table_top_groups.csv`

- The top/bottom ratio after taxes and transfers in 1979 and 2022 under each change: size-adjusted; per person; Medicaid counted at 50% and 20% of its cost; no Medicaid or Medicare; and a 95% range for CPS sampling error (300 independent draws per year; the change uses percentiles of draw-by-draw differences).
- For the top groups: replace only ITEP rates, preserving the panel’s tax bases and adjustments. The historical Top 400 range is a stress test, not a new estimate.

## Figures and tables

| Script | Makes | In the paper |
|---|---|---|
| `report_figures.py` | top/bottom ratio; 2022 government transfers minus taxes, excluding private receipts | Figures 1, 2 |
| `cpi_bias_adjusted_dbpi.py` | `cpi_adjusted_v3_dbpi_1979_2022.csv`, price index chart | Input to Figure 3 |
| `fig_inflation_and_poverty.py` | inflation scenarios and poverty rates from `poverty_rates.csv` | Figure 3 |
| `income_visualizations.py` | real earned income, real income after taxes and transfers, net tax rate (taxes less government transfers divided by earnings), by quintile | Figures 4, 5, 6 |
| `charts_5_6_ultra_top.py` | real income per household through the top 1%, then per return; Top 400 estimated after 2014 | Figure 7 |
| `per_person_figures.py` | ratio measured three ways; real income per person | Figures 8, 9 |
| `top1_share_comparison.py` | top 1% share using eight nonoverlapping household groups, next to CBO, Piketty–Saez–Zucman and Auten–Splinter | Figure 10, Table 3 |
| `inequality_decomposition.py` | Shapley contributions from earnings, transfers, taxes and household composition | Table 4 |
| `appendix_group_tables.py` | income, transfers and taxes by group (student loans included once in Other federal), 1979 and 2022 | Tables A1–A4 |
| `appendix_table_A5_size_adjusted.py` | Table A4 size-adjusted (group mean ÷ √ mean household size); top 1% size is approximate | Table A5 |
| `tax_rate_and_gini_figures.py` | eight-group Gini; tax rate by household or return | Figures A1, A2 |
| `group_summary_table.py` | 1979 and 2022 group averages and top-to-bottom ratios | Supplement |
| `top1_effective_tax_rate.py` | Total taxes and federal subtotal as shares of earnings; the subtotal includes state unemployment insurance deposits | Supplement |

Real-dollar charts are in 2022 dollars, using the alternative price scenario in `output/cpi_adjusted_v3_dbpi_1979_2022.csv`.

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
| `psz/` | `PSZ2022AppendixTablesII(Distrib).xlsx` | 5 (sheets "taxrates" and "TB3"), top 1% share | [Piketty, Saez and Zucman](https://gabriel-zucman.eu/usdina/), Tables II, February 2022 update |
| `auten_splinter/` | `AS2024_TableA1_top1.csv` | top 1% share | [Auten and Splinter (2024)](http://davidsplinter.com/AutenSplinter-Tax_Data_and_Inequality.pdf), Table A1 |
| `src/` | `dbpis-for-17-broad-categories.xlsx` | price index | [BLS Disease-Based Price Indexes](https://www.bls.gov/pir/disease/dbpis-for-17-broad-categories.xlsx) |

### CPS extract (IPUMS)

Register at [cps.ipums.org](https://cps.ipums.org). The extract is ASEC only, in CSV format, saved as `data/raw/cps_00015.csv`.

- **Samples:** survey years 1980–2023, including both 2014 samples.
- **Variables:**

`YEAR SERIAL RELATE ASECWTH ASECFLAG HFLAG INCWAGE INCBUS INCFARM INCDIVID INCINT INCRENT INCRETIR INCDRT INCCHILD INCASIST INCOTHER INCALIM INCALOTH OFFPOV FILESTAT STATETAX STATAXAC PROPTAX INCPEN1 INCPEN2 INCRANN INCRET1 INCRET2`

### TAXSIM extract (IPUMS)

A second ASEC-only CSV extract, saved as `data/raw/cps_taxsim_1980_1992.csv`.

Keep exactly one file matching `cps_taxsim*.csv*` anywhere under `data/raw/`. Use the full, uncompressed file with all 13 survey years, not a preview. Move truncated copies and compressed duplicates outside `data/raw/`. In the original downloads, `cps_00020.csv.gz` was the ASEC tax extract and `cps_00022.csv.gz` was the October education extract. IPUMS numbers vary by account, so verify years and columns before renaming.

For income years 1987–1990, the poverty TAXSIM script reads `INCUNEMP` from this file if present. Otherwise it matches people to the poverty extract below by `YEAR`, `SERIAL` and `PERNUM`. The two extracts must cover the same people. [IPUMS](https://cps.ipums.org/cps-action/variables/GOTUNEMP) does not separately identify benefit amounts in earlier years, so taxes may be understated then.

- **Samples:** survey years 1980–1992.
- **Variables:**

`YEAR SERIAL PERNUM ASECWTH ASECFLAG STATEFIP AGE SPLOC MOMLOC POPLOC INCWAGE INCBUS INCFARM INCSS INCRETIR INCINT INCDIVID INCRENT INCDRT`

### Poverty extract (IPUMS)

A third ASEC-only CSV extract (person records), gzipped and saved as `data/raw/cps_poverty_1980_2023.csv.gz`.

- **Samples:** survey years 1980–2023, including both 2014 samples.
- **Variables:**

`YEAR SERIAL ASECWTH ASECWT ASECFLAG HFLAG PERNUM RELATE AGE FAMSIZE FAMUNIT FTYPE FAMID OFFPOV OFFPOVUNIV OFFTOTVAL OFFCUTOFF INCSS INCSSI INCWELFR INCUNEMP STAMPVAL FRELUNCH HEATVAL PUBHOUS RENTSUB HIMCAIDLY HIMCARELY FEDTAX FEDTAXAC EITCRED ACTCCRD FICA STATETAX STATAXAC SPMPOV SPMWT`

### CPS October extract (IPUMS)

A fourth CSV extract, from the October basic monthly samples (not ASEC), gzipped and saved as `data/raw/cps_oct/cps_oct_ipums.csv.gz`.

- **Samples:** October 1994–2022.
- **Variables:**

`YEAR WTFINL FAMINC EDGRADE EDPUPR EDSUPPWT`

IPUMS data cannot be reposted, so none of these files is in the repo.

---

## Main assumptions

- Medicare and Medicaid are counted at what the government spends. The sensitivity table shows the ratio with Medicaid at 50% and 20% of cost.
- Headline results are per household. Per-person and size-adjusted results are reported alongside.
- State income tax shares for 1979–1990 come from NBER TAXSIM, without capital gains or itemized deductions. Property tax shares before 1991 are held at their 1991 level. Property tax shares after 2017 follow the Consumer Expenditure Survey, tied to the CPS in 2017.
- Sales and excise taxes are split by consumer spending, as CBO does for federal excise taxes.
- OMB, USDA and Census fiscal-year figures are used as calendar years.
- Inside the top 20%, the ITEP state and local tax rates reflect 2024 law and are used for every year.
- Top 400 estimates start in 2015. Earlier wage estimates use the nested-group calculation described in step 5. Do not add overlapping IRS groups to the household totals.
- Pandemic loans and relief payments to nonprofits (2020–2022) are counted as transfers, as BEA counts them.

## Checks before using the results

- **Coverage:** Expect 220 rows in both the earned-income and tax panels, 264 in both the transfer and combined panels, 493 in the top-group panel and 44 in `poverty_rates.csv`, excluding headers. A row count alone does not validate the inputs.
- **Consistency:** Review family mismatch warnings and top-group reconciliation messages. The earnings comparison uses different sources for the top fifth and its parts. It is not an exact accounting identity.
- **Interpretation:** The eight-group Gini omits inequality within groups. Table 4 assigns changes across four inputs using all 24 orders. The contributions are accounting results, not causal estimates. The sampling ranges in Table 1 do not include all sources of uncertainty.
- **Stale files:** The transfer script writes `v21_additions.csv`, not `v15_additions.csv` or `v16_additions.csv`. The current CPI script still writes filenames containing `v3`. If a run stops, later files may still be from an earlier run.
- **Dependency errors:** If `sl_business_property` is absent, check that the tax distribution script completed with `STATAXAC` before rerunning combined income. If an error points to `src/data/raw/`, use the standard layout rather than duplicating the raw files.

---

## License

MIT for the code and the files in `output/`. Raw data keep each publisher's terms; the CPS extract requires an IPUMS account.

## Citation

```
Poleshuk, Patrick. (2026). U.S. Household Income After Taxes and Transfers, 1979–2022.
https://github.com/Patrickkp1/tax-transfer-inequality
```

NBER TAXSIM: Feenberg, D., and E. Coutts. (1993). An Introduction to the TAXSIM Model. Journal of Policy Analysis and Management 12(1): 189–194.

IPUMS CPS: Flood, S., et al. (2024). IPUMS CPS: Version 12.0 [dataset]. Minneapolis, MN: IPUMS. https://doi.org/10.18128/D030.V12.0
