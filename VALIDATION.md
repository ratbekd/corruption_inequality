# Validation of the assembled package

The package is an analytical-data replication archive. Fresh execution validates the included harmonized inputs and code; it does not independently authenticate every original source release or establish causal identification.

Completed checks during assembly:

- All 41 newly exported Stata datasets were read back and compared exactly with their source CSVs. Index files record the mappings and source hashes.
- Theory benchmark, monitoring-equilibrium, and processing-cost checks completed.
- The positive-share calculation reproduced the primary-sample positive conditional mean of 8.8082198789% of annual sales and the secondary regression-sample mean of 9.0717372011%. These use different samples and separately normalized weights.
- The expanded WBES pipeline completed its fixed-design and estimator checks.
- The public-data pipeline completed its SPSS-decoding fixture and estimator checks. Its decoder validation is not a cross-check against a separate SPSS library.
- The Olken audit benchmark reran from the supplied archive; the feasibility conclusions remain unchanged.
- The 100-imputation pooled SWIID calculation reproduced the manuscript's pooled estimates and spline diagnostics.
- Four-country growth completed all 499 bootstrap draws and reproduced the supplied growth contrasts within numerical tolerance.
- Four-country rank-classification and artificial common-deflator invariance checks completed.
- Main manuscript substance checks and the LaTeX/bibliography check completed with PDF output disabled.
- The four scripts in `expanded_analysis/firm_panel_expansion/hurdle_bootstrap/` were rerun on the bundled cache, and their outputs matched the saved results exactly (added 27 November 2026).
- The electricity module (`modules/electricity_outages/`) was rerun on 1 December 2026 on `WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta` (SHA-256 `d3f67cb3…d0ac`) under Python 3.13.18, pandas 3.0.5, numpy 2.5.3 and scipy 1.18.1. The stored `reference_results/` are the output of that run, and all 84 values of version 20 of the paper checked by `verify.py` passed. Versions up to 19 used the earlier `New_Comprehensive_October_26_2026.dta` (SHA-256 `1d777aae…7b88`). Without the file, the master runner reports the step as skipped (exit code 3) and continues.
- All Python files parse, and all 24 master-runner entry points exist.

Final resampling checks and package integrity are recorded in `validation_logs/final_validation.json`. `verify_saved_estimates.py` compares country summaries, four-country growth contrasts, and dispersion endpoint intervals against copies of the supplied pre-packaging results, using relative tolerance 1e-7 and absolute tolerance 1e-8. This is a regression check against the prior results, not an independent statistical implementation.

The dispersion endpoint coefficients and exposure-recomputing bootstrap bounds are compared with the standard tolerances above. The two region-clustered interval columns allow an absolute tolerance of 1e-4 to accommodate small numerical differences across SciPy/NumPy versions; all other columns retain the strict tolerance. In the tested environments these interval differences are below 7e-5, while coefficient and bootstrap values agree to floating-point precision.

`validation_logs/` and `replication_logs/` contain fresh execution logs. Nested historical `run.log`, manifests, reports, and source-validation files can predate assembly. `PACKAGE_SHA256.json` is the inventory for this delivered archive; older nested manifests describe their original packages and may differ after re-estimation. The hash inventory excludes itself.

Stata do-files were not run because Stata was unavailable. The master runner supplies Python estimators and Stata-readable analytical datasets, not a full translation into Stata. Conditional SWIID summary/profile files are retained rather than reconstructed by the pooled script. Original WBES archive extraction and historical optional extensions are outside the verified offline workflow. The electricity analyses are verified, but they require the external standardized file, which the package does not ship. Root manuscript tables are not automatically rewritten by the analytical runner.
