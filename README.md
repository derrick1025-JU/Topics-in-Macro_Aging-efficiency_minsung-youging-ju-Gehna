# Replication package for "Living Longer, Working Longer: Population Aging and Korea's Growth in GDP per Capita, 1963-2070"

Minsung Park, Dohyun Ju, Youngin Gwon, and Gehna Prasad. Topics in Macroeconomics, Yonsei GSIS, Fall 2026.

## Download and run

The current bundle is [`Package for korea-aging-replication.zip`](Package%20for%20korea-aging-replication.zip). Extract it once; it contains the final paper (PDF and Markdown) and the runnable [`korea-aging-replication.zip`](inside-the-bundle) package. Extract that inner ZIP, then run the commands below from its top-level folder (the folder containing `run_all.py` and this package's README):

```sh
python -m pip install -r requirements.txt
python run_all.py
```

The full run reproduces the tables and figures, including the life-cycle model. It takes about 20 minutes on the tested setup. To rerun the decompositions and figures without solving the model again, use `python run_all.py --no-model`; this reuses the model output tables shipped in the package. Python 3.10 or later is required. The tested dependencies are listed in `requirements.txt`. No data are downloaded at run time.

Generated tables are written to `output/tables/` and figures to `output/figures/`.

## What the package reproduces

| Paper exhibit | Script | Main output |
|---|---|---|
| Table 1: sources of growth, 1963-2023 | `decomp_past.py` | `decomp_periods_1963_2023.csv`, `decomp_annual_1963_2023.csv` |
| Figures 1-2: historical decomposition and working-age-share contribution | `figures.py` | `fig1_growth_accounting_1963_2070.png`, `fig2_working_age_share_term.png` |
| Table 2: population-aging projection, 2023-2070 | `decomp_future.py` | `future_decomp.csv`, `future_population.csv`, `tex/tab_future.tex` |
| Appendix B: Statistics Korea projection robustness | `decomp_future.py` | `future_decomp_kostat.csv` |
| Table 3: Korea model calibration | `run_model.py` | `model_calibration.csv` |
| Table 4: model scenarios | `run_model.py` | `model_decomp.csv`, `model_scenarios.csv` |
| Table 5: sensitivity and fiscal regimes | `run_model.py` | `model_decomp.csv`, `model_scenarios.csv` |
| Figure 3: model scenarios | `figures.py` | `fig3_model_scenarios.png` |
| Appendix C, Table C1: Japan | `run_model.py` | Japan rows in `model_decomp.csv` |

## Projection method and inputs

The projection holds 2023 age-specific employment rates and hours per worker fixed, and applies the paper's three age-efficiency profiles to UN World Population Prospects 2024 (WPP), medium variant. For 2060 and 2070, the code directly aggregates WPP five-year age groups from 1 January 2061 and 2071 into the four 10-year working-age brackets. It does not age the 2050 cohorts forward or rescale them. This is the method reported in Section 2.2 and used for Table 2.

The package includes the inputs needed to run offline. In particular, `data/raw/wpp2024_korea_age5_1950_2101_jan1.csv` is the Korea extract used for the direct WPP aggregation; `data/raw/kostat_population_projection_2022_2072.xlsx` supplies the Appendix B robustness check. The package README lists the other data files, sources, construction notes, and model details. The legacy `wpp2024_korea_broad_age_owid.csv` is retained for reference and is not used by the current projection code.

The model is a stationary life-cycle heterogeneous-agent model based on the economic block of Hur (2023); its assumptions and differences from the original code are documented in the package README.

## Reference

Hur, S. (2023). The distributional effects of COVID-19 and optimal mitigation policies. *International Economic Review*, 64(1), 261-294.
