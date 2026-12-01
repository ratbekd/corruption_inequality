Firm-level mechanism tests, 5 November 2026

Read Firm_mechanism_report.html for findings and limits. firm_mechanism_section.tex is an integration-ready manuscript subsection, not a replacement for the full paper. The theoretical model is unchanged.

Reproduction from this archive:
  Dependencies: Python 3, numpy, pandas, scipy. Unzip with the firm_mechanisms directory intact.
  OPENBLAS_NUM_THREADS=1 python firm_mechanisms/analyse.py
  python firm_mechanisms/make_report.py

The included clean_firm_panel.csv is the actual analysis input derived from the user's supplied Enterprise Surveys files. The original, overlapping raw releases are not appended. source_files.json and input_checksums.json document source filenames, paths and SHA-256 hashes. Source paths record the original analysis environment. To rerun preparation from original .dta files elsewhere, update those paths, install openpyxl if needed, and run prepare.py. audit.py separately reads source questionnaires and metadata; it is not needed for reproducing the estimated results from the included input.

The fixed design was saved before fitting. Changing the FE numerical solver after convergence failure did not change the estimand. design.sha256 verifies that design.json has not been altered. The code uses sparse least-squares projection for firm/cell effects and an exact connected-components rank count. Every planned specification is reported, including weak/small samples and opposite signs. No factor, threshold, outcome or country was chosen by significance.

Results: firm_regressions.csv, dispersion_models.csv, dispersion_slopes.csv; *_cells.csv contain generated exposures/outcomes; *_coefficients.npz contain quadratic estimates and region-clustered covariance; bootstrap_primary.csv contains all 499 draws. Columns b1,b2 refer to incidence B and B squared. The split is fixed by SHA-256 firm ID with the documented salt. Bootstrap seed is 20261105. Neither statistical insignificance nor an unbounded peak confidence set establishes the mechanism is absent.

Important: J7 responses concern establishments like this one, not verified own-firm payments. Amount/share responses are alternative responses from different observations. There are no constructed nominal payments in the analysis. No direct fixed-fee intercept is identified. Tax incidence conditions on inspection and valid response. Revenue productivity and household inequality are distinct outcomes. The analysis is exploratory and not causal.

Primary firm-level SEs cluster by firm; geographic-clustering sensitivity is reported for the payment-share panel. Cell regressions cluster by region (not by only four countries). Region/firm bootstrap propagation is additional sensitivity, not full design-based survey inference. Survey weights are cross-sectional, not panel weights. Cell moments with weights are a pre-specified sensitivity, and coefficient signs change. Histories of firms that move regions are split across region blocks in the bootstrap; the report gives counts.
