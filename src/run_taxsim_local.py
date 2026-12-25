#!/usr/bin/env python3
"""Run the original Python scripts locally, without SSH, Node or a shell script.

Save this file in src. Run these commands from the project root on Mac/Linux:
    python3 -m pip install mini-racer==0.14.1
    python3 src/run_taxsim_local.py

We run state taxes, family taxes and then poverty rates. Use --taxes-only
to skip the poverty calculation. We put the finished CSVs directly in output and save previous
versions under output/backups. We need the original dependencies and extracts.
For the poverty calculation we also need the transfer and CPI panels in output.

We use the taxsim.app WebAssembly calculator dated 250113. This is not
identical to the older SSH calculator. We verify both downloaded files and
keep them in a local cache. No tax returns are uploaded. See:
https://taxsim.app/ and https://github.com/tmm1/taxsim.js
"""
import argparse
import csv
import hashlib
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from py_mini_racer import MiniRacer


FILES = {
    "taxsim.js": "a836b46c400b8e1ae8768702f8098b50258f2e7594d7bdd8d70521131fb9a673",
    "taxsim.wasm": "279aa8619a0890333d5486dc55823ac72022c6b05e0071bf4a71f45c45602b19",
}


def get_engine():
    """We download only the calculator, and stop if its version changes."""
    cache = Path.home() / ".cache" / "taxsim-250113"
    cache.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        path = cache / name
        if not path.exists():
            data = subprocess.check_output(["curl", "-fsSL", "--max-time", "90",
                                            "https://taxsim.app/" + name])
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit("Unexpected version of " + name)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit("Calculator verification failed: " + str(path))
    return cache


def calculate():
    """We read the original CSV from the Python script and return TAXSIM's CSV."""
    cache = get_engine()
    lines = sys.stdin.read().splitlines()
    header = lines.pop(0)
    names = header.split(",")
    binary = (cache / "taxsim.wasm").read_bytes()
    with MiniRacer() as engine:
        engine.eval((cache / "taxsim.js").read_text(encoding="utf-8"))
        # We use a local JavaScript runtime inside Python to load WebAssembly.
        buffer = engine.eval(f"var bytes=new Uint8Array({len(binary)}); bytes.buffer")
        buffer[:] = binary
        options = engine.eval("({wasmBinary:bytes})")
        taxsim = engine.eval("taxsim")
        # We keep the batches small so the calculator can handle a full year.
        for start in range(0, len(lines), 10000):
            batch = lines[start:start + 10000]
            data = header + "\n" + "\n".join(batch) + "\n"
            reply = taxsim(data, options).get()
            # The calculator mixes diagnostics and CSV rows. Keep the warning
            # in the log, but never change the dependent count or invent a row.
            rows = []
            diagnostics = {}
            for line in reply.splitlines():
                line = line.strip()
                if line.startswith("taxsimid,") or (line[:1].isdigit() and "," in line):
                    rows.append(line)
                elif line:
                    # The build also emits d1 through d6 calculation traces.
                    # Count these rather than saving individual taxpayer details.
                    label = line if line.startswith("TAXSIM:") else line.split()[0]
                    diagnostics[label] = diagnostics.get(label, 0) + 1
            if diagnostics:
                with open(os.environ["LOCAL_TAXSIM_LOG"], "a") as log:
                    print(os.environ["LOCAL_MODEL"], batch[0].split(",")[names.index("year")],
                          start + 1, diagnostics, file=log)
            if len(rows) != len(batch) + 1 or not rows[0].startswith("taxsimid,"):
                raise ValueError("Unexpected TAXSIM response: " + reply[-350:])
            fields = rows[0].split(",")
            if '"cdate-250113"' not in fields:
                raise ValueError("Unexpected TAXSIM version")
            # Every row must match the original return, year and state.
            if start == 0:
                print(rows[0])
            reader = csv.reader(rows[1:])
            for original, result in zip(csv.reader(batch), reader):
                if len(result) != len(fields):
                    raise ValueError("Incomplete TAXSIM output")
                for key in ("taxsimid", "year", "state"):
                    if float(original[names.index(key)]) != float(result[fields.index(key)]):
                        raise ValueError("Mismatched TAXSIM " + key)
                for key in ("fiitax", "siitax", "tfica"):
                    if not math.isfinite(float(result[fields.index(key)])):
                        raise ValueError("Missing tax amount")
                print(",".join(result))


def publish_results(result, output, taxes_only):
    """We check all requested files before replacing any earlier results."""
    import pandas as pd

    shares = "state_income_tax_shares_taxsim.csv"
    taxes = "taxsim_poverty_taxes_1979_1990.csv"
    files = [shares, taxes]
    state = pd.read_csv(result / shares)
    if set(state.income_year) != set(range(1979, 1992)):
        raise ValueError("Missing or unexpected state tax years.")
    for year, group in state.groupby("income_year"):
        if (len(group) != 5 or group.quintile.nunique() != 5
                or group.taxsim_share.isna().any()
                or abs(group.taxsim_share.sum() - 1) > 0.000026):
            raise ValueError(f"Check state tax shares for {year}.")

    # YEAR is the survey year, one year after the income was earned.
    returns = pd.read_csv(result / taxes)
    keys = ["YEAR", "SERIAL", "PERNUM"]
    amounts = ["fed_tax", "state_tax", "payroll_tax"]
    if (set(returns.YEAR) != set(range(1980, 1992))
            or returns[keys + amounts].isna().any().any() or returns.duplicated(keys).any()):
        raise ValueError("Check tax return years, missing values and duplicate IDs.")
    if not taxes_only:
        rates = pd.read_csv(result / "poverty_rates.csv")
        if sorted(rates.year) != list(range(1979, 2023)) or rates.after_taxes_transfers.isna().any():
            raise ValueError("Expected one poverty rate per year from 1979 through 2022.")
        files.append("poverty_rates.csv")

    # The CPI and transfer panels are inputs. We never publish their temporary copies.
    log = result / "taxsim_warnings.txt"
    log.touch()
    files.append(log.name)
    previous = [name for name in files if (output / name).exists()]
    if previous:
        backups = output / "backups"
        backups.mkdir(exist_ok=True)
        backup = Path(tempfile.mkdtemp(prefix="taxsim-", dir=backups))
        for name in previous:
            shutil.copy2(output / name, backup / name)
        print("Previous files:", backup)

    # We stage on the same disk so each replacement is atomic. If a later
    # replacement fails, restore the files already changed in this run.
    changed = []
    try:
        for name in files:
            os.replace(result / name, output / name)
            changed.append(name)
    except BaseException:
        for name in reversed(changed):
            if name in previous:
                shutil.copy2(backup / name, output / name)
            else:
                (output / name).unlink()
        raise
    print("Saved in", output, ":", ", ".join(files))
    if (output / log.name).stat().st_size:
        print("Review taxsim_warnings.txt for calculator diagnostics.")


def main():
    """We use the original scripts' TAXSIM_EXE option to call this file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxes-only", action="store_true")
    args = parser.parse_args()
    # We keep data and output one level above src, regardless of where Terminal starts.
    root = Path(__file__).resolve().parent.parent
    raw = root / "data" / "raw"
    output = root / "output"
    output.mkdir(exist_ok=True)
    extracts = list(raw.rglob("cps_taxsim*.csv*"))
    if len(extracts) != 1 or extracts[0].name != "cps_taxsim_1980_1992.csv":
        found = ", ".join(str(path) for path in extracts) or "none"
        raise SystemExit(f"Expected one full cps_taxsim_1980_1992.csv under {raw}. Found: {found}")
    jobs = []
    for name in ("state_income_tax_taxsim.py", "taxsim_poverty_taxes.py",
                 "poverty_after_taxes_transfers.py"):
        if args.taxes_only and name.startswith("poverty_"):
            continue
        for folder in (root / "src", root / "src" / "Humanized", root):
            if (folder / name).is_file():
                jobs.append(folder / name)
                break
        else:
            raise SystemExit(f"Missing {name}. Check src, src/Humanized or the project root.")
    panels = ("transfer_distribution_panel.csv", "cpi_adjusted_v3_dbpi_1979_2022.csv")
    if not args.taxes_only:
        for panel in panels:
            if not (output / panel).is_file():
                raise SystemExit(f"Missing {output / panel}. Run the CPI and transfer scripts first.")
    get_engine()
    with tempfile.TemporaryDirectory(dir=output, prefix=".taxsim-") as tmp:
        work = Path(tmp)
        result = work / "output"
        result.mkdir()
        # We stage untouched copies because the poverty script reads paths relative to src.
        (work / "src").mkdir()
        (work / "data").symlink_to(root / "data", target_is_directory=True)
        local = work / "calculator"
        shutil.copyfile(__file__, local)
        local.chmod(0o700)
        env = os.environ.copy()
        env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
        env["TAXSIM_EXE"] = str(local)
        env["LOCAL_TAXSIM_LOG"] = str(result / "taxsim_warnings.txt")
        env["DATA_ROOT"] = str(raw)
        env["OUTPUT_DIR"] = str(result)
        for job in jobs:
            if job.name.startswith("poverty_"):
                for panel in panels:
                    shutil.copyfile(output / panel, result / panel)
            env["LOCAL_MODEL"] = job.name
            staged = work / "src" / job.name
            shutil.copyfile(job, staged)
            print("Running", job, flush=True)
            subprocess.run([sys.executable, "-u", str(staged)], env=env, check=True)
        publish_results(result, output, args.taxes_only)


if __name__ == "__main__":
    if os.environ.get("TAXSIM_EXE") == str(Path(__file__).absolute()):
        calculate()
    else:
        main()
