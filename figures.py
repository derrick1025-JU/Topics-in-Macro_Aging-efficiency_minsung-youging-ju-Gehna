"""Figures for the paper. Reads the CSVs written by the other scripts."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import FIGURES, TABLES

C = {"share": "#257de0", "hours": "#f47230", "capital": "#00b894", "prod": "#f2a600",
     "total": "#1a1a1a", "grid": "#e6e6e6", "text": "#333333", "muted": "#777777"}
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 9,
                     "axes.edgecolor": "#999999", "axes.labelcolor": C["text"],
                     "xtick.color": C["text"], "ytick.color": C["text"],
                     "axes.spines.top": False, "axes.spines.right": False})
LABELS = {"share": "Working-age share", "hours": "Hours per working-age person",
          "capital": "Capital-output ratio", "prod": "Productivity (residual)"}


def stacked(ax, x, parts, width=0.7):
    """Stacked bars with positive and negative parts stacked separately."""
    pos = np.zeros(len(x)); neg = np.zeros(len(x))
    for k, v in parts.items():
        v = np.asarray(v, float)
        b = np.where(v >= 0, pos, neg)
        ax.bar(x, v, width, bottom=b, color=C[k], label=LABELS[k],
               edgecolor="white", linewidth=1.0)
        pos += np.where(v >= 0, v, 0); neg += np.where(v < 0, v, 0)


def fig_past_future():
    p = pd.read_csv(TABLES / "decomp_periods_1963_2023.csv")
    p = p[~p.period.str.contains("total") & ~p.period.isin(["2019-20", "2020-23"])]
    f = pd.read_csv(TABLES / "future_decomp.csv")
    f = f[(f.profile == "today") & (f.case == "composition")].set_index("year")
    # convert cumulative-from-2023 to decade averages
    yrs = [2023, 2030, 2040, 2050, 2060, 2070]
    cum = {k: [0.0] + [f.loc[y, c] for y in yrs[1:]] for k, c in
           (("share", "share_pc"), ("hours", "hours"), ("prod", "eff"))}
    fut = {k: [(cum[k][i + 1] - cum[k][i]) / (yrs[i + 1] - yrs[i]) for i in range(5)] for k in cum}
    labels = list(p.period) + ["2023-30", "2030-40", "2040-50", "2050-60", "2060-70"]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    n = len(p)
    stacked(ax, x[:n], {"share": p.share_pc, "hours": p.hours, "capital": p.capital, "prod": p["prod"]})
    ax.plot(x[:n], p.YN_pc, "o", color=C["total"], ms=5, label="GDP per capita (total)", zorder=5)
    ax.bar(x[n:], fut["share"], 0.7, color=C["share"], alpha=0.55, edgecolor="white")
    pos = np.zeros(5)
    ax.bar(x[n:], fut["hours"], 0.7, bottom=np.minimum(fut["share"], 0), color=C["hours"], alpha=0.55, edgecolor="white")
    ax.axvline(n - 0.5, color=C["muted"], lw=0.8, ls="--")
    ax.text(n - 0.35, 1.2, "Projection:\ndemography only,\n2023 behaviour fixed",
            fontsize=7.5, color=C["muted"], va="bottom")
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels(labels, rotation=35, ha="right")
    ax.set_ylabel("Contribution, log points per year")
    ax.yaxis.grid(True, color=C["grid"], lw=0.6); ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=3)
    fig.set_size_inches(6.5, 3.9)
    fig.tight_layout(); fig.savefig(FIGURES / "fig1_growth_accounting_1963_2070.png", dpi=300)
    plt.close(fig)


def fig_share_path():
    p = pd.read_csv(TABLES / "decomp_periods_1963_2023.csv")
    f = pd.read_csv(TABLES / "future_population.csv").set_index("year")
    fig, ax = plt.subplots(figsize=(6.5, 2.6))
    pre = p[~p.period.str.contains("total")]
    ends = [1963] + [int(s.split("-")[0][:4]) + 0 for s in pre.period]
    # cumulative working-age share term since 1963 (per capita) and projection
    cum = np.concatenate([[0], np.cumsum(pre.share_pc * pre.years)])
    yrs = [1963, 1970, 1980, 1990, 2000, 2010, 2019, 2020, 2023]
    base = cum[-1]
    fy = [2023, 2030, 2040, 2050, 2060, 2070]
    share = f.NW / f.N_total
    proj = base + 100 * np.log(share.loc[fy] / share.loc[2023])
    ax.plot(yrs, cum, "-o", color=C["share"], ms=3.5, lw=2, label="Data (WPP 2024 estimates)")
    ax.plot(fy, proj, "--o", color=C["share"], ms=3.5, lw=2, alpha=0.7, label="WPP 2024 medium projection")
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_ylabel("Cumulative log points\nsince 1963")
    ax.yaxis.grid(True, color=C["grid"], lw=0.6); ax.set_axisbelow(True)
    ax.annotate(f"peak +{cum[-3]:.0f}", (2019, cum[-3]), textcoords="offset points", xytext=(-10, 6), fontsize=7.5)
    ax.annotate(f"{proj.iloc[-1]:.0f} by 2070", (2070, proj.iloc[-1]), textcoords="offset points", xytext=(-40, -12), fontsize=7.5)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    fig.tight_layout(); fig.savefig(FIGURES / "fig2_working_age_share_term.png", dpi=300)
    plt.close(fig)


def fig_model():
    d = pd.read_csv(TABLES / "model_decomp.csv").set_index("name")
    cases = [("B_longer_retirement", "B: live longer"), ("C_both", "C: live longer\n+ work to 69"),
             ("K2050", "Korea 2050\nage structure"), ("K2050_work_to_69", "Korea 2050\n+ work to 69")]
    x = np.arange(len(cases)); w = 0.36
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    a = [d.loc[c, "Y_per_adult"] for c, _ in cases]
    b = [d.loc["s10_" + c, "Y_per_adult"] for c, _ in cases]
    ax.bar(x - w / 2, a, w, color=C["share"], label="Today's age-efficiency profile", edgecolor="white")
    ax.bar(x + w / 2, b, w, color=C["hours"], label="Health shift, s = 10", edgecolor="white")
    for xi, v in zip(x - w / 2, a):
        ax.text(xi, v + (0.6 if v >= 0 else -0.6), f"{v:+.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.5)
    for xi, v in zip(x + w / 2, b):
        ax.text(xi, v + (0.6 if v >= 0 else -0.6), f"{v:+.1f}", ha="center", va="bottom" if v >= 0 else "top", fontsize=7.5)
    ax.axhline(0, color="#999999", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in cases])
    ax.set_ylabel("GDP per adult vs. baseline,\nlog points")
    lo = min(min(a), min(b)); ax.set_ylim(lo - 4, max(max(a), max(b), 0) + 4)
    ax.yaxis.grid(True, color=C["grid"], lw=0.6); ax.set_axisbelow(True)
    ax.legend(fontsize=7.5, frameon=False, loc="lower left")
    fig.tight_layout(); fig.savefig(FIGURES / "fig3_model_scenarios.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    fig_past_future(); fig_share_path(); fig_model()
