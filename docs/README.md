# U.S. Household Income, Taxes, and Transfers — A Distributional Panel, 1979-2022

This project builds a long-format distributional accounting panel covering
earned income, government transfers, private transfers, and the full tax
burden (federal + state & local) for U.S. households by income quintile from
1979 through 2022. Upper-tail groups (the 81-90, 91-95, 96-99 sub-groups, the
Top 1%, the Top 0.1%, 0.01%, 0.001%, and the Forbes 400) are included where
data permit.

## Why this project exists

The U.S. Census Bureau's official income-inequality measure counts only
"money income" — wages, salaries, and a handful of cash transfers (Social
Security, SSI, public assistance, unemployment insurance). It excludes:

* **Two-thirds of all federal transfer payments**, including Medicare,
  Medicaid, SNAP, housing assistance, the EITC, and the refundable Child
  Tax Credit. None of these flow through household checking accounts in
  the way the 1947-vintage Census definition required.
* **All federal, state, and local taxes paid.** A household earning $200K
  and a household earning $30K both contribute their gross figure to the
  Census ranking, even though the higher-income household typically loses
  ~33% of pretax income to taxes and the lower-income household ~7%.

The mismatch grew dramatically over the period this panel covers. In 1947,
government transfers were 2.5% of personal income and Census counted >90% of
them. By 1979, transfers had risen to 11.8% and Census counted less than
half. By 2017, transfers were 18.2% of personal income and Census counted
roughly one-third. The taxes-paid omission has the opposite tilt at the top
of the distribution: post-1979 the federal tax code became substantially more
progressive, so the gap between Census's pretax inequality measure and a
post-fisc inequality measure has widened systematically over time.

The seven Python scripts in this repository are an attempt to close that
measurement gap end-to-end — supplementing the underlying CPS ASEC microdata
with national control totals from the CBO, BEA NIPA, IRS Statistics of
Income, OMB Historical Tables, BLS CEX, SSA, and Giving USA so that every
dollar of income, transfer, and tax has a place in the panel.

The framing draws on Phil Gramm, Robert Ekelund, and John Early's
*The Myth of American Inequality* (Rowman & Littlefield, 2022), which argues
that the official Census measure is the wrong measure for distributional
analysis. This project replicates that argument's data architecture
end-to-end from public sources rather than relying on the book's
intermediate appendices.

---

## Repository structure

```
tax-transfer-inequality/
│
├── src/
│   ├── build_earned_income_panel.py            # Stage 1 - earned income
│   ├── transfer_distribution_panel.py          # Stage 2 - government transfers
│   ├── tax_distribution_panel.py               # Stage 3 - tax distribution
│   ├── income_after_taxes_transfers_panel.py   # Stage 4 - assembly (IBT/IAT)
│   ├── top_percentile_taxes_transfers_panel.py # Stage 5 - ultra-top groups
│   ├── income_visualizations.py                # Charts 1-4 (quintile-level)
│   └── charts_5_6_ultra_top.py                 # Charts 5-6 (top-of-distribution)
│
├── data/raw/
│   ├── cbo/                  CBO distributional supplemental tables 01-12
│   ├── irs_soi/              IRS SOI Tables 4.1 and 3 / 4.3 (2014-2022)
│   ├── omb/                  OMB Historical Tables 2.1, 2.4, 2.5
│   ├── bea/                  BEA NIPA Table 3.12
│   ├── bls_ce/               BLS CEX expenditure-share file
│   ├── census_sl/            TPC/Census State & Local Government Finance
│   ├── ssa/                  OASI / DI Trust Fund cost series
│   ├── usda/                 NSLP, WIC outlay tables
│   ├── giving_USA/           Giving USA recipient totals 1979-2022 (CSV)
│   └── ahs/, itep/, psz/     Auxiliary references
│
└── output/
    ├── earned_income_panel.csv
    ├── transfer_distribution_panel.csv
    ├── tax_distribution_panel.csv
    ├── income_after_taxes_transfers_panel.csv
    ├── top_percentile_taxes_transfers_panel.csv
    ├── cpi_adjusted_v3_dbpi_1979_2022.csv
    └── fig_*.png   (7 generated charts)
```

Each panel-builder script discovers `data/raw/` automatically by walking up
from its own location. Override either the input or output folder via the
`DATA_ROOT` and `OUTPUT_DIR` environment variables.

---

## Pipeline

```
                               ┌── CPS ASEC microdata (IPUMS)
                               ├── CBO Tables 03/05/06
                               ├── BLS ECEC benefit rates (inline)
                               └── True CPI deflator (Early & Furth 2021)
                                          │
                                          ▼
                            build_earned_income_panel.py
                                          │
                                          ▼
                              earned_income_panel.csv
                                          │
                               ┌──────────┘
                               │
       CPS ASEC ───────────────┤
       CBO T03/T05/T06 ────────┤
       SSA OASI/DI cost ───────┤  ──►  transfer_distribution_panel.py
       NHE Medicare ───────────┤              │
       BEA NIPA 3.12 ──────────┤              ▼
       OMB Function 604 ───────┤   transfer_distribution_panel.csv
       USDA NSLP/WIC ──────────┘              │
                                              │
       CPS ASEC (homeowner/wage) ──┐          │
       CBO T01/T07/T12 ────────────┤          │
       OMB Tables 2.1/2.4/2.5 ─────┤  ──►  tax_distribution_panel.py
       TPC/Census S&L Finance ─────┤             │
       BLS CEX panel ──────────────┘             ▼
                                       tax_distribution_panel.csv
                                              │
   earned_income_panel.csv ──────────┐        │
   transfer_distribution_panel.csv ──┤        │
   tax_distribution_panel.csv ───────┤  ──►  income_after_taxes_transfers_panel.py
   CPS ASEC (private transfers) ─────┤             │
   Giving USA recipient CSV ─────────┘             ▼
                                  income_after_taxes_transfers_panel.csv
                                              │
   CBO T01/T03/T05/T07 ───────────┐            │
   IRS T41TS (22in41ts.xls) ──────┤            │
   IRS Top 400 (Pub. 14intop400) ─┤            │
   IRS Table 3 / 4.3 (2014-2022) ─┤  ──►  top_percentile_taxes_transfers_panel.py
   TPC/Census S&L Finance ────────┤             │
   BLS CEX panel ─────────────────┤             ▼
   CPS ASEC ──────────────────────┘  top_percentile_taxes_transfers_panel.csv
```

---

## Script descriptions

### Stage 1 — `build_earned_income_panel.py` → `earned_income_panel.csv`

Per-household earned income by quintile, 1979-2022.
Earned income = wages + employer benefits (ECEC-imputed) + business income +
financial income. Households are ranked annually by total earned income using
CPS survey weights.

* Employer benefits are imputed from year-specific BLS ECEC benefit rates.
* A `news labor correction` adjustment is added to the lower quintiles to
  account for in-kind compensation not captured in CPS income data,
  consistent with the non-cash benefits literature (Meyer & Sullivan 2012).
* "Prime work-age" = age 18-65, not a full-time student, not retired.

### Stage 2 — `transfer_distribution_panel.py` → `transfer_distribution_panel.csv`

Government transfer payments by quintile, 1979-2022. Covers OASI, SSDI,
Medicare (net of beneficiary-paid Part B/D premiums and out-of-pocket cost
sharing), Medicaid + CHIP, SNAP, all other federal transfers (UI, TANF, SSI,
EITC, housing, etc.), and state & local safety-net programs.

National program totals come from administrative sources (SSA Trustees, NHE,
BEA NIPA Table 3.12, OMB Historical Tables, USDA). Quintile distribution
weights come from CBO Tables 5 and 6, except OASI which is re-ranked by
earned income from a CPS extract when available.

### Stage 3 — `tax_distribution_panel.py` → `tax_distribution_panel.csv`

Full household tax burden (federal + state & local) by quintile, 1979-2022.

**Federal taxes** — personal income, payroll (OASDI + Medicare HI), excise,
estate/gift, customs, FUTA, railroad retirement, and other retirement —
come from CBO Tables 07 and 12 plus OMB Historical Tables. Corporate income
tax is excluded as it is not a direct household payment.

**State & local taxes** — distributed from TPC/Census national totals using
three keys:
* Sales and motor-vehicle/other → year-specific BLS CEX expenditure shares
* Property taxes → CPS homeownership × household income proxy
* State income taxes → CPS wage income (INCWAGE) shares

### Stage 4 — `income_after_taxes_transfers_panel.py` → `income_after_taxes_transfers_panel.csv`

Assembly script. Joins the three upstream panels and adds **private transfers**
to compute Income Before Taxes (IBT) and Income After Taxes (IAT).

Private transfers are estimated from three components, each distributed
across quintiles using empirically grounded weights:

| Component | Source | Distribution weights |
|---|---|---|
| Child support + alimony | CPS: INCCHILD, INCALIM, INCALOTH | Census Child Support Supplement 2018 |
| Informal cash assistance | CPS: INCASIST, INCOTHER | Karen (2023), LIS WP No. 851, normalized odds ratios |
| Household-directed charitable giving | `data/raw/giving_USA/giving_usa_recipients_*.csv` | Feeding America client distribution + CBO means-tested transfer data |

The Giving USA component is read from a CSV (`giving_usa_recipients_1979_2022.csv`)
with one row per year covering ten recipient categories. Each category is
multiplied by a household-directed fraction representing the share of those
donations that actually flows to households as a transfer:

| Category | HH-directed fraction | Rationale |
|---|---|---|
| Religion | 5% | Food pantries, emergency cash from congregations |
| Education | 5% | Scholarships and direct student aid |
| Human Services | 50% | Feeding America, food banks, emergency cash |
| Foundations | 0% | Pass-through vehicles; inclusion would double-count |
| Health | 8% | Hospital charity care, patient assistance programs |
| Public-Society Benefit | 5% | Community development, some direct aid |
| International Affairs | 25% | GiveDirectly, UNICEF, food/medicine transfers |
| Arts / Culture | 0% | Institutional; does not reach individual households |
| Environment / Animals | 0% | Institutional |
| Individuals | 100% | By definition — direct gifts to individuals |

The quintile distribution of the household-directed total follows Feeding
America's published client income distribution, weighted by the CBO
means-tested transfer shares.

### Stage 5 — `top_percentile_taxes_transfers_panel.py` → `top_percentile_taxes_transfers_panel.csv`

Extends the framework to ultra-high-income groups beyond the top quintile:
the 81-90, 91-95, 96-99, and Top 1% sub-groups (from CBO), plus Top 0.1%,
0.01%, and 0.001% (from IRS T41TS), and the Forbes 400 (from IRS Top 400
publications, 1992-2014, with T41TS-based estimates for 2015-2022).

* IRS Table 3 / 4.3 income-composition files (`*in03etr*.xls` for 2014-2018,
  `*in43ts*.xls` for 2019-2022) feed labor / capital / pass-through splits.
* State & local taxes for ultra-top groups are scaled from the top-quintile
  burden using income-elasticity proxies (sqrt for property taxes, etc.).
* Private transfers for sub-groups inside the Top 20 are estimated by
  scaling the Top quintile per-HH value with a square-root income-elasticity
  decay; these should be read as upper bounds (actual ultra-top receipts
  likely closer to zero).

### Visualization — `income_visualizations.py` and `charts_5_6_ultra_top.py`

Two scripts that read the panels and produce seven figures, all written to
`output/`:

* `fig_real_earned_income_by_quintile.png`
* `fig_real_income_after_taxes_transfers_by_quintile.png`
* `fig_effective_tax_rate_by_quintile.png`
* `fig_iat_pct_of_earned_by_quintile.png`
* `fig_cumulative_income_growth_nominal_vs_real.png`
* `fig_real_earned_income_top_groups.png`
* `fig_real_income_after_taxes_transfers_top_groups.png`

---

## Output panels

| File | Rows | Description |
|---|---|---|
| `earned_income_panel.csv` | 220 (5 × 44) | Earned income components by quintile |
| `transfer_distribution_panel.csv` | 220 | Government transfers by quintile |
| `tax_distribution_panel.csv` | 220 | Full federal + S&L tax burden by quintile |
| `income_after_taxes_transfers_panel.csv` | 264 (6 × 44) | IBT / IAT assembly with private transfers |
| `top_percentile_taxes_transfers_panel.csv` | ~493 | Ultra-top distributional accounting |

---

## Headline findings

(All figures from the panels; see `output/`)

* **Earned income at the bottom shrank in real terms.** Real earned income
  for the bottom quintile fell 48% between 1979 and 2022 (Early & Furth True
  CPI). For the top quintile it rose 108%.
* **After taxes and transfers, every quintile gained.** Real income after
  taxes and transfers rose 129% for the bottom quintile, 200% for the
  middle, and 349% for the top quintile.
* **The before / after gap matters quantitatively.** The top-to-bottom
  earned-income ratio in 2022 is 95.7×. The top-to-bottom IAT ratio is 4.4×.
  In 1979, those two ratios were 23.9× and 2.3× respectively. The fiscal
  system is doing increasing redistributive work.
* **Effective tax rates differ sharply across quintiles in 2022.** The
  bottom quintile has a signed effective rate of -1341% of earned income
  (transfers far exceed taxes paid). The middle is roughly fiscally neutral
  at -2%. The Top 1% pays +32%; the Top 0.001% pays +28%.
* **The very top is taxed at a slightly lower effective rate than the rest
  of the top quintile,** consistent with the larger capital-gains share of
  AGI at higher percentiles (preferential rates) and the cap on payroll
  taxes.

---

## Execution order

```bash
# Stage 1 — earned income
python src/build_earned_income_panel.py

# Stage 2 — government transfers
python src/transfer_distribution_panel.py

# Stage 3 — tax distribution
python src/tax_distribution_panel.py

# Stage 4 — full assembly (IBT / IAT)
python src/income_after_taxes_transfers_panel.py

# Stage 5 — ultra-top groups
python src/top_percentile_taxes_transfers_panel.py

# Charts
python src/income_visualizations.py
python src/charts_5_6_ultra_top.py
```

Stages 1-4 must run in order. Stage 5 requires Stages 1-4 complete.

---

## Data dependencies

### CPS ASEC microdata (IPUMS)

| File | Source | Used by |
|---|---|---|
| `cps_00015.csv` | [IPUMS CPS](https://cps.ipums.org), survey years 1980-2023 | All panel-builders |

Required IPUMS variables: YEAR, SERIAL, ASECWTH, ASECFLAG, RELATE, AGE,
EMPSTAT, SCHLCOLL, WKSWORK1, UHRSWORKLY, UHRSWORK1, HOURWAGE, PAIDHOUR,
INCWAGE, INCBUS, INCFARM, INCDIVID, INCINT, INCRENT, INCRETIR, HHINCOME,
OWNERSHP, INCCHILD, INCASIST, INCOTHER, INCALIM, INCALOTH.

### CBO distributional supplemental data

Downloaded from [cbo.gov/publication/59509](https://www.cbo.gov/publication/59509).
Place in `data/raw/cbo/`.

| Pattern | Table | Content |
|---|---|---|
| `*table_01*` | T01 | Household counts by group |
| `*table_03*` | T03 | Market income + government transfers per HH |
| `*table_05*` | T05 | Income composition (wages, capital gains, dividends) |
| `*table_06*` | T06 | Means-tested transfer detail |
| `*table_07*` | T07 | Federal taxes per HH by component |
| `*table_12*` | T12 | Federal tax quintile shares |

### IRS Statistics of Income

Place in `data/raw/irs_soi/`.

| File | Content | Used by |
|---|---|---|
| `22in41ts.xls` | IRS SOI Table 4.1 Time Series, 2001-2022 | Stage 5 |
| `YYin03etr.xls` (2014-2018) | IRS SOI Table 3 — income composition by AGI percentile | Stage 5 |
| `YYin43ts.xls` (2019-2022) | Same table, renumbered to 4.3 by IRS in 2019 | Stage 5 |

IRS Top 400 data (1992-2014) is hard-coded in
`top_percentile_taxes_transfers_panel.py` from IRS Pub. 14intop400-3.pdf,
Table 1.

### OMB Budget Historical Tables

Downloaded from [whitehouse.gov/omb/budget/historical-tables](https://www.whitehouse.gov/omb/budget/historical-tables/).
Place in `data/raw/omb/`.

| Table | Content |
|---|---|
| 2.1 | Receipts by source (FY 1940-2022) |
| 2.4 | Social insurance & excise breakdown |
| 2.5 | Other receipts (estate / gift, customs) |

### BEA NIPA

Place in `data/raw/bea/`.

| Table | Content |
|---|---|
| NIPA 3.12 | Government social benefits to persons |

### TPC / Census State & Local Government Finance

| File | Source | Content |
|---|---|---|
| `results.csv` | Tax Policy Center / U.S. Census Bureau | Annual S&L tax totals by category, 1979-2022 |

Place in `data/raw/census_sl/`.

### BLS Consumer Expenditure Survey

| File | Content |
|---|---|
| `cex_sales_tax_distribution_weights_detailed_COMPLETE.csv` | Quintile expenditure shares 1984-2022; 1979-1983 use 1984 proxy |

Place in `data/raw/bls_ce/`.

### Giving USA recipient totals

| File | Content |
|---|---|
| `giving_usa_recipients_1979_2022.csv` | One row per year, columns by recipient category |

Place in `data/raw/giving_USA/`.

The CSV is independently sourced and verified against the *Giving USA 2014
Data Tables PDF* (1979-2013) and annual report releases (2014-2022).

### Other

| Data | Location | Source |
|---|---|---|
| OASI / DI Trust Fund cost series | `data/raw/ssa/` | SSA Annual Statistical Supplement |
| NHE Medicare aggregates | `data/raw/cms/` | CMS National Health Expenditures |
| OMB Function 604 housing outlays | `data/raw/omb/` | OMB Budget Appendix |
| USDA NSLP / WIC outlays | `data/raw/usda/` | USDA Food and Nutrition Service |
| True CPI index | `output/cpi_adjusted_v3_dbpi_1979_2022.csv` | Early & Furth (2021) |

### Hard-coded reference data (no external file required)

| Data | Hard-coded in | Source |
|---|---|---|
| BLS ECEC benefit rates, 1979-2022 | `build_earned_income_panel.py` | BLS ECEC Survey |
| SS OASDI wage base by year | `top_percentile_taxes_transfers_panel.py` | SSA |
| IRS Top 400 income + tax data, 1992-2014 | `top_percentile_taxes_transfers_panel.py` | IRS Pub. 14intop400-3.pdf |
| Medicare Part B/D premium offsets | `transfer_distribution_panel.py` | CMS Trustees Reports |
| Medicare beneficiary cost-sharing offsets | `transfer_distribution_panel.py` | MedPAC Payment Basics |
| Private transfer distribution weights | `income_after_taxes_transfers_panel.py` | Census CSS 2018; Karen (2023); Feeding America |

---

## Dependencies

```
pandas >= 1.5
numpy >= 1.23
openpyxl       # for reading OMB and IRS Excel files
plotly         # for charts (kaleido for PNG export)
```

Install:
```bash
pip install pandas numpy openpyxl plotly kaleido
```

---

## References

* Gramm, P., Ekelund, R., & Early, J. (2022). *The Myth of American
  Inequality: How Government Biases Policy Debate.* Rowman & Littlefield.
* CBO (2023). *The Distribution of Household Income, 1979-2020.*
  Supplemental data tables.
* IRS Statistics of Income Division. *Individual Income Tax Returns,
  Table 4.1 Time Series* (`22in41ts.xls`), 2001-2022.
* IRS SOI. *Top 400 Individual Income Tax Returns* (Pub. 14intop400-3.pdf),
  1992-2014.
* OMB. *Budget of the U.S. Government, Historical Tables* (FY2022 edition).
* BLS. *Consumer Expenditure Survey*, Tables 55 / 1101, 1984-2022.
* BLS. *Employer Costs for Employee Compensation (ECEC)*, 1979-2022.
* U.S. Census Bureau / IPUMS. *CPS ASEC*, survey years 1980-2023.
* Tax Policy Center / U.S. Census Bureau. *State & Local Government
  Finance*, 1979-2022.
* SSA. *Annual Statistical Supplement*, OASI and DI Trust Fund Cost Series,
  1957-2024.
* Giving USA Foundation. *Giving USA Annual Reports*, 1979-2022;
  *Giving USA 2014 Data Tables PDF.*
* Karen, R. (2023). "The Distribution of Private Transfers." *LIS Working
  Paper Series*, No. 851.
* Meyer, B. & Sullivan, J. (2012). "Identifying the Disadvantaged."
  *Journal of Economic Perspectives*, 26(3).
* Early, D. & Furth, S. (2021). "A Better Price Index." Mercatus Center.
* Yagan, D. (2023). "What is the Average Federal Individual Income Tax Rate
  on the Wealthiest Americans?" *Oxford Review of Economic Policy*, 39(3).
