#!/usr/bin/env python3
"""Run TAXSIM on this computer and, unless requested otherwise, update poverty rates.

Save this file in src/.  On macOS or Linux, install the project's Python
dependencies, then run these commands from the project root:

    python3 -m pip install mini-racer==0.14.1
    python3 src/run_taxsim_local.py

To rebuild just the two tax files, run:

    python3 src/run_taxsim_local.py --taxes-only

Keep one TAXSIM extract under data/raw/: cps_taxsim_1980_1992.csv.
Leave it uncompressed and include ASECFLAG.  If it lacks INCUNEMP, the
poverty tax calculation also needs the CPS poverty extract, even with
--taxes-only.

We run state_income_tax_taxsim.py to estimate each quintile's share
of state income tax.  Then taxsim_poverty_taxes.py estimates taxes
for individual returns.  A full run also calls
poverty_after_taxes_transfers.py.  That step needs its own raw
inputs and the transfer and CPI panels in output/.

The tax returns stay on this computer.  On the first run, curl downloads
the JavaScript and WebAssembly files from taxsim.app.  We check their
SHA-256 hashes before using them, including when we reuse the copies in
~/.cache/taxsim-250113/.  This is build 250113, which differs from the
older SSH calculator.  No SSH connection, Node installation or separate
shell script is needed.

We check the new CSVs in a temporary folder before replacing anything
in output/.  Earlier results and the previous diagnostics log go in
output/backups/.  Look in output/taxsim_warnings.txt for messages from
the latest run.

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
    """Download either file if missing and check both against build 250113."""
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
    """Read returns from standard input and write checked results as one CSV."""
    cache = get_engine()
    lines = sys.stdin.read().splitlines()
    header = lines.pop(0)
    names = header.split(",")
    binary = (cache / "taxsim.wasm").read_bytes()
    with MiniRacer() as engine:
        engine.eval((cache / "taxsim.js").read_text(encoding="utf-8"))
        # Pass the cached WebAssembly bytes to the JavaScript runtime in Python.
        buffer = engine.eval(f"var bytes=new Uint8Array({len(binary)}); bytes.buffer")
        buffer[:] = binary
        options = engine.eval("({wasmBinary:bytes})")
        taxsim = engine.eval("taxsim")
        # Process a year in batches of at most 10,000 returns.
        for start in range(0, len(lines), 10000):
            batch = lines[start:start + 10000]
            data = header + "\n" + "\n".join(batch) + "\n"
            reply = taxsim(data, options).get()
            # TAXSIM mixes messages with the results.  Keep them out of
            # the CSV.  We never change dependent counts or invent a row
            # for a return the calculator skipped.
            rows = []
            diagnostics = {}
            for line in reply.splitlines():
                line = line.strip()
                if line.startswith("taxsimid,") or (line[:1].isdigit() and "," in line):
                    rows.append(line)
                elif line:
                    # The build also emits d1 through d6 calculation traces.
                    # Count them by label rather than saving each trace.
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
            # Write the header only once.  Each result must match its input
            # row by return number, year and state and contain finite taxes.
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
    """Check the new files before backing up and replacing earlier results."""
    import pandas as pd

    shares = "state_income_tax_shares_taxsim.csv"
    taxes = "taxsim_poverty_taxes_1979_1990.csv"
    files = [shares, taxes]
    state = pd.read_csv(result / shares)
    # We need 1991 to compare TAXSIM with the CPS.  Each of the five
    # shares can round by 0.000005, so their sum may miss 1 by 0.000025.
    if set(state.income_year) != set(range(1979, 1992)):
        raise ValueError("Missing or unexpected state tax years.")
    for year, group in state.groupby("income_year"):
        if (len(group) != 5 or group.quintile.nunique() != 5
                or group.taxsim_share.isna().any()
                or abs(group.taxsim_share.sum() - 1) > 0.000026):
            raise ValueError(f"Check state tax shares for {year}.")

    # YEAR identifies the survey, one year after the income year.  Each
    # return must appear once under the person number of its primary filer.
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

    # Only the requested CSVs and log go back to output/.  The CPI and
    # transfer panels are inputs and stay untouched.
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

    # Each file moves into place in one operation on the same filesystem.
    # The set moves one file at a time.  If a move fails, undo earlier moves.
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
    """Point both tax scripts at the local calculator, then run the requested jobs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxes-only", action="store_true")
    args = parser.parse_args()
    # Resolve paths from src/ rather than from the working directory.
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
    panels = ("transfer_distribution_panel.csv", "cpi_adjusted_dbpi_1979_2022.csv")
    if not args.taxes_only:
        for panel in panels:
            if not (output / panel).is_file():
                raise SystemExit(f"Missing {output / panel}. Run the CPI and transfer scripts first.")
    get_engine()
    with tempfile.TemporaryDirectory(dir=output, prefix=".taxsim-") as tmp:
        work = Path(tmp)
        result = work / "output"
        result.mkdir()
        # The poverty script locates data/ and output/ relative to src/.
        # Recreate that layout in the temporary folder and link the raw data.
        (work / "src").mkdir()
        (work / "data").symlink_to(root / "data", target_is_directory=True)
        # This file has two jobs.  We run it here as the coordinator.
        # The tax scripts call the copy below as their TAXSIM executable.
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
    # Only the copy named by TAXSIM_EXE should read returns from stdin.
    # Otherwise the copy would launch the whole set of scripts again.
    if os.environ.get("TAXSIM_EXE") == str(Path(__file__).absolute()):
        calculate()
    else:
        main()
