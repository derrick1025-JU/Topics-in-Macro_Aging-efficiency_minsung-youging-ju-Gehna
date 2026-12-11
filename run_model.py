"""Calibrate the model and solve every scenario in the paper (Section 4).

Outputs
  output/tables/model_calibration.csv
  output/tables/model_scenarios.csv     one row per scenario (levels)
  output/tables/model_decomp.csv        100 x dln vs. the relevant baseline
"""
import json
import time
from dataclasses import replace

import numpy as np
import pandas as pd

from common import TABLES, eta_shifted, korea, load_workbook
from model import Params, calibrate, demography, steady_state

# ---------------------------------------------------------------- inputs
wb = load_workbook()
pop = korea(wb["Population"])
pop_j = wb["Population"].query("iso3 == 'JPN'").set_index("year")
e25 = wb["Life_expectancy_25"]
E25 = {(r.iso3, r.year): r.e25 for r in e25.itertuples()}
MU = ["mu_25-34", "mu_35-44", "mu_45-54", "mu_55-64", "mu_65-69", "mu_70+"]
mu_kr24 = pop.loc[2024, MU].astype(float).values
mu_kr50 = pop.loc[2050, MU].astype(float).values
mu_jp24 = pop_j.loc[2024, MU].astype(float).values
mi = wb["Model_inputs"].set_index("item")["value"]
KY_KR = float(mi["K_Y_target_korea"])
HOURS_KR = float(mi["hours_target_share_of_112"])

ETA_TODAY = np.array([1.0, 1.3518, 1.4298, 1.1377, 0.9238, 0.0])
ETA_S10 = np.append(eta_shifted(10)[:5], 0.0)
ETA_S5 = np.append(eta_shifted(5)[:5], 0.0)
# Japan (appendix): MHLW BSWS 2024 scheduled monthly earnings, 25-34 = 1
ETA_JP = np.array([1.0, 1.2001, 1.3289, 1.2523, 0.9723, 0.0])
# Japan targets: PWT 11.0 K/Y 2023; OECD usual weekly hours per person 25-64 (2024)
KY_JP, HOURS_JP = 5.432, 34.2 / 112

psi_kr24, mu_kr24 = demography(E25[("KOR", 2024)], mu_kr24)
psi_kr50, mu_kr50 = demography(E25[("KOR", 2050)], mu_kr50)
psi_jp24, mu_jp24 = demography(E25[("JPN", 2024)], mu_jp24)


def longer_retirement(psi, extra=5.0):
    """Scenario B: expected years in the 70+ bracket rise by `extra`."""
    years = 1.0 / psi
    years[-1] += extra
    return 1.0 / years, years / years.sum()


psi_B, mu_B = longer_retirement(psi_kr24)

# ---------------------------------------------------------------- run
results, calib = [], []
t0 = time.time()


def solve(name, p, group, base=None):
    m, out = steady_state(p)
    out.update(name=name, group=group, base=base or name, JR=p.JR, regime=p.regime,
               eta_5=p.eta[4], beta=p.beta, phi=p.phi, e_70plus_years=1 / p.psi[-1])
    results.append(out)
    print(f"[{time.time()-t0:6.0f}s] {name:28s} Y/N={out['Y_N']:.5f} K/Y={out['K_Y']:.3f} "
          f"r={out['r']:.4f} tau={out['tau']:.4f}", flush=True)
    return out


def family(prefix, q, group, regime2=False):
    """Baseline plus scenarios A, B, C and the 2050 age structure."""
    solve(f"{prefix}baseline", q, group)
    solve(f"{prefix}A_work_to_69", replace(q, JR=6), group, f"{prefix}baseline")
    solve(f"{prefix}B_longer_retirement", replace(q, psi=psi_B, mu=mu_B), group, f"{prefix}baseline")
    solve(f"{prefix}C_both", replace(q, psi=psi_B, mu=mu_B, JR=6), group, f"{prefix}baseline")
    solve(f"{prefix}K2050", replace(q, psi=psi_kr50, mu=mu_kr50), group, f"{prefix}baseline")
    solve(f"{prefix}K2050_work_to_69", replace(q, psi=psi_kr50, mu=mu_kr50, JR=6), group, f"{prefix}baseline")


for label, eta in (("", ETA_TODAY), ("s10_", ETA_S10), ("s5_", ETA_S5)):
    p = Params(psi=psi_kr24, mu=mu_kr24, eta=eta)
    q = calibrate(p, KY_KR, HOURS_KR, verbose=False)
    calib.append(dict(profile=label or "today", country="KOR", beta=q.beta, phi=q.phi))
    print(f"calibrated {label or 'today'}: beta={q.beta:.5f} phi={q.phi:.3f}", flush=True)
    family(label, q, "korea_" + (label.strip("_") or "today"))
    if label == "":
        q_today = q
        tau0 = results[0]["tau"]
        q2 = replace(q, regime="II", tau_fixed=tau0)
        solve("II_B_longer_retirement", replace(q2, psi=psi_B, mu=mu_B), "korea_regimeII", "baseline")
        solve("II_C_both", replace(q2, psi=psi_B, mu=mu_B, JR=6), "korea_regimeII", "baseline")
        solve("II_K2050", replace(q2, psi=psi_kr50, mu=mu_kr50), "korea_regimeII", "baseline")
        solve("II_K2050_work_to_69", replace(q2, psi=psi_kr50, mu=mu_kr50, JR=6), "korea_regimeII", "baseline")
        solve("KOR_with_JPN_age_mix", replace(q, psi=psi_jp24, mu=mu_jp24), "korea_today", "baseline")

# Japan, own calibration (Appendix C)
pj = Params(psi=psi_jp24, mu=mu_jp24, eta=ETA_JP)
qj = calibrate(pj, KY_JP, HOURS_JP, verbose=False)
calib.append(dict(profile="japan", country="JPN", beta=qj.beta, phi=qj.phi))
print(f"calibrated Japan: beta={qj.beta:.5f} phi={qj.phi:.3f}", flush=True)
psi_jB, mu_jB = longer_retirement(psi_jp24)
solve("JP_baseline", qj, "japan")
solve("JP_A_work_to_69", replace(qj, JR=6), "japan", "JP_baseline")
solve("JP_B_longer_retirement", replace(qj, psi=psi_jB, mu=mu_jB), "japan", "JP_baseline")
solve("JP_C_both", replace(qj, psi=psi_jB, mu=mu_jB, JR=6), "japan", "JP_baseline")

# ---------------------------------------------------------------- save
res = pd.DataFrame(results).set_index("name")
res.to_csv(TABLES / "model_scenarios.csv")
pd.DataFrame(calib).to_csv(TABLES / "model_calibration.csv", index=False)

rows = []
for name, r in res.iterrows():
    b = res.loc[r.base]
    d = lambda k: 100 * (np.log(r[k]) - np.log(b[k]))
    rows.append(dict(name=name, base=r.base, group=r.group,
                     worker_share=d("NW_N_stage"), hours_per_worker=d("H_NW_stage"),
                     efficiency=d("L_H"), capital=d("KY_term"),
                     Y_per_worker=d("Y_NW_stage"), Y_per_adult=d("Y_N"),
                     Y_per_25_64=d("Y_NW"), labor_tax_pct=100 * r.tau,
                     pension_index=100 * r.s / b.s, r_pct=100 * r.r, K_Y=r.K_Y,
                     hours_weekly_25_64=r.hours_2564_weekly))
dec = pd.DataFrame(rows).round(3)
dec.to_csv(TABLES / "model_decomp.csv", index=False)
print(dec.to_string(index=False))
print(f"done in {time.time()-t0:.0f}s")
