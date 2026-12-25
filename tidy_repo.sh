#!/bin/bash
# Run once from the repo folder (the one that holds src/ and data/):
#     bash tidy_repo.sh
# Moves old script versions into src/archive/. Nothing is deleted.
set -e
[ -d src ] || { echo "Run this from the repo folder (no src/ here)."; exit 1; }
mkdir -p src/archive
for f in \
  build_earned_income_panel.py build_earned_income_panel_v2.py build_earned_income_panel_v3.py build_earned_income_panel_v4.py \
  transfer_distribution_panel.py transfer_distribution_panel_v2.py transfer_distribution_panel_v3.py transfer_distribution_panel_v4.py \
  transfer_distribution_panel_v5.py transfer_distribution_panel_v6.py transfer_distribution_panel_v7.py transfer_distribution_panel_v8.py \
  transfer_distribution_panel_v9.py transfer_distribution_panel_v10.py transfer_distribution_panel_v11.py transfer_distribution_panel_v12.py \
  transfer_distribution_panel_v13.py transfer_distribution_panel_v14.py transfer_distribution_panel_v15.py \
  tax_distribution_panel.py tax_distribution_panel_v2.py tax_distribution_panel_v3.py tax_distribution_panel_v4.py tax_distribution_panel_v5.py \
  tax_distribution_panel_v6.py tax_distribution_panel_v7.py tax_distribution_panel_v8.py \
  income_after_taxes_transfers_panel.py income_after_taxes_transfers_panel_v2.py income_after_taxes_transfers_panel_v3.py \
  income_after_taxes_transfers_panel_v4.py income_after_taxes_transfers_panel_v5.py income_after_taxes_transfers_panel_v6.py \
  top_percentile_taxes_transfers_panel.py top_percentile_taxes_transfers_panel_v2.py top_percentile_taxes_transfers_panel_v3.py \
  top_percentile_taxes_transfers_panel_v4.py top_percentile_taxes_transfers_panel_v5.py top_percentile_taxes_transfers_panel_v6.py \
  top_percentile_taxes_transfers_panel_v7.py top_percentile_taxes_transfers_panel_v8.py \
  income_visualizations.py charts_5_6_ultra_top.py charts_5_6_ultra_top_v2.py \
  report_figures.py report_figures_v2.py report_figures_v3.py \
  appendix_group_tables.py appendix_group_tables_v2.py tax_rate_and_gini_figures.py \
  top1_share_comparison.py top1_share_comparison_v2.py top1_share_comparison_v3.py \
  cpi_bias_adjusted_v3_dbpi.py
do
  if [ -f "src/$f" ]; then mv "src/$f" src/archive/; echo "moved $f"; fi
done
echo "Done. Current scripts left in src/:"; ls src | grep '\.py$'
