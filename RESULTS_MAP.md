# Paper result to data and script map

Paths are relative to the package root. Table and section numbers refer to version 20 of the paper "Corruption and inequality" and its supplement; the paper itself is not in this repository. The electricity rows need the external standardized Enterprise Surveys file (`modules/electricity_outages/README.md`). Rows that use Enterprise Surveys firm-level files, Afrobarometer microdata or the Olken archive need inputs that this repository does not ship; see `DATA_ACCESS.md`.

| Result or exercise | Included input | Reproduction script / master step |
|---|---|---|
| Benchmark theoretical model | Model primitives in code | `verify_original_model.py` / theory_original |
| Monitoring equilibrium and distributional checks | `sources/model_core.py` and model primitives | `verify_revision.py` / theory_monitoring |
| Processing-cost sensitivity | Symbolic primitives in code | `verify_cost_sensitivity.py` / theory_cost |
| Section 3.1 positive share and zero mass | `modules/positive_share/data/` | `modules/positive_share/scripts/reproduce.py` / positive_share; optional Stata do-file |
| Expanded WBES payment, growth and dispersion diagnostics | `expanded_analysis/firm_panel_expansion/cache/` and cached country inputs | Same module `run_all.py` / expanded |
| Payment gradients, payment-fraction mappings and generator ownership (Tables 1, 2, S7, S9) | `expanded_analysis/firm_panel_expansion/cache/` | `expanded_analysis/firm_panel_expansion/hurdle_bootstrap/reproduce.py` and `payment_fraction_reliance.py` / hurdle_moments, payment_fraction |
| Payment hurdle decomposition with country bootstrap, response routes and trimming ranges (Section 3.1, Table S8) | Same cache | `expanded_analysis/firm_panel_expansion/hurdle_bootstrap/hurdle_bounds.py` and `lee_pooled.py` / hurdle_bootstrap, lee_pooled |
| Outage, loss, generator and self-generation gradients; leave-one-country-out range (Table 3, Table S3, Section S3; generator ownership in Section 3.3) | External: `WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta`; `modules/electricity_outages/inputs/paper_economy_waves.csv` | `modules/electricity_outages/scripts/s1_outage_gradients.py` / electricity |
| Share of supply lost λ and λ^ops, loss models with exposure controls, size interaction (Table S4, Section S3.1, exposure paragraph in Section 3.3) | Same | `modules/electricity_outages/scripts/s2_supply_lost_and_reliance.py` / electricity |
| Conversions of the outage-loss gap into reliance and 10-versus-50-employee contrasts (Table 4; scenario counts in Table S1) | Same, plus `expanded_analysis/firm_panel_expansion/hurdle_bootstrap/reproduce_results.json` | `modules/electricity_outages/scripts/s2_supply_lost_and_reliance.py` / electricity |
| Location-level corruption and outages, corruption × size interactions with Holm p-values (Table S5, Section S3.2) | Same | `modules/electricity_outages/scripts/s3_location_corruption.py` / electricity |
| National corruption and electricity supply, with and without log GDP, between and within countries (Table 5, Section 3.4; Table S6, Section S3.3) | Same, plus `modules/official_pip_results/official_pip/inputs/pip.csv`, `modules/official_pip_results/official_pip/reference_inputs/wgi_cc_2026.csv` and `modules/electricity_outages/inputs/iso_manual_matches.csv` | `modules/electricity_outages/scripts/s4_national_corruption.py` / electricity |
| Public WBES indicators and Afrobarometer gradients | `modules/public_empirical/` original supplied inputs | Same module `run_all.py` / public |
| Olken audit benchmark | `monitoring_benchmark/raw/roadsdata.zip` | Same module `run_all.py` / audit |
| Pooled SWIID market/disposable inequality and derived gaps | `modules/pooled_swiid/sources/matched_country_years.csv`, `swiid9_92.dta` | Same module `reproduce_pooled_swiid.py` / pooled_swiid |
| Conditional SWIID summary estimates/profiles | `modules/pooled_swiid/sources/conditional_*.csv` | Saved summary inputs; not freshly reconstructed |
| PIP/WGI normalized-score shapes and robustness samples | `modules/normalized_wgi_results/normalized_wgi/inputs/` | Same module `rerun_score.py` and `analyse_hump.py` / country |
| Four-country adjacent-wave growth, service and dispersion checks | `modules/Firm_panel_followup_package/sources/` | Same module `analyse_panel.py` / four_country |
| Four-country rank sensitivity | Same firm/pair inputs | Same module `classification_sensitivity.py` / classification |
| Four-country SD/IQR/baseline-control bootstrap intervals | Same firm/pair inputs plus primary bootstrap | Same module `replay_dispersion.py` / dispersion_replay |
| Earlier payment-mechanism tests | `modules/Firm_mechanism_analysis/firm_mechanisms/clean_firm_panel.csv` | Same module `analyse.py` / earlier_payment |
| Earlier differential growth and equal-country sensitivity | `modules/Differential_firm_growth_analysis/earnings_growth/*input.csv` | Same module `analyse.py`, `bootstrap_balanced.py`, `verify.py` / earlier_growth family |
| Stata mirrors | Included analytical CSVs listed in `data_stata/INDEX.csv` | `export_stata_data.py` / stata_export |

Other saved items: original-scale country analyses, SWIID interactions, Brazil audit-linkage feasibility, manuscript revision history, and prior reports. These are not all independent current-paper estimates. The table does not imply reconstruction of missing original WBES archives or of cited external research.
