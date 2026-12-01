# Data not included in this repository

The providers of the files below do not allow redistribution, so this public repository leaves them out. The code that uses them is included. Put each file at the path shown and the matching step of `reproduce_all.py` will run; without it, the step is reported as skipped.

## World Bank Enterprise Surveys

Enterprise Surveys microdata are free to registered users of the Enterprise Surveys portal (<https://www.enterprisesurveys.org/en/survey-datasets>), but the data-use terms bar redistribution.

**Standardized cross-country file.** `WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta` (release of 11 November 2026), used by the electricity step. Download steps, version and SHA-256 hashes are in `modules/electricity_outages/README.md`. Pass it with `python reproduce_all.py --wbes-standardized PATH`.

**Harmonized firm-level files.** These files hold one row per firm interview or firm pair. They were built from the Enterprise Surveys country and panel releases listed in `expanded_analysis/firm_panel_expansion/selected_sources.csv` and `source_metadata.json` (archive names and SHA-256 hashes).

| Path | Used by step(s) |
|---|---|
| `expanded_analysis/firm_panel_expansion/cache/` (all files except `dispersion_levels.csv` and `dispersion_changes.csv`, which are market-level and included) | expanded, hurdle_moments, payment_fraction, hurdle_bootstrap, lee_pooled, stata_export |
| `modules/positive_share/data/wbes_share_source.csv`, `wbes_share_analysis.csv` and their `.dta` copies | positive_share |
| `modules/Firm_panel_followup_package/sources/clean_firm_panel.csv`, `four_country_service_records.csv`, `pair_input.csv`, `panel_input.csv` | four_country, deflator_invariance, classification, dispersion_replay, stata_export |
| `modules/Firm_mechanism_analysis/firm_mechanisms/clean_firm_panel.csv` | earlier_payment |
| `modules/Differential_firm_growth_analysis/earnings_growth/panel_input.csv`, `pair_input.csv`, `India_financial_input.csv`, `Kenya_financial_input.csv`, `Nepal_financial_input.csv`, `Philippines_financial_input.csv`, `support_before_fit.csv` | earlier_growth, earlier_growth_balanced, earlier_growth_verify |

Firm-level output files that these steps write (for example `measured_growth_pairs.csv` and `primary_sample.csv`) and the Stata copies of all firm-level files are also left out. Summary results from these steps are included.

**Public indicator file.** `modules/public_empirical/raw/wbes_indicators_20241111.csv` (Enterprise Surveys indicators by country and firm group, downloaded 11 November 2024), used by the public step. It is left out with the other contents of that `raw/` folder.

## Afrobarometer

`modules/public_empirical/raw/afrobarometer_round9.sav` (Round 9 merged file) and its extract `raw/afro_selected/afro_round9_selected.csv`. Download the Round 9 merged SPSS file from <https://www.afrobarometer.org/data/> under Afrobarometer's terms of use. The public step rebuilds the extract with `read_sav_local.py`.

## Olken (2007) audit archive

`monitoring_benchmark/raw/roadsdata.zip`, the replication archive for Olken, B. A. (2007), "Monitoring Corruption: Evidence from a Field Experiment in Indonesia", *Journal of Political Economy* 115(2). Obtain it from the journal or the author, put it at that path and run `monitoring_benchmark/audit_archive.py` to extract it. `monitoring_benchmark/checksums.json` gives its hash.

## Included public inputs

The repository does include country-level inputs from public sources: the World Bank Poverty and Inequality Platform and Worldwide Governance Indicators (CC BY 4.0), the Standardized World Income Inequality Database (SWIID 9.92), and the matched country panels built from them.
