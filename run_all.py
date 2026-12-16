"""Reproduce every table and figure in the paper.

Usage:  python run_all.py            (full run, about 15-20 minutes)
        python run_all.py --no-model (decompositions and figures only, < 1 minute;
                                      uses the model results already in output/tables)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CODE = ROOT / "code"
if not CODE.is_dir():
    CODE = ROOT
steps = ["decomp_past.py", "decomp_future.py", "run_model.py", "figures.py", "make_tables.py"]
if "--no-model" in sys.argv:
    steps.remove("run_model.py")

for s in steps:
    print(f"\n=== {s} ===", flush=True)
    subprocess.run([sys.executable, s], cwd=CODE, check=True)
print("\nAll outputs are in the package's tables and figures directories.")
