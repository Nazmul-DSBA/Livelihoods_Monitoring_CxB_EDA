# Livelihoods Monitoring EDA for Donor / UN Reporting
### Rohingya camps and host community, Cox's Bazar, Bangladesh

![python](https://img.shields.io/badge/python-3.10%2B-blue) ![license](https://img.shields.io/badge/license-MIT-green) ![data](https://img.shields.io/badge/data-synthetic-orange)

An end-to-end exploratory data analysis (EDA) of household monitoring data, structured the way an M&E analyst prepares evidence for donors and UN partners: sampling-frame based coverage analysis, sex- and age-disaggregated beneficiary (BNF) counting, food security (FCS), market access, livelihoods, GPS quality control, and GIS-ready outputs for QGIS and Power BI.

> **Synthetic data notice.** Locations are real place names with approximate centroids, but every household, count, score and coordinate is generated (`src/generate_synthetic_data.py`, seed 2026). No real beneficiary data is included, and results must not be read as real programme findings.

## Questions answered
| # | Question | Where to look |
|---|---|---|
| 1 | Geographic distribution of monitoring records | `fig01`, `fig11`, `reports/tables/geographic_*.csv` |
| 2 | Camp vs host-community coverage | `fig03`, `coverage_by_population.csv`, `camp_vs_host_indicators.csv` |
| 3 | Locations with insufficient monitoring data | `fig04`, `insufficient_locations.csv` |
| 4 | Market access vs food security | `fig06`, `market_access_*.csv` |
| 5 | BNF counting and age segregation | `fig08`, `bnf_summary.csv`, `bnf_age_sex_*.csv` |
| 6 | Income generation, cultivated area, crop yield | `fig09`, `camp_vs_host_indicators.csv` |
| 7 | GPS accuracy and QA; GPS integration with QGIS / Power BI | `fig07`, `gis/`, `docs/qgis_guide.md`, `docs/powerbi_guide.md` |

## Key findings (from the synthetic run)
| Finding | Evidence |
|---|---|
| **1,261 beneficiary households / 6,568 individuals** monitored in 22 locations (12 camps, 10 host unions) after removing 10 duplicate submissions and counting 126 re-visits once | `bnf_summary.csv` |
| Headline coverage looks balanced (camps **76 %**, host **79 %** of target) but **Teknaf camps reach only 37 % vs 86 % in Ukhia camps** | `fig03` |
| **10 of 22 locations have insufficient data; 6 are critical gaps** (Camp 17 has no records at all). All critical gaps are *Difficult* access areas | `fig04`, `fig11` |
| Monitoring is concentrated in the northern Ukhia camps: its centre of gravity sits **3.2 km north** of the caseload's | `fig01` |
| Camp households have lower FCS (mean 35.5 vs 40.1), lower income per person (median USD 7.7 vs 21.6) and cultivate far less land | `camp_vs_host_indicators.csv` |
| Market distance and FCS: pooled rho = **-0.11**, but **-0.41 (host)** and **-0.17 (camp)**; adding a camp indicator doubles the distance effect (-0.8 to **-1.8 FCS points per km**) - an example of confounding | `fig06`, `market_access_models.csv` |
| **9 % of visits are unusable for GPS mapping**; enumerator E07 accounts for most unreliable interviews (69 % of their visits straight-lined or under 10 minutes) | `fig07`, `enumerator_quality.csv` |

The full auto-generated brief with recommendations is in [`reports/donor_eda_summary.md`](reports/donor_eda_summary.md).

![Coverage map](reports/figures/fig11_location_coverage_map.png)
![Locations with insufficient data](reports/figures/fig04_insufficient_locations.png)
![Market access and food security](reports/figures/fig06_market_access_vs_fcs.png)

## Repository structure
```
coxsbazar-livelihoods-monitoring-eda/
├── README.md  LICENSE  Makefile  requirements.txt  .gitignore
├── .github/workflows/ci.yml        # tests + full pipeline on every push
├── src/
│   ├── config.py                   # every threshold and rule in one place
│   ├── generate_synthetic_data.py  # sampling frame + messy raw monitoring visits
│   ├── clean.py                    # cleaning, QA flags, decision log
│   ├── indicators.py               # FCS, BNF tables, coverage and status
│   ├── analysis.py                 # the donor questions (stats + tables)
│   ├── geo.py                      # haversine, GeoJSON/CSV export, Leaflet map
│   ├── quality.py                  # data-quality and enumerator summaries
│   ├── plots.py                    # all figures
│   └── run_pipeline.py             # one command: raw -> clean -> analysis -> outputs
├── notebooks/01_donor_reporting_eda.ipynb   # narrated analysis with outputs
├── tests/test_core.py              # unit tests (FCS, thresholds, geo, OLS, cleaning)
├── data/raw/                       # location_reference.csv, monitoring_records_raw.csv
├── data/processed/                 # clean household-level file
├── gis/                            # GeoJSON + CSV layers (EPSG:4326) for QGIS / Power BI
├── reports/                        # figures/, tables/, maps/monitoring_map.html, decision_log.csv, donor brief
└── docs/                           # methodology, data dictionary, QGIS guide, Power BI guide
```

## Quick start (macOS / Linux)
```bash
git clone <your-repo-url> && cd coxsbazar-livelihoods-monitoring-eda
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q                      # 21 tests
python -m src.run_pipeline               # rebuilds figures, tables, GIS layers, brief
jupyter notebook notebooks/01_donor_reporting_eda.ipynb
```
`python -m src.run_pipeline --regenerate` rebuilds the synthetic raw data first. `make setup | run | test` are shortcuts.

## Method highlights
* **Sampling-frame join.** Coverage is computed from a reference table of registered households and monitoring targets, so locations with zero records are not silently dropped.
* **Unit of analysis.** Unique household, latest visit, so re-visits do not inflate beneficiary counts.
* **Decision log.** 28 documented cleaning decisions (`reports/decision_log.csv`): correct only when certain, otherwise flag; GPS, FCS, income and yield are never imputed.
* **GPS QA.** Swapped/zero/out-of-district coordinates, device-default accuracy values, points far from their location and copy-pasted coordinates are detected; only `gps_usable` points reach the GIS layers.
* **Statistics.** Spearman correlation, Mann-Whitney and chi-square tests, and nested OLS models to show confounding. Details in [`docs/methodology.md`](docs/methodology.md).

## GIS
* **QGIS** (native on macOS): [`docs/qgis_guide.md`](docs/qgis_guide.md)
* **Power BI** (Desktop is Windows-only; DAX measures provided): [`docs/powerbi_guide.md`](docs/powerbi_guide.md)
* **Browser map:** open `reports/maps/monitoring_map.html` (Leaflet; needs internet for base tiles)

## Limitations
Cross-sectional, target-based monitoring sample (not random); self-reported distance and income; FCS cut-offs 21/35 should be confirmed with the country office (28/42 are used in some contexts); association is not causation; synthetic data.

## Skills demonstrated
Python (pandas, NumPy, SciPy, Matplotlib/Seaborn), data cleaning and QA at scale, reproducible pipelines and unit testing, M&E indicators (FCS, SADD, coverage), spatial analysis (haversine, CRS handling, GeoJSON, QGIS, Power BI), and donor-style reporting and documentation.

## License
MIT - see [`LICENSE`](LICENSE). Replace `<Your Name>` before publishing.
