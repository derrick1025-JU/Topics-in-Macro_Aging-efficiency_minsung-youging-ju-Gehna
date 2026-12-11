"""Growth accounting for Korea, 1963-2023 (Section 3.1 of the paper).

Identity (Y = K^a (Z L)^(1-a), L = efficiency-weighted hours):

    ln(Y/N) = ln(N^W/N) + ln(H/N^W) + a/(1-a) ln(K/Y) + productivity

N^W = population 25-64, H = hours worked by ages 25-64, productivity is the
residual (efficiency composition L/H plus TFP Z^(1)).

Two denominators N are reported:
  * per capita  : N = total population       (main text)
  * per adult   : N = population aged 25+    (matches the model and our
                                              1 December presentation)
The two differ only in the working-age-share term and in Y/N.

Outputs
  output/tables/decomp_annual_2000_2023.csv   year-by-year, both denominators
  output/tables/decomp_periods_1963_2023.csv  period averages (Table 2)
"""
import numpy as np
import pandas as pd

from common import (KY_WEIGHT, LONGRUN, TABLES, WORK_BRACKETS, dln, korea,
                    load_workbook, owid_jan1)


def annual_2000_2023():
    wb = load_workbook()
    pop = korea(wb["Population"])
    emp = korea(wb["Employment_by_age"])
    hrs = korea(wb["Hours_by_age"])
    pwt = korea(wb["Macro_PWT"])
    years = range(2000, 2024)
    rows = []
    for y in years:
        e = emp.loc[y, ["E_" + b for b in WORK_BRACKETS]].astype(float).values
        h = hrs.loc[y, ["h_" + b for b in WORK_BRACKETS]].astype(float).values
        H = (e * h).sum() * 52 * 1e3            # annual hours, ages 25-64
        NW = pop.loc[y, "N_25_64"] * 1e3
        rows.append(dict(
            year=y,
            Y=pwt.loc[y, "rgdpna_mil2021usd"] * 1e6,
            K=pwt.loc[y, "rnna_mil2021usd"] * 1e6,
            N_total=pop.loc[y, "N_total"] * 1e3,
            N_25plus=pop.loc[y, "N_25plus"] * 1e3,
            NW=NW, H=H))
    d = pd.DataFrame(rows).set_index("year")
    d["KY"] = d.K / d.Y
    d["H_NW"] = d.H / d.NW
    out = pd.DataFrame(index=d.index)
    b = d.index[0]
    for lab, N in (("pc", "N_total"), ("pa", "N_25plus")):
        out[f"share_{lab}"] = dln(d.loc[b, "NW"] / d.loc[b, N], d.NW / d[N])
        out[f"YN_{lab}"] = dln(d.loc[b, "Y"] / d.loc[b, N], d.Y / d[N])
    out["hours"] = dln(d.loc[b, "H_NW"], d.H_NW)
    out["capital"] = KY_WEIGHT * dln(d.loc[b, "KY"], d.KY)
    out["prod"] = out.YN_pa - out.share_pa - out.hours - out.capital
    out = out.round(4)
    out.to_csv(TABLES / "decomp_annual_2000_2023.csv")
    return d, out


def periods():
    """Period averages 1963-2023, per capita and per adult."""
    _, ann = annual_2000_2023()
    pre = pd.read_csv(LONGRUN)
    rows = []
    # 1963-2000: hours, capital and productivity from the PWT/ILOSTAT build
    # (Option B in the team note of 11 Dec 2026); working-age share recomputed
    # here from WPP 2024 for both denominators.
    for _, r in pre.iterrows():
        a, z, n = r.start, r.end, r.years
        pa, pz = owid_jan1(a), owid_jan1(z)
        share_pc = dln(pa.age_25_64 / pa.total, pz.age_25_64 / pz.total) / n
        share_pa = dln(pa.age_25_64 / pa.age_25plus, pz.age_25_64 / pz.age_25plus) / n
        rest = r.ann_hours + r.ann_capital + r.ann_productivity
        rows.append(dict(period=r.period, years=n,
                         share_pc=share_pc, share_pa=share_pa,
                         share_pa_teamcheck=r.ann_workingage_share_25plus,
                         hours=r.ann_hours, capital=r.ann_capital,
                         prod=r.ann_productivity,
                         YN_pc=share_pc + rest, YN_pa=share_pa + rest))
    # 2000-2023 recomputed from the workbook, split as in the team note
    for lab, a, z in (("2000-10", 2000, 2010), ("2010-19", 2010, 2019),
                      ("2019-20", 2019, 2020), ("2020-23", 2020, 2023)):
        n = z - a
        dd = (ann.loc[z] - ann.loc[a]) / n
        rows.append(dict(period=lab, years=n, share_pc=dd.share_pc,
                         share_pa=dd.share_pa, share_pa_teamcheck=np.nan,
                         hours=dd.hours, capital=dd.capital, prod=dd["prod"],
                         YN_pc=dd.YN_pc, YN_pa=dd.YN_pa))
    p = pd.DataFrame(rows)
    # cumulative rows (log points over the whole span)
    cols = ["share_pc", "share_pa", "hours", "capital", "prod", "YN_pc", "YN_pa"]
    early = p.period.isin(pre.period)
    extra = []
    for lab, s in (("1963-2000 total", p[early]), ("2000-2023 total", p[~early]),
                   ("1963-2023 total", p)):
        extra.append(dict(period=lab, years=s.years.sum(),
                          **{c: (s[c] * s.years).sum() for c in cols}))
    p = pd.concat([p, pd.DataFrame(extra)], ignore_index=True)
    p = p.round(2)
    p.to_csv(TABLES / "decomp_periods_1963_2023.csv", index=False)
    return p


if __name__ == "__main__":
    print(periods().to_string(index=False))
