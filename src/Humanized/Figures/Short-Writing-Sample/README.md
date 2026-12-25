# Who bears federal, state and local taxes?

I use one saved U.S. household panel to estimate each income group’s share of taxes, the composition of the tax bill and average tax rates. The two 2022 charts appear as Figures 2 and 3 in the writing sample. The full paper includes both charts and a 1979–2022 comparison in Appendix D.

## Run the figures

From the extracted folder, run:

```bash
python -m pip install -r requirements.txt
python src/tax_shares_and_rates_v1.py
```

The only input is the included `output/top_percentile_taxes_transfers_panel.csv`. The script writes its results alongside the input without changing it. It needs no microdata, internet connection or new TAXSIM run. If the libraries are already installed, skip the first command.

To add the figures to the [research project](https://github.com/Patrickkp1/tax-transfer-inequality), copy just the Python file into `src/`. It finds the nearest existing panel in `output/`. Set `OUTPUT_DIR` to point to a different folder if needed. After a panel update, run the script against the updated CSV rather than copying the archived input over it.

## Read the figures

- **Shares of income and taxes:** Each of the first three bars divides one national total among the five quintiles. The enlarged strip represents the top fifth alone. Its widths show how that fifth’s taxes split among four groups; the printed percentages retain the national denominator. The top 1% bore 25.20% of all taxes, equivalent to 38.96% of the top fifth’s taxes.
- **Tax mix and rates:** A slice is a tax category’s share of all taxes. A table cell is that category’s tax divided by the quintile’s own income before tax, including government and private transfers. I calculate the top rate minus the bottom rate in percentage points before rounding. A positive difference does not require a steady rise across all five groups. The payroll and social insurance rate peaks in the fourth quintile, while the sales tax rate peaks in the second.
- **Top-fifth shares over time:** Each line divides the top fifth’s liability by the corresponding total across all eight groups. The federal individual income tax share can exceed 100% when the other four quintiles together have negative liability after refundable credits. This occurred in 2020 and 2021.

Each chart is available in PNG and SVG. The two PNGs ending in `_panel` use the writing sample’s own headings and notes. Use the full-size charts if sharing them outside the paper.

## Weights and definitions

The groups follow the household ranking used in the paper. A quintile contains roughly one-fifth of people, not one-fifth of households. I multiply each per-household dollar amount by the group’s reported household count before calculating shares or rates. The groups are the bottom four quintiles, percentiles 81–90, 91–95, 96–99 and the top 1%. I exclude the overlapping parent top quintile and all IRS return groups. I do not add `fed_other` a second time: its components already enter the tax mix.

I estimate the taxes households bear, including indirect taxes assigned under the paper’s incidence assumptions. These totals are not a separate measure of cash remitted directly by households or an official reconciliation of government receipts. The all-tax series combines the federal and state/local subtotals in the saved panel. The federal subtotal includes state unemployment insurance deposits. The business property category includes rental housing and farms; the other property category covers owner-occupied homes.

The income used here is the paper’s broad earnings measure, not wages alone. The second bar adds government and private transfers. Total taxes are after refundable credits but before subtracting government transfers. For **net taxes** I subtract government transfers only. The resulting shares are signed. For example, in 2022 the lowest fifth accounted for −57.00% and the highest for 151.55% of aggregate net taxes. They are in the CSV rather than a pie or a 100% stacked bar.

### Why the top row differs from the sum of its parts

The separate top quintile uses CPS-based earnings. Its subgroups start from CBO market incomes. The household counts and allocated tax totals also differ, so the two approaches do not reconcile exactly. I use eight groups throughout the three figures, as in `top1_share_comparison_v5.py`. I do not rescale the subgroup estimates.

| U.S. households, 2022 | Eight groups in these figures | Five original quintiles |
|:--|--:|--:|
| Top-fifth households | 24.8 million | 24.9 million |
| Mean earned income, top fifth | $424,201 | $386,121 |
| Tax total across all groups | $6.395 trillion | $6.447 trillion |
| Top fifth’s share of all taxes | 64.68% | 64.97% |
| Average tax rate, top fifth | 37.78% | 41.71% |

### How to read the history

The state and local totals and the weights used to allocate them are separate inputs. For 1979–1990 the state income tax weights use changes from the saved [NBER TAXSIM](https://taxsim.nber.org/taxsim35/) shares anchored to the 1991 CPS shares. The CPS allocation uses liabilities before credits in 1991–2003 and after credits from 2004 onward. The break in the two affected lines marks this change, not missing years.

The panel holds home property tax weights at their 1991 distribution before 1991 and links later changes in [Consumer Expenditure Survey](https://www.bls.gov/cex/tables.htm) shares to the 2017 CPS distribution after 2017. Sales and residual state and local tax weights use 1984 spending shares in 1979–1983. Within the top fifth, schedules from [ITEP’s seventh edition of Who Pays?](https://itep.org/wp-content/uploads/ITEP-Who-Pays-7th-edition.pdf) guide the split of four state and local taxes in each year. They are not tax schedules observed separately for every historical year.

## Data files

| File in output/ | Contents |
|:--|:--|
| `top_percentile_taxes_transfers_panel.csv` | Unmodified saved input. The four smaller IRS groups are not used. |
| `tax_shares_by_quintile.csv` | Five groups per year. Aggregate current dollars, national income and tax shares, signed net shares, all-tax rates and the state/local share of each group’s own bill. |
| `tax_shares_inside_top_quintile.csv` | Four subgroups per year. National shares plus `within_top_fifth_tax_share_pct`, which uses only top-fifth taxes as its denominator. |
| `tax_mix_and_effective_rates.csv` | Nine tax categories per year. Source columns, total dollars, composition, quintile rates and top-minus-bottom gaps. |
| `tax_share_basis_check.csv` | The eight-group and five-group results side by side for every year. |

Fields ending in `_pct` are percentages, not fractions. Fields ending in `_pp` are percentage points. A group’s state/local share of its own bill can fall outside 0–100% if its federal or combined liability is negative. Signed shares should not be read as a fraction of households paying tax.

The script checks the component sums, income identity, household weights, shares and rates each year. The original allocation rules are in `tax_distribution_panel_v16.py` and `top_percentile_taxes_transfers_panel_v26.py`. Underlying sources include the [CBO market-income tables](https://www.cbo.gov/publication/61911), [IPUMS CPS](https://doi.org/10.18128/D030.V12.0) and [state and local finance data](https://state-local-finance-data.taxpolicycenter.org/). The paper’s Sections 3.1, 3.3 and 3.5 and Tables A3, A4 and A7 describe the inputs.

The supplied figures use Lato. Matplotlib falls back to DejaVu Sans if Lato is unavailable. The included input has SHA-256 digest `4a9ddd2fcc2a810d7f3ad446bc5868676abcfabc0f08b7e7ee760c8295630056`.
