"""Demographic projection of GDP per capita, 2023-2070 (Section 3.2).

We hold every age-specific behaviour at its 2023 value and change only the
population by age (UN WPP 2024, medium variant):

  * employment rate e_j = E_j / N_j and hours per worker h_j (2023)
  * age efficiency eta_j (three profiles: today, health shift s = 5, s = 10)
  * K/Y and TFP (so output per efficiency unit of labour is fixed)

Workers are ages 25-64 in four brackets j. For target year t,

  100 dln(Y/N) = 100 dln(N^W/N)                          worker share
               + 100 dln(sum_j N_j e_j h_j / N^W)        hours per working-age person
               + 100 dln(sum_j N_j e_j h_j eta_j / sum_j N_j e_j h_j)   efficiency
               + 0 (K/Y) + 0 (TFP).

Population by bracket: workbook (WPP 2024) for 2023-2050. For 2060 and 2070,
we aggregate the WPP 2024 population on 1 January of the following year
directly from five-year age groups into the four working-age brackets.

Robustness: the same exercise with the Statistics Korea (KOSTAT) 2022-based
projection, medium variant (1 July, 5-year groups to 2072), which gives the
25-64 brackets directly for every year (no cohort approximation).

Outputs
  output/tables/future_population.csv
  output/tables/future_decomp.csv           (Table 2)
  output/tables/future_decomp_kostat.csv    (robustness, Appendix B)
"""
import numpy as np
import pandas as pd

from common import (RAW, TABLES, WPP_AGE5_JAN1, WORK_BRACKETS, dln,
                    eta_shifted, korea, load_workbook, ETA_TODAY)

BASE = 2023
TARGETS = [2030, 2040, 2050, 2060, 2070]
PROFILES = {"today": ETA_TODAY[:4], "s5": eta_shifted(5)[:4], "s10": eta_shifted(10)[:4]}


def population():
    wb = load_workbook()
    pop = korea(wb["Population"])
    rows = {}
    for y in [BASE, 2030, 2040, 2050]:
        r = pop.loc[y]
        rows[y] = dict(N_total=r.N_total, N_25plus=r.N_25plus, NW=r.N_25_64,
                       **{b: r["N_" + b] for b in WORK_BRACKETS})

    wpp = pd.read_csv(WPP_AGE5_JAN1)
    wpp = wpp[(wpp.ISO3_code == "KOR") & (wpp.Variant == "Medium")]
    for y in (2060, 2070):
        # End-of-year population uses WPP's 1 January observation for y + 1.
        g = wpp[wpp.Time == y + 1]
        if g.empty:
            raise ValueError(f"Missing WPP 1 January population data for {y + 1}")
        age = g.AgeGrpStart.astype(int)
        total = g.PopTotal.astype(float)
        nw = total[(age >= 25) & (age < 65)].sum()
        brackets = {
            b: total[(age >= lo) & (age < hi)].sum()
            for b, lo, hi in zip(WORK_BRACKETS, (25, 35, 45, 55), (35, 45, 55, 65))
        }
        if not np.isclose(sum(brackets.values()), nw):
            raise ValueError(f"WPP working-age brackets do not sum to ages 25-64 in {y + 1}")
        rows[y] = dict(
            N_total=total.sum(),
            N_25plus=total[age >= 25].sum(),
            NW=nw,
            **brackets,
        )
    p = pd.DataFrame(rows).T
    p.index.name = "year"
    return p


def behaviour_2023():
    wb = load_workbook()
    pop = korea(wb["Population"]).loc[BASE]
    emp = korea(wb["Employment_by_age"]).loc[BASE]
    hrs = korea(wb["Hours_by_age"]).loc[BASE]
    e = np.array([emp["E_" + b] / pop["N_" + b] for b in WORK_BRACKETS], dtype=float)
    h = np.array([hrs["h_" + b] for b in WORK_BRACKETS], dtype=float)
    return e, h


def terms(p, y, e, h, eta):
    N = p.loc[y, WORK_BRACKETS].astype(float).values
    hours = (N * e * h).sum()
    return dict(share_pc=p.loc[y, "NW"] / p.loc[y, "N_total"],
                share_pa=p.loc[y, "NW"] / p.loc[y, "N_25plus"],
                hours=hours / p.loc[y, "NW"],
                eff=(N * e * h * eta).sum() / hours)


def run():
    p = population()
    p.round(3).to_csv(TABLES / "future_population.csv")
    e, h = behaviour_2023()
    rows = []
    for prof, eta in PROFILES.items():
        # (a) composition only: the same profile in 2023 and in year t
        # (b) health shift realised: today's profile in 2023, shifted in t
        for case in ("composition", "shift_realised"):
            if prof == "today" and case == "shift_realised":
                continue
            eta0 = eta if case == "composition" else PROFILES["today"]
            b = terms(p, BASE, e, h, eta0)
            for y in TARGETS:
                t = terms(p, y, e, h, eta)
                n = y - BASE
                r = dict(profile=prof, case=case, year=y, years=n)
                for k in ("share_pc", "share_pa", "hours", "eff"):
                    r[k] = dln(b[k], t[k])
                r["capital"] = 0.0
                r["YN_pc"] = r["share_pc"] + r["hours"] + r["eff"]
                r["YN_pa"] = r["share_pa"] + r["hours"] + r["eff"]
                r["YN_pc_per_year"] = r["YN_pc"] / n
                r["YN_NW"] = r["hours"] + r["eff"]
                rows.append(r)
    out = pd.DataFrame(rows).round(2)
    out.to_csv(TABLES / "future_decomp.csv", index=False)
    run_kostat()
    return p, out


def kostat_population():
    """KOSTAT 2022-based projection, medium variant, both sexes (persons)."""
    k = pd.read_excel(RAW / "kostat_population_projection_2022_2072.xlsx", sheet_name=0)
    both = k.iloc[:23].copy()                      # first block: 전체 (both sexes)
    both["age"] = both.iloc[:, 2].astype(str).str.strip()
    both = both[both.age != "80세이상"].set_index("age")   # 80+ total duplicates 80-84..100+
    years = [c for c in k.columns if str(c).isdigit()]
    start = lambda a: int(a.split()[0].replace("세", "")) if a != "계" else -1
    rows = {}
    for y in years:
        col = both[y].astype(float)
        ages = {a: start(a) for a in col.index}
        def tot(lo, hi):
            return sum(v for a, v in col.items() if lo <= ages[a] < hi)
        rows[int(y)] = dict(N_total=col["계"], N_25plus=tot(25, 999), NW=tot(25, 65),
                            **{b: tot(int(b[:2]), int(b[:2]) + 10) for b in WORK_BRACKETS})
    return pd.DataFrame(rows).T


def run_kostat():
    p = kostat_population()
    e, h = behaviour_2023()
    rows = []
    for prof, eta in PROFILES.items():
        b = terms(p, BASE, e, h, eta)
        for y in (2050, 2070):
            t = terms(p, y, e, h, eta)
            r = dict(source="KOSTAT 2022-based, medium", profile=prof, case="composition", year=y)
            for k_ in ("share_pc", "share_pa", "hours", "eff"):
                r[k_] = dln(b[k_], t[k_])
            r["YN_pc"] = r["share_pc"] + r["hours"] + r["eff"]
            rows.append(r)
    out = pd.DataFrame(rows).round(2)
    out.to_csv(TABLES / "future_decomp_kostat.csv", index=False)
    return out


if __name__ == "__main__":
    p, out = run()
    print(p.round(1).to_string())
    print("eta profiles:", {k: np.round(v, 3).tolist() for k, v in PROFILES.items()})
    print("2023 e_j:", np.round(behaviour_2023()[0], 3), "h_j:", behaviour_2023()[1])
    print(out.to_string(index=False))
    print(run_kostat().to_string(index=False))
