# Replication package for "Living Longer, Working Longer: Population Aging and Korea's Growth in GDP per Capita, 1963–2070"

Minsung Park, Dohyun Ju, Youngin Gwon, Gehna Prasad. Topics in Macroeconomics, Yonsei GSIS, Fall 2026.

This package has the data, the code, and the outputs needed to reproduce every table and figure in the paper. The code is all Python. The quantitative model ports the steady-state block of the Fortran code in the replication package for Hur (2023, *International Economic Review*) and drops the epidemic block. The full run takes about 20 minutes on a laptop.

## Directory structure

```
├── run_all.py                    runs every step below, in order
├── requirements.txt              Python packages
├── code/
│   ├── common.py                 paths, constants, data loaders, cohort-shift formula (eq. 2)
│   ├── decomp_past.py            Table 1, Figure 2: growth accounting 1963–2023
│   ├── decomp_future.py          Table 2: demographic projection 2023–2070
│   ├── model.py                  life-cycle model: household (EGM), distribution, equilibrium, calibration
│   ├── run_model.py              calibrates the model and solves every scenario (Tables 3–5, Table C1)
│   ├── figures.py                Figures 1–3
│   └── make_tables.py            writes the tables in LaTeX format (output/tables/tex/)
├── data/raw/                     raw inputs (see Data availability)
├── output/tables/                CSV results + tex/ (LaTeX tables)
└── output/figures/               PNG figures
```

## Computational requirements

* Python 3.10 or later, with `numpy`, `scipy`, `pandas`, `matplotlib`, and `openpyxl` (see `requirements.txt`). Tested with Python 3.13, numpy 2, and scipy 1.18 on Linux.
* No downloads at run time. All inputs are in `data/raw/`.
* Run time: decompositions and figures take under 1 minute. The model takes about 20 minutes: 3 calibrations and about 30 steady states, at 10 seconds to 4 minutes each.

## Instructions

```sh
pip install -r requirements.txt
python run_all.py              # everything (about 20 min)
python run_all.py --no-model   # decompositions + figures only, reusing output/tables/model_*.csv
```

| Paper exhibit | Script | Output |
|---|---|---|
| Table 1 (sources of growth 1963–2023) | `decomp_past.py` | `output/tables/decomp_periods_1963_2023.csv` |
| Table 2 (projection 2023–2070) | `decomp_future.py` | `output/tables/future_decomp.csv`, `future_population.csv` |
| Table 3 (calibration) | `run_model.py` | `output/tables/model_calibration.csv` |
| Tables 4–5 (model scenarios, sensitivity) | `run_model.py` | `output/tables/model_decomp.csv`, `model_scenarios.csv` |
| Table C1 (Japan) | `run_model.py` | same files, rows `JP_*` |
| Figures 1–3 | `figures.py` | `output/figures/*.png` |
| Annual 2000–2023 decomposition (appendix) | `decomp_past.py` | `output/tables/decomp_annual_2000_2023.csv` |

## The model and how it relates to Hur (2023)

`model.py` solves a stationary equilibrium of the economic block of Hur (2023). The table below shows what we kept from Hur's model and code, and what we changed. File references are to Hur's package, `src/main/`.

| Element | Hur (2023) code | This package |
|---|---|---|
| Ages | 3 stages (`jmax = 3`), stochastic ageing `psi_j` | 6 brackets (25–34 … 70+), `psi_j = 1/(mu_j e25)` from Korean data |
| Period | 14 days | 1 year |
| Income shocks | Rouwenhorst, 7 states, rho = 0.94, sigma = 0.19, mean normalised to 1 (`toolkit.f90`, `test_aux.f90`) | same |
| Preferences | CRRA sigma = 2, disutility phi l^(1+nu)/(1+nu), nu = 2 | same; no inside/outside split, no fixed cost of not working |
| Hours | grid on [0, 0.8] (`lmax`) | continuous on [0, 0.8] |
| Bequests | to 15% of newborns (`bequestmode = 1`, `hikfrac`) | same |
| Pension | s = 30% of earnings per worker, financed by labour tax tau | same (Regime I); Regime II fixes tau instead |
| Household solution | value-function iteration on savings-rate and labour grids | endogenous grid method with intratemporal hours FOC |
| Calibration | beta, phi, s, tau, bequest jointly (`getf2`) | beta, phi to K/Y and hours; s, tau, bequest in equilibrium |
| Epidemic, health states, mitigation policy | yes | dropped |

## Data availability and provenance

All data are public. Everything was downloaded on 8 November 2026 (workbook) and 11 December 2026 (WPP broad age groups).

| File | Contents | Source |
|---|---|---|
| `data/raw/aging_data_2000_onward.xlsx` | Team workbook. Population by age 2000–2050; e25; PWT 11.0 macro series 1995–2023; employment, hours and hourly-wage efficiency by age 2000–2025; NPS pension figures. The `Sources` sheet lists the link for every series. | UN WPP 2024 (`wpp2024` R package files); PWT 11.0 via FRED; OECD LFS; ILOSTAT; KLI Labor Statistics 2024 Table III-10; KOSIS DT_118N_LCE0004; MHLW BSWS 2024 (Japan) |
| `data/raw/wpp2024_korea_broad_age_owid.csv` | Korea population: total, 25–64, under 25, under 15, under 5 (1 July). Rows for 1963–2001 (selected years) and 2050–2071. | UN WPP 2024 medium variant, via Our World in Data grapher `population-by-age-group-with-projections` |
| `data/raw/longrun_decomp_1963_2000_per_adult.csv` | Period averages 1963–2000 of the hours, capital and productivity terms, chain-linked to the 2000–2023 series at 2000 (Option B in the team note "Long-run GDP decomposition: two options", 11 Dec 2026) | Built from PWT 11.0 (`rgdpna`, `rnna`, `avh`), ILOSTAT/Statistics Korea EAPS employment by age (1963+), and UN WPP 2024 |

**Note on the 1963–2000 inputs.** The working-age-share term for 1963–2000 is recomputed here from WPP 2024, for both denominators. It matches the team build to two decimals. The hours, capital and productivity terms before 2000 come in as period averages from the team build, because the raw PWT and ILOSTAT files for 1963–1999 are not in this package. To make the package fully self-contained, add those raw files to `data/raw/` (from `output/decomp_korea_longrun` in the team folder) together with the script that builds them. The 2000–2023 terms are recomputed from the workbook and match the final presentation exactly (−14.73, −15.98, +11.40, +66.97; Y/N +47.66).

## References

Hur, S. (2023). The distributional effects of COVID-19 and optimal mitigation policies. *International Economic Review*, 64(1), 261–294.
