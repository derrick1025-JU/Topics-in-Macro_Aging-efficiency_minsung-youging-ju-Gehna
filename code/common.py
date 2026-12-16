"""Shared paths, constants and data loaders for the replication package.

Inputs are read from data/raw/ in the structured layout, or the project root in
the flat checkout. Nothing is downloaded at run time.
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "README.md").exists() else HERE.parent
RAW = ROOT / "data" / "raw"
if not (RAW / "aging_data_2000_onward.xlsx").is_file():
    RAW = ROOT
DERIVED = ROOT / "data" / "derived"
TABLES = ROOT / "output" / "tables"
if not TABLES.is_dir():
    TABLES = ROOT
FIGURES = ROOT / "output" / "figures"
if not FIGURES.is_dir():
    FIGURES = ROOT
for _d in (DERIVED, TABLES, FIGURES):
    _d.mkdir(parents=True, exist_ok=True)

WORKBOOK = RAW / "aging_data_2000_onward.xlsx"
WPP_AGE5_JAN1 = RAW / "wpp2024_korea_age5_1950_2101_jan1.csv"

ALPHA = 0.36                      # capital share (Hur 2023)
KY_WEIGHT = ALPHA / (1 - ALPHA)   # weight on ln(K/Y) in the decomposition
WORK_BRACKETS = ["25-34", "35-44", "45-54", "55-64"]
ALL_BRACKETS = WORK_BRACKETS + ["65-69", "70+"]
MIDPOINTS = np.array([30.0, 40.0, 50.0, 60.0, 67.0, 75.0])  # bracket mid-ages

# Age-efficiency profile today: hourly wage relative to ages 25-34.
# 25-64: KLI Labor Statistics 2024 Table III-10 (2023 monthly wages) / ILOSTAT
# employee hours; 65-69: KOSIS DT_118N_LCE0004 (June 2025), 60+ hourly wage.
ETA_TODAY = np.array([1.0, 1.3518, 1.4298, 1.1377, 0.9238, 0.9238])
PEAK_AGE = 50.0


def eta_shifted(s, eta=ETA_TODAY, mid=MIDPOINTS, peak=PEAK_AGE):
    """Cohort/health shift of the age-efficiency profile by s years.

    eta_new(a; s) = eta(a - min{s, max(a - a*, 0)}), with eta(.) linear
    between bracket mid-ages. Brackets at or before the peak are unchanged;
    brackets after it take the efficiency of someone s years younger but
    never more than the peak value.
    """
    out = []
    for a in mid:
        shift = min(s, max(a - peak, 0.0))
        out.append(np.interp(a - shift, mid, eta))
    return np.array(out)


def load_workbook():
    return pd.read_excel(WORKBOOK, sheet_name=None)


def korea(sheet):
    return sheet[sheet["iso3"] == "KOR"].set_index("year").sort_index()


def dln(a, b):
    """100 x log change from a to b."""
    return 100.0 * (np.log(b) - np.log(a))
