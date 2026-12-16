# Replication package for "Living Longer, Working Longer: Population Aging and Korea's Growth in GDP per Capita, 1963–2070"

Minsung Park, Dohyun Ju, Youngin Gwon, Gehna Prasad. Topics in Macroeconomics, Yonsei GSIS, Fall 2026.

This package reproduces every table and figure in the paper from the raw data with one command. It has three parts:

* a growth-accounting decomposition of Korea's GDP per capita for 1963–2023,
* a demographic projection to 2070,
* a life-cycle heterogeneous-agent model that ports the steady-state block of the Fortran replication code for Hur (2023, *International Economic Review*) to Python and drops the epidemic block.

The final paper is in `paper/`: [PDF](paper/Topics%20in%20Macroeconomics_Final%20Paper_Living%20Longer,%20Working%20Longer.pdf) and [Markdown](paper/Topics%20in%20Macroeconomics_Final%20Paper_Living%20Longer,%20Working%20Longer.md).

## Directory structure

```
├── README.md
├── run_all.py                    runs every step below, in order
├── requirements.txt              Python packages
├── paper/                        final paper (PDF and Markdown)
├── code/
│   ├── common.py                 paths, constants, data loaders, cohort-shift formula (eq. 2)
│   ├── decomp_past.py            Table 1, Figures 1–2: growth accounting 1963–2023, built from raw data
│   ├── decomp_future.py          Table 2: demographic projection 2023–2070 (+ Statistics Korea robustness)
│   ├── model.py                  life-cycle model: households (EGM), distribution, equilibrium, calibration
│   ├── run_model.py              calibrates the model and solves every scenario (Tables 3–5, Table C1)
│   ├── figures.py                Figures 1–3
│   └── make_tables.py            writes the tables in LaTeX format (output/tables/tex/)
├── data/
│   └── raw/                      raw inputs, values unchanged from the downloads (see Data availability)
└── output/
    ├── tables/                   CSV results (and tex/ for LaTeX versions)
    └── figures/                  PNG figures
```

## Computational requirements

* Python 3.10 or later, with `numpy`, `scipy`, `pandas`, `matplotlib` and `openpyxl` (see `requirements.txt`). Tested with Python 3.13 on Linux and Python 3.12 on Windows.
* No downloads at run time. Every input is in `data/raw/`.
* Run time: about 1 minute for the decompositions and figures. The model takes about 8–25 minutes, depending on the computer: 4 calibrations and 27 steady states.

## Instructions

Clone the repository, or choose **Code → Download ZIP** and extract it. From the top folder of the package (the one containing this README):

```sh
pip install -r requirements.txt
python run_all.py              # everything, including the model
python run_all.py --no-model   # decompositions, figures and tables only (about 1 minute);
                               # reuses the model results already in output/tables/
```

All outputs are written to `output/tables/` and `output/figures/`. The files shipped in `output/` were produced by `python run_all.py`, and rerunning it reproduces them.

| Paper exhibit | Script | Output file(s) |
|---|---|---|
| Table 1: sources of growth 1963–2023 | `decomp_past.py` | `decomp_periods_1963_2023.csv` (annual: `decomp_annual_1963_2023.csv`) |
| Figure 1: contributions by period 1963–2070 | `figures.py` | `fig1_growth_accounting_1963_2070.png` |
| Figure 2: cumulative working-age-share term | `figures.py` | `fig2_working_age_share_term.png` |
| Table 2: projection 2023–2070 | `decomp_future.py` | `future_decomp.csv`, `future_population.csv`, `tex/tab_future.tex` |
| Appendix B: Statistics Korea robustness | `decomp_future.py` | `future_decomp_kostat.csv` |
| Table 3: calibration | `run_model.py` | `model_calibration.csv`, `model_scenarios.csv` |
| Tables 4–5: model scenarios and sensitivity | `run_model.py` | `model_decomp.csv`, `model_scenarios.csv` |
| Figure 3: model scenarios | `figures.py` | `fig3_model_scenarios.png` |
| Table C1: Japan | `run_model.py` | rows `JP_*` of `model_decomp.csv` |

## The model and how it relates to Hur (2023)

`model.py` solves a stationary equilibrium of the economic block of Hur (2023). File references in the table are to `src/main/` in Hur's replication package.

| Element | Hur (2023) code | This package |
|---|---|---|
| Ages | 3 stages (`jmax = 3`), stochastic ageing `psi_j` | 6 brackets (25–34 … 70+), `psi_j = 1/(mu_j e25)` from Korean data |
| Period | 14 days | 1 year |
| Income shocks | Rouwenhorst, 7 states, rho = 0.94, sigma = 0.19, mean normalised to 1 (`toolkit.f90`, `test_aux.f90`) | same |
| Preferences | CRRA sigma = 2, disutility phi l^(1+nu)/(1+nu), nu = 2 | same; no inside/outside split, no fixed cost of not working |
| Hours | grid on [0, 0.8] (`lmax`) | continuous on [0, 0.8] |
| Bequests | to 15% of newborns (`bequestmode = 1`, `hikfrac`) | same |
| Pension | s = 30% of earnings per worker, financed by labour tax tau | same (Regime I); Regime II fixes tau instead |
| Household solution | value-function iteration on savings-rate and labour grids | endogenous grid method with intratemporal hours condition |
| Calibration | beta, phi, s, tau, bequest jointly (`getf2`) | beta, phi to K/Y and hours; s, tau, bequest in equilibrium |
| Epidemic, health states, mitigation policy | yes | dropped |

## Data availability and provenance

All data are public. Every file in `data/raw/` holds the original values as downloaded. The scripts do all filtering and aggregation.

| File | Contents | Source (accessed) |
|---|---|---|
| `aging_data_2000_onward.xlsx` | Team workbook, 2000 onward. Population by age bracket 2000–2050 and life expectancy at 25 (UN WPP 2024); PWT 11.0 macro series; employment by age (OECD LFS); weekly hours by age (ILOSTAT); hourly-wage efficiency by age (KLI 2024, KOSIS 2025; Japan MHLW 2024). The `Sources` sheet gives the link for every series. | 8 Nov 2026 |
| `wpp2024_pop1jan_5yr_korea_1963_2024.csv` | UN World Population Prospects 2024, population on 1 January by 5-year age group, Korea, 1963–2024 (thousands) | `WPP2024_Population1JanuaryByAge5GroupSex_Medium.csv.gz`, population.un.org/wpp (11 Dec 2026) |
| `ilostat_emp_by_age_korea.csv` | ILOSTAT `EMP_TEMP_SEX_AGE_NB_A`, employment by sex and age, Korea, all years (thousands). Source: Statistics Korea Economically Active Population Survey | rplumber.ilo.org (11 Dec 2026) |
| `pwt110_korea_1963_2023.csv` | Penn World Table 11.0, Korea, 1963–2023, all variables (`rgdpna`, `rnna`, `avh`, …) | rug.nl/ggdc/productivity/pwt (4 Nov 2026) |
| `wpp2024_korea_broad_age_owid.csv` | Legacy UN WPP 2024 broad-age-group extract (1 July), retained for reference; no longer used by the projection scripts. | Our World in Data grapher `population-by-age-group-with-projections` (11 Dec 2026) |
| `wpp2024_korea_age5_1950_2101_jan1.csv` | Korea extract from UN WPP 2024 population on 1 January by five-year age group, medium variant, 1950–2101 (thousands). Used to aggregate the 2061 and 2071 age groups directly for the 2060 and 2070 projections. | `WPP2024_Population1JanuaryByAge5GroupSex_Medium.csv.gz`, population.un.org/wpp (11 Dec 2026) |
| `kostat_population_projection_2022_2072.xlsx` | Statistics Korea, population projections 2022–2072 (published December 2023), medium variant, by sex and 5-year age, 1 July (persons). KOSIS table `DT_1BPA001`. | kosis.kr (3 Dec 2026) |

**Construction notes.** (1) Population on 1 January of year *t*+1 is used as the end-of-year-*t* population. (2) ILOSTAT has no separate 60–64 employment before 1989. For 1963–1988, employment aged 60+ (15+ minus 15–59) is split between 60–64 and 65+ using the 1989 ratio (0.515). (3) Hours of ages 25–64 for 2000–2023 come from the team workbook (employment × weekly hours by age × 52). For 1963–1999 they are employment aged 25–64 × PWT average annual hours, chain-linked to the 2000–2023 series at 2000. (4) For 2060 and 2070, five-year WPP age groups on 1 January 2061 and 2071 are aggregated directly into the four 10-year working-age brackets; no cohort-aging approximation or rescaling is used. The Statistics Korea projection, which gives these brackets directly, serves as a robustness check.

## Reference

Hur, S. (2023). The distributional effects of COVID-19 and optimal mitigation policies. *International Economic Review*, 64(1), 261–294.
