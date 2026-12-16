"""Growth accounting for Korea, 1963-2023 (Section 3.1 of the paper).

Identity (Y = K^a (Z L)^(1-a), L = efficiency-weighted hours):

    ln(Y/N) = ln(N^W/N) + ln(H/N^W) + a/(1-a) ln(K/Y) + productivity

N^W = population 25-64, H = hours worked by ages 25-64, productivity is the
residual (efficiency composition L/H plus TFP).

Two denominators N are reported:
  * per capita  : N = total population       (main text)
  * per adult   : N = population aged 25+    (matches the model and our
                                              1 December presentation)
They differ only in the working-age-share term and in Y/N.

Data (all in data/raw/, values unchanged from the downloads):
  * Population: UN WPP 2024, 1 January, 5-year groups. Population on
    1 January of t+1 is used as the end-of-year-t population.
  * Employment by age 1963-1999: ILOSTAT EMP_TEMP_SEX_AGE_NB_A (Statistics
    Korea EAPS). Before 1989 ILOSTAT reports 60+ as one group; 60+ employment
    (15+ minus 15-59) is split into 60-64 and 65+ with the 1989 ratio.
  * Y, K, average hours per worker: Penn World Table 11.0.
  * Hours 2000-2023: team workbook (employment x weekly hours by age x 52).
  * Hours 1963-1999: employment 25-64 x PWT average annual hours, chain-linked
    to the 2000-2023 series at 2000 ("Option B": the earlier series is
    shifted by a constant so the two meet at 2000; only its growth is used).

Outputs
  output/tables/decomp_annual_1963_2023.csv   year-by-year levels and terms
  output/tables/decomp_periods_1963_2023.csv  period averages (Table 1)
"""
import numpy as np
import pandas as pd

from common import KY_WEIGHT, RAW, TABLES, WORK_BRACKETS, korea, load_workbook

FIRST, LAST, LINK = 1963, 2023, 2000


def population():
    """Total, 25+ and 25-64 population (persons), end of year t = 1 Jan t+1."""
    w = pd.read_csv(RAW / "wpp2024_pop1jan_5yr_korea_1963_2024.csv")
    w = w[w.ISO3_code == "KOR"]
    rows = {}
    for t in range(FIRST, LAST + 1):
        g = w[w.Time == t + 1]
        a = g.AgeGrpStart
        rows[t] = dict(N_total=g.PopTotal.sum() * 1e3,
                       N_25plus=g.loc[a >= 25, "PopTotal"].sum() * 1e3,
                       NW=g.loc[(a >= 25) & (a < 65), "PopTotal"].sum() * 1e3)
    return pd.DataFrame(rows).T


def employment_25_64():
    """Employment aged 25-64 (persons) from ILOSTAT, with the pre-1989 split."""
    e = pd.read_csv(RAW / "ilostat_emp_by_age_korea.csv")
    e = e[e.sex == "SEX_T"]

    def get(t, code):
        v = e[(e.time == t) & (e.classif1 == code)].obs_value
        return float(v.sum()) if len(v) else 0.0

    b = lambda lo, hi: f"AGE_5YRBANDS_Y{lo}-{hi}"
    ratio = get(1989, b(60, 64)) / (get(1989, b(60, 64)) + get(1989, "AGE_5YRBANDS_YGE65"))
    out = {}
    for t in range(FIRST, LAST + 1):
        e15 = get(t, "AGE_5YRBANDS_YGE15")
        e15_24 = get(t, b(15, 19)) + get(t, b(20, 24))
        e25_59 = sum(get(t, b(a, a + 4)) for a in range(25, 60, 5))
        e60_64 = get(t, b(60, 64)) if t >= 1989 else (e15 - e15_24 - e25_59) * ratio
        out[t] = (e25_59 + e60_64) * 1e3
    return pd.Series(out), ratio


def hours_workbook():
    """Annual hours of ages 25-64, 2000-2023 (team workbook series)."""
    wb = load_workbook()
    emp, hrs = korea(wb["Employment_by_age"]), korea(wb["Hours_by_age"])
    out = {}
    for t in range(LINK, LAST + 1):
        e = emp.loc[t, ["E_" + x for x in WORK_BRACKETS]].astype(float).values
        h = hrs.loc[t, ["h_" + x for x in WORK_BRACKETS]].astype(float).values
        out[t] = (e * h).sum() * 52 * 1e3
    return pd.Series(out)


def annual():
    pop = population()
    e2564, ratio = employment_25_64()
    pwt = pd.read_csv(RAW / "pwt110_korea_1963_2023.csv").set_index("year")
    d = pop.copy()
    d["Y"] = pwt.loc[FIRST:LAST, "rgdpna"]
    d["K"] = pwt.loc[FIRST:LAST, "rnna"]
    d["H_A"] = e2564 * pwt.loc[FIRST:LAST, "avh"]          # employment x avg hours
    hw = hours_workbook()
    shift = np.log(hw.loc[LINK]) - np.log(d.loc[LINK, "H_A"])
    d["H"] = np.where(d.index < LINK, d.H_A * np.exp(shift), np.nan)
    d.loc[hw.index, "H"] = hw
    d["E_25_64"] = e2564
    terms = pd.DataFrame(index=d.index)
    terms["share_pc"] = 100 * np.log(d.NW / d.N_total)
    terms["share_pa"] = 100 * np.log(d.NW / d.N_25plus)
    terms["hours"] = 100 * np.log(d.H / d.NW)
    terms["capital"] = 100 * KY_WEIGHT * np.log(d.K / d.Y)
    terms["YN_pc"] = 100 * np.log(d.Y / d.N_total)
    terms["YN_pa"] = 100 * np.log(d.Y / d.N_25plus)
    terms["prod"] = terms.YN_pa - terms.share_pa - terms.hours - terms.capital
    out = pd.concat([d, terms], axis=1)
    out.index.name = "year"
    out.round(6).to_csv(TABLES / "decomp_annual_1963_2023.csv")
    return out, ratio, shift


def periods():
    ann, ratio, shift = annual()
    cols = ["share_pc", "share_pa", "hours", "capital", "prod", "YN_pc", "YN_pa"]
    spans = [("1963-70", 1963, 1970), ("1970-80", 1970, 1980), ("1980-90", 1980, 1990),
             ("1990-2000", 1990, 2000), ("2000-10", 2000, 2010), ("2010-19", 2010, 2019),
             ("2019-20", 2019, 2020), ("2020-23", 2020, 2023)]
    rows = []
    for lab, a, z in spans:
        dd = (ann.loc[z, cols] - ann.loc[a, cols]) / (z - a)
        rows.append(dict(period=lab, years=z - a, **dd.to_dict()))
    for lab, a, z in (("1963-2000 total", 1963, 2000), ("2000-2023 total", 2000, 2023),
                      ("1963-2023 total", 1963, 2023)):
        dd = ann.loc[z, cols] - ann.loc[a, cols]
        rows.append(dict(period=lab, years=z - a, **dd.to_dict()))
    p = pd.DataFrame(rows).round(2)
    p.to_csv(TABLES / "decomp_periods_1963_2023.csv", index=False)
    return p, ratio, shift


if __name__ == "__main__":
    p, ratio, shift = periods()
    print(f"60-64 share of 60+ employment in 1989: {ratio:.4f}; hours link shift at 2000: {100*shift:.2f} log points")
    print(p.to_string(index=False))
