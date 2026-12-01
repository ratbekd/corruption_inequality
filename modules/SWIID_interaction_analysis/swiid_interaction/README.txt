Fixed-design SWIID interaction analysis — 5 November 2026

Open SWIID_interaction_report.html for interpretation. See design.json and its SHA-256 hash for the design recorded before fitting. This is not external preregistration.

Reproduction: Python 3 with numpy, pandas, scipy and openpyxl. Unzip into a project directory. Place the originally supplied swiid9_92.dta in swiid_analysis/swiid9_92/ and wgidataset_with_sourcedata-2026.xlsx in upload/. Then run from the project root:
  OPENBLAS_NUM_THREADS=1 python swiid_interaction/analyse.py
  python swiid_interaction/make_report.py

The archive includes the exact CC input slice and country aliases used. No country-year interpolation. All 100 outcome draws are used, not only posterior means. A draw number is kept together across countries and outcomes. All specifications use the same observations. Modelled SWIID values remain modelled even though no interpolation was performed by this analysis.

Results/*.npz store Q (100 x p), U (100 x p x p), pooled coefficient mean, within/between covariance and total covariance. Term order is D,D2 (benchmark); D,D2,D_Z,D2_Z (interaction). Draw coefficients CSV includes each within-draw cluster SE. Cluster correction includes all fixed effects.

Joint interaction p-values are explicitly asymptotic pooled Wald diagnostics, not finite-sample D1 tests. Scalar inference uses Rubin pooling and Barnard–Rubin df with G-1 reference cluster df. No significance-driven factor, outcome, lag, sample, or normalization selection.

The manuscript has not been overwritten by this exploratory analysis. Read the report before deciding where these results belong in the paper.
