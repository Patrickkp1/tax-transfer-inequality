"""Turn the project's Python scripts into Jupyter notebooks.

Each script becomes one notebook, and the project README lists them in
running order.  Nothing is calculated here.  We only copy source code, so
the notebooks start with no results in them.

From the project root, run:  python3 tools/py_to_nb.py
"""

import ast
import json
from pathlib import Path

# Find the project from this file's location, so it works on any computer.
root = Path(__file__).resolve().parents[1]
folder = root / "notebooks"
folder.mkdir(exist_ok=True)

# The order matches the commands in the project README.  The three helpers are
# listed separately because run_taxsim_local runs them itself, in this order.
# If a script is added to src/ or removed, we stop until the lists are updated.
main = """
cpi_bias_adjusted_dbpi build_earned_income_panel transfer_distribution_panel
run_taxsim_local tax_distribution_panel income_after_taxes_transfers_panel
top_percentile_taxes_transfers_panel sensitivity_table report_figures
fig_inflation_and_poverty income_visualizations charts_5_6_ultra_top
per_person_figures top1_share_comparison inequality_decomposition
appendix_group_tables appendix_table_A5_size_adjusted tax_rate_and_gini_figures
group_summary_table top1_effective_tax_rate tax_shares_and_rates
""".split()
helpers = ["state_income_tax_taxsim", "taxsim_poverty_taxes", "poverty_after_taxes_transfers"]
scripts = sorted(p.stem for p in (root / "src").glob("*.py"))
if sorted(main + helpers) != scripts:
    raise ValueError("Check the run order against src/: " + str(set(main + helpers) ^ set(scripts)))

# A cell holds source text and nothing else.  Leaving out results and run
# history keeps private CPS records and local paths out of the notebooks.
def cell(kind, text):
    item = {"cell_type": kind, "metadata": {}, "source": text.splitlines(True)}
    if kind == "code":
        item.update(outputs=[], execution_count=None)
    return item


# Long scripts are easier to follow in pieces.  We start a new cell after about
# 65 lines, but only where a statement ends, so a loop or function is never cut
# in half.
def chunks(source):
    lines = source.splitlines(True)
    start = 0
    for statement in ast.parse(source).body:
        end = statement.end_lineno
        if end - start >= 65:
            yield "".join(lines[start:end])
            start = end
    if start < len(lines):
        yield "".join(lines[start:])


guide = """# Tax and transfer notebooks

These notebooks contain the same code as the project's Python scripts, split into cells so you can follow one step at a time. Set up the data and Python packages first, as described in the [project README](../README.md). Then install JupyterLab with `python3 -m pip install jupyterlab` and start it from the project root with `python3 -m jupyterlab`. Use a local kernel. Restart it before each notebook and run from the first cell.

Run 01 through 21 in order. Notebook 04 runs the two tax calculations and the poverty analysis, so skip the three reference notebooks labeled 04a, 04b and 04c. Notebook 21 uses the panel from 07 to produce Figures D1–D3 and four CSVs for Appendix D. Figures and tables go to `output/`.

Keep the CPS extracts, `output/taxsim_poverty_taxes_1979_1990.csv`, `output/taxsim_warnings.txt` and `output/backups/` on your own computer. Clear notebook outputs before sharing.

To change the code, edit the Python scripts and run `python3 tools/py_to_nb.py`. It replaces the generated notebooks and this page. It never deletes other files, so move obsolete notebooks out of this folder first.

## Run order

"""
for number, name in enumerate(main + helpers, 1):
    path = f"src/{name}.py"
    source = (root / path).read_text(encoding="utf-8")
    label = f"{number:02d}" if name not in helpers else f"04{chr(97 + helpers.index(name))}"
    filename = f"{label}_{name}.ipynb"
    if name == helpers[0]:
        guide += "\n## Reference only: called by notebook 04\n\n"
    guide += f"- [{label} · {name}]({filename}) ([script](../{path}))\n"
    intro = f"# {label} · {name.replace('_', ' ')}\n\n[Python source](../{path}) · [Run order](../README.md#jupyter-notebooks)"
    if name in helpers:
        intro += "\n\nThis one is for reading only. Run notebook 04 instead, which supplies the tax calculator and input files."
    elif name == "run_taxsim_local":
        intro += "\n\nThis notebook runs both tax calculations and the poverty analysis on your own computer. The launcher's source code is shown after the cell that starts it."
    else:
        intro += "\n\nRun the cells in order in a fresh kernel."
    cells = [cell("markdown", intro)]
    if name not in helpers:
        setup = f'''# Find the project folder and set the paths the script expects.
import os
from pathlib import Path

for project in [Path.cwd(), *Path.cwd().parents]:
    if (project / "{path}").is_file():
        break
else:
    raise FileNotFoundError("Start Jupyter from the project root or notebooks folder.")
__file__ = str(project / "{path}")
os.environ["DATA_ROOT"] = str(project / "data" / "raw")
os.environ["OUTPUT_DIR"] = str(project / "output")
(project / "output").mkdir(exist_ok=True)'''
        cells.append(cell("code", setup))
    if name == "run_taxsim_local":
        # The launcher copies its own file and reads command-line arguments, so we
        # run the file itself instead of pasting its code into cells.
        cells.append(cell("code", """# Run the launcher with this notebook's Python, without Jupyter's own arguments.
import subprocess
import sys
subprocess.run([sys.executable, "-u", __file__], cwd=project, check=True)"""))
    if name in helpers or name == "run_taxsim_local":
        cells.append(cell("markdown", "~~~~python\n" + source + "\n~~~~"))
    else:
        for block in chunks(source):
            compile(block, path, "exec")
            cells.append(cell("code", block))
    kernel = {"name": "python3", "language": "python", "display_name": "Python 3"}
    notebook = {"nbformat": 4, "nbformat_minor": 4, "metadata": {"kernelspec": kernel}, "cells": cells}
    (folder / filename).write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

print(f"Built {number} notebooks in {folder}")
