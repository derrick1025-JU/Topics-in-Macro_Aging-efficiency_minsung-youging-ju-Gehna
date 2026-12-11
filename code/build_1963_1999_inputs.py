"""Build the 1963-2000 inputs for the long-run growth decomposition (Korea).

Reads three raw extracts in data/raw/ and writes data/derived/korea_inputs_1963_2000.csv.
Run:  python code/build_1963_1999_inputs.py   (also step 1 of run_all.py)

It also recomputes the 1963-2000 period averages and checks them against
data/raw/longrun_decomp_1963_2000_per_adult.csv, the file decomp_past.py reads.

Decomposition (values are 100 x log levels):
  ln(Y/N) = ln(NW/N) + ln(H/NW) + [a/(1-a)] ln(K/Y) + productivity,  a = 0.36
  N  = population aged 25+,  NW = population aged 25-64
  H  = employment aged 25-64 x PWT average annual hours (avh)
  Y  = PWT rgdpna,  K = PWT rnna
Year 2000 is included because Option B chain-links the series at 2000.
"""
import numpy as np, pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, DER = ROOT / "data" / "raw", ROOT / "data" / "derived"
ALPHA = 0.36
Y0, Y1 = 1963, 2000

# 1) Population (UN WPP 2024, 1 January). Value for "Time = t+1" is used as year t (end of year t).
w = pd.read_csv(RAW / "wpp2024_kor_pop_age5_jan1_1963_2001.csv")
a = w.AgeGrpStart
N = w[a >= 25].groupby("Time").PopTotal.sum() * 1000
NW = w[(a >= 25) & (a < 65)].groupby("Time").PopTotal.sum() * 1000
N.index -= 1; NW.index -= 1

# 2) Employment aged 25-64 (ILOSTAT, thousands, both sexes, 5-year bands).
d = pd.read_csv(RAW / "ilostat_kor_emp_age5_1963_2000.csv")
p = d.pivot(index="time", columns="classif1", values="obs_value")
p.columns = [c.replace("AGE_5YRBANDS_", "") for c in p.columns]
mid = ["Y25-29", "Y30-34", "Y35-39", "Y40-44", "Y45-49", "Y50-54", "Y55-59"]
young = ["Y15-19", "Y20-24"]
# Before 1989 ILOSTAT has no separate 60-64 band. Employment 60+ = total 15+ minus ages 15-59,
# split with the 1989 ratio of 60-64 to 65+ employment (618 : 582 thousand).
e60plus = p["YGE15"] - p[young + mid].sum(axis=1)
e6064 = p["Y60-64"].where(p.index >= 1989, e60plus * 618 / (618 + 582))
E = (p[mid].sum(axis=1) + e6064) * 1000

# 3) Output, capital, hours (Penn World Table 11.0).
t = pd.read_csv(RAW / "pwt110_kor_1963_2000.csv").set_index("year")

df = pd.DataFrame({"N_25plus": N, "N_25_64": NW, "E_25_64": E}).join(t[["avh", "rgdpna", "rnna"]], how="inner")
df["E_60_64_imputed"] = (df.index < 1989).astype(int)
df["H_total_hours"] = df.E_25_64 * df.avh
df = df.loc[Y0:Y1]

k = ALPHA / (1 - ALPHA)
df["share"] = 100 * np.log(df.N_25_64 / df.N_25plus)
df["hours"] = 100 * np.log(df.H_total_hours / df.N_25_64)
df["capital"] = 100 * k * np.log(df.rnna / df.rgdpna)
df["yn"] = 100 * np.log(df.rgdpna / df.N_25plus)
df["prod"] = df.yn - df.share - df.hours - df.capital
df.index.name = "year"

DER.mkdir(parents=True, exist_ok=True)
df.round(6).to_csv(DER / "korea_inputs_1963_2000.csv")

# Period averages 1963-2000 (log points per year). Option B equals Option A shifted by a
# constant before 2000, so its period averages are the same as these.
ref = pd.read_csv(RAW / "longrun_decomp_1963_2000_per_adult.csv")
rows = []
for _, r in ref.iterrows():
    dd = (df.loc[r.end] - df.loc[r.start]) / r.years
    rows.append(dict(period=r.period, start=r.start, end=r.end, years=r.years,
                     ann_workingage_share_25plus=dd.share, ann_hours=dd.hours,
                     ann_capital=dd.capital, ann_productivity=dd["prod"], ann_Y_per_adult=dd.yn))
per = pd.DataFrame(rows).round(2)
per.to_csv(DER / "longrun_decomp_1963_2000_per_adult_rebuilt.csv", index=False)
cols = [c for c in per.columns if c.startswith("ann_")]
gap = (per[cols] - ref[cols]).abs().max().max()
print(per.to_string(index=False))
print(f"max abs difference vs data/raw/longrun_decomp_1963_2000_per_adult.csv: {gap:.3f}")
assert gap < 0.011, "rebuilt period averages do not match the file decomp_past.py uses"
