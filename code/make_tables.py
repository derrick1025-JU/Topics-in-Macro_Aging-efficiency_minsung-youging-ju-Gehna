"""Write the LaTeX tables that the paper \\input's (output/tables/tex/)."""
import pandas as pd

from common import TABLES

TEX = TABLES / "tex" if TABLES.name == "tables" else TABLES
TEX.mkdir(exist_ok=True)


def f(x, d=2, sign=True):
    if pd.isna(x):
        return ""
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    return s.replace("-", "$-$")


def write(name, body):
    (TEX / name).write_text(body)


def table_past():
    p = pd.read_csv(TABLES / "decomp_periods_1963_2023.csv")
    lines = []
    for _, r in p.iterrows():
        tot = "total" in r.period
        lab = r.period.replace(" total", "").replace("-", "--")
        if tot:
            lab = r"\textit{" + lab + r", cumulative}"
        cells = [f(r.share_pc), f(r.hours), f(r.capital), f(r["prod"]), f(r.YN_pc), f(r.share_pa), f(r.YN_pa)]
        if r.period == "1963-2000 total":
            lines.append(r"\midrule")
        lines.append(lab + " & " + " & ".join(cells) + r" \\")
    write("tab_past.tex", "\n".join(lines))


def table_future():
    d = pd.read_csv(TABLES / "future_decomp.csv")
    names = {("today", "composition"): "Today's profile (fixed)",
             ("s5", "composition"): "Health shift $s=5$ (fixed)",
             ("s10", "composition"): "Health shift $s=10$ (fixed)",
             ("s5", "shift_realised"): "Today $\\rightarrow$ $s=5$ by target year",
             ("s10", "shift_realised"): "Today $\\rightarrow$ $s=10$ by target year"}
    lines = []
    for y in (2050, 2070):
        lines.append(r"\multicolumn{9}{l}{\textit{2023 $\rightarrow$ " + str(y) + r"}} \\")
        for key, lab in names.items():
            r = d[(d.profile == key[0]) & (d.case == key[1]) & (d.year == y)].iloc[0]
            lines.append(f"\\quad {lab} & {f(r.share_pc,1)} & {f(r.hours,1)} & {f(r.eff,1)} & {f(r.YN_pc,1)} & ({f(r.YN_pc_per_year)}) & {f(r.YN_NW,1)} & {f(r.share_pa,1)} & {f(r.YN_pa,1)} \\\\")
        if y == 2050:
            lines.append(r"\addlinespace")
    write("tab_future.tex", "\n".join(lines))


def model_tables():
    dec = pd.read_csv(TABLES / "model_decomp.csv").set_index("name")
    lev = pd.read_csv(TABLES / "model_scenarios.csv").set_index("name")
    cols = ["baseline", "A_work_to_69", "B_longer_retirement", "C_both", "K2050", "K2050_work_to_69"]
    rows = [("Worker share, $N^W/N$", "worker_share"), ("Hours per worker, $H/N^W$", "hours_per_worker"),
            ("Efficiency per hour, $L/H$", "efficiency"), ("Capital term, $(K/Y)^{\\alpha/(1-\\alpha)}$", "capital"),
            ("Output per worker, $Y/N^W$", "Y_per_worker"), ("\\textbf{Output per adult, $Y/N$}", "Y_per_adult")]
    lines = []
    for lab, k in rows:
        lines.append(lab + " & " + " & ".join(
            ("\\textbf{" + f(dec.loc[c, k]) + "}") if "textbf" in lab else f(dec.loc[c, k]) for c in cols) + r" \\")
    lines.append(r"\midrule")
    lines.append("Labour-income tax $\\tau$ (\\%) & " + " & ".join(f(100 * lev.loc[c, "tau"], 1, False) for c in cols) + r" \\")
    lines.append("Pension per retiree (baseline = 100) & " + " & ".join(f(dec.loc[c, "pension_index"], 1, False) for c in cols) + r" \\")
    lines.append("Interest rate $r$ (\\%) & " + " & ".join(f(100 * lev.loc[c, "r"], 2, False) for c in cols) + r" \\")
    lines.append("Capital-output ratio $K/Y$ & " + " & ".join(f(lev.loc[c, "K_Y"], 2, False) for c in cols) + r" \\")
    lines.append("Weekly hours per person 25--64 & " + " & ".join(f(lev.loc[c, "hours_2564_weekly"], 1, False) for c in cols) + r" \\")
    write("tab_model.tex", "\n".join(lines))

    # sensitivity: efficiency profile and fiscal regime
    scen = [("A_work_to_69", "A: work to 69"), ("B_longer_retirement", "B: live longer"),
            ("C_both", "C: live longer, work to 69"), ("K2050", "Korea 2050 age structure"),
            ("K2050_work_to_69", "Korea 2050, work to 69")]
    lines = []
    for k, lab in scen:
        reg2 = f(dec.loc["II_" + k, "Y_per_adult"]) if "II_" + k in dec.index else "--"
        pen2 = f(dec.loc["II_" + k, "pension_index"], 1, False) if "II_" + k in dec.index else "--"
        lines.append(f"{lab} & {f(dec.loc[k,'Y_per_adult'])} & {f(dec.loc['s5_'+k,'Y_per_adult'])} & "
                     f"{f(dec.loc['s10_'+k,'Y_per_adult'])} & {reg2} & {pen2} \\\\")
    write("tab_sensitivity.tex", "\n".join(lines))

    # Japan appendix
    jc = ["JP_baseline", "JP_A_work_to_69", "JP_B_longer_retirement", "JP_C_both"]
    lines = []
    for lab, k in rows:
        lines.append(lab.replace("\\textbf{", "").replace("}", "", 1) if "textbf" in lab else lab)
        lines[-1] += " & " + " & ".join(f(dec.loc[c, k]) for c in jc) + r" \\"
    lines.append(r"\midrule")
    lines.append("Labour-income tax $\\tau$ (\\%) & " + " & ".join(f(100 * lev.loc[c, "tau"], 1, False) for c in jc) + r" \\")
    lines.append("Capital-output ratio $K/Y$ & " + " & ".join(f(lev.loc[c, "K_Y"], 2, False) for c in jc) + r" \\")
    write("tab_japan.tex", "\n".join(lines))

    # model fit (baseline Korea and Japan)
    b, j = lev.loc["baseline"], lev.loc["JP_baseline"]
    cal = pd.read_csv(TABLES / "model_calibration.csv").set_index("profile")
    write("calib_values.tex",
          f"\\newcommand{{\\betaKR}}{{{cal.loc['today','beta']:.4f}}}\n"
          f"\\newcommand{{\\phiKR}}{{{cal.loc['today','phi']:.1f}}}\n"
          f"\\newcommand{{\\betaJP}}{{{cal.loc['japan','beta']:.4f}}}\n"
          f"\\newcommand{{\\phiJP}}{{{cal.loc['japan','phi']:.1f}}}\n"
          f"\\newcommand{{\\betaSten}}{{{cal.loc['s10_','beta']:.4f}}}\n"
          f"\\newcommand{{\\phiSten}}{{{cal.loc['s10_','phi']:.1f}}}\n"
          f"\\newcommand{{\\tauKR}}{{{100*b.tau:.1f}}}\n"
          f"\\newcommand{{\\tauJP}}{{{100*j.tau:.1f}}}\n"
          f"\\newcommand{{\\giniW}}{{{b.gini_wealth:.2f}}}\n"
          f"\\newcommand{{\\zeroW}}{{{100*b.zero_wealth:.1f}}}\n"
          f"\\newcommand{{\\LHmodel}}{{{b.L_H:.3f}}}\n")


if __name__ == "__main__":
    table_past()
    table_future()
    model_tables()
    print("LaTeX tables written to", TEX)
