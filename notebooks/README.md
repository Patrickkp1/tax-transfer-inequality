# Tax and transfer notebooks

These notebooks contain the same code as the project's Python scripts, split into cells so you can follow one step at a time. Set up the data and Python packages first, as described in the [project README](../README.md). Then install JupyterLab with `python3 -m pip install jupyterlab` and start it from the project root with `python3 -m jupyterlab`. Use a local kernel. Restart it before each notebook and run from the first cell.

Run 01 through 20 once, in order. Notebook 04 also runs the three helper scripts (two tax calculations and the poverty analysis), so do not run those separately. Notebook 21 is optional. Figures and tables go to `output/`.

Keep the CPS extracts and any results for individual records private, and clear notebook outputs before sharing.

To change the code, edit the Python scripts and run `python3 tools/py_to_nb.py`. It replaces the generated notebooks and this page. It never deletes other files, so move obsolete notebooks out of this folder first.

## Run order

- [01 · cpi_bias_adjusted_dbpi](01_cpi_bias_adjusted_dbpi.ipynb) ([script](../src/cpi_bias_adjusted_dbpi.py))
- [02 · build_earned_income_panel](02_build_earned_income_panel.ipynb) ([script](../src/build_earned_income_panel.py))
- [03 · transfer_distribution_panel](03_transfer_distribution_panel.ipynb) ([script](../src/transfer_distribution_panel.py))
- [04 · run_taxsim_local](04_run_taxsim_local.ipynb) ([script](../src/run_taxsim_local.py))
- [05 · tax_distribution_panel](05_tax_distribution_panel.ipynb) ([script](../src/tax_distribution_panel.py))
- [06 · income_after_taxes_transfers_panel](06_income_after_taxes_transfers_panel.ipynb) ([script](../src/income_after_taxes_transfers_panel.py))
- [07 · top_percentile_taxes_transfers_panel](07_top_percentile_taxes_transfers_panel.ipynb) ([script](../src/top_percentile_taxes_transfers_panel.py))
- [08 · sensitivity_table](08_sensitivity_table.ipynb) ([script](../src/sensitivity_table.py))
- [09 · report_figures](09_report_figures.ipynb) ([script](../src/report_figures.py))
- [10 · fig_inflation_and_poverty](10_fig_inflation_and_poverty.ipynb) ([script](../src/fig_inflation_and_poverty.py))
- [11 · income_visualizations](11_income_visualizations.ipynb) ([script](../src/income_visualizations.py))
- [12 · charts_5_6_ultra_top](12_charts_5_6_ultra_top.ipynb) ([script](../src/charts_5_6_ultra_top.py))
- [13 · per_person_figures](13_per_person_figures.ipynb) ([script](../src/per_person_figures.py))
- [14 · top1_share_comparison](14_top1_share_comparison.ipynb) ([script](../src/top1_share_comparison.py))
- [15 · inequality_decomposition](15_inequality_decomposition.ipynb) ([script](../src/inequality_decomposition.py))
- [16 · appendix_group_tables](16_appendix_group_tables.ipynb) ([script](../src/appendix_group_tables.py))
- [17 · appendix_table_A5_size_adjusted](17_appendix_table_A5_size_adjusted.ipynb) ([script](../src/appendix_table_A5_size_adjusted.py))
- [18 · tax_rate_and_gini_figures](18_tax_rate_and_gini_figures.ipynb) ([script](../src/tax_rate_and_gini_figures.py))
- [19 · group_summary_table](19_group_summary_table.ipynb) ([script](../src/group_summary_table.py))
- [20 · top1_effective_tax_rate](20_top1_effective_tax_rate.ipynb) ([script](../src/top1_effective_tax_rate.py))
- [21 · tax_shares_and_rates](21_tax_shares_and_rates.ipynb) ([script](../Short-Writing-Sample/tax_shares_and_rates.py))

## Reference only: called by notebook 04

- [04a · state_income_tax_taxsim](04a_state_income_tax_taxsim.ipynb) ([script](../src/state_income_tax_taxsim.py))
- [04b · taxsim_poverty_taxes](04b_taxsim_poverty_taxes.ipynb) ([script](../src/taxsim_poverty_taxes.py))
- [04c · poverty_after_taxes_transfers](04c_poverty_after_taxes_transfers.ipynb) ([script](../src/poverty_after_taxes_transfers.py))
