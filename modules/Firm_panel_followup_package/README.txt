Firm-panel follow-up — 9 November 2026

Open Firm_panel_followup_report.html for a compact report, or compile
Corruption_and_inequality_7.tex with pdflatex, BibTeX and two further pdflatex
passes. The complete updated manuscript, bibliography and all its figures are
included. No article PDF is created or supplied.

The new firm-panel section is integrated into canonical manuscript version 6,
with its abstract, introduction, roadmap, remaining-data discussion and conclusion
updated. The previous country-level PIP/WGI and SWIID results are retained.
The new firm models do not estimate a national governance effect: four national
units do not support that claim, and country-sector-period size slopes absorb
national governance-size interactions. Primary identification uses local exposure.

Main findings
- 6,400 growth intervals, 5,359 firms, 35 regions, four countries. Initial size is
  frozen employment rank; local baseline exposure excludes the outcome firm.
- Interaction -0.003602; for +0.1 baseline incidence, the rank75-minus-rank25 annual
  growth-gap contrast is -0.018 log-percentage points, bootstrap CI [-1.179,1.206].
- India supplies 87.3% of observations and 97.3% of residualized interaction
  information. Excluding it leaves 12 regions and fails the fixed support rule.
- Quadratic growth intervals do not establish a sign reversal. Equal-country,
  baseline-control, earlier-classification and observed-follow-up checks are kept.
- Initial sales-rank classifications are an additional, explicitly recorded
  sensitivity after inspection of the primary estimates. All three sales/common-
  sample checks are retained, not selected by significance. These intervals
  condition on measured exposure; they are not exposure-recomputing bootstraps.
- Balanced dispersion uses the same firms at both endpoints: 126 cell-directions
  in 26 regions. Conventional IQR joint p=.033 is retained; SD joint p=.440 and
  baseline-SD-controlled joint p=.629. All six central-endpoint exposure-
  recomputing bootstrap intervals include zero. No household-inequality or
  net-earnings hump is validated by these business outcomes.
- Follow-up opportunities: 22,322 baseline observations with complete resources,
  age and fiscal timing; 9,535 raw reinterviews and 8,639 usable growth outcomes
  before local exposure restrictions. Non-reinterview is not observed closure.
- Electricity diagnostics: 283 applicant growth intervals and 1,409 observations
  with known request/completion status. These selected-applicant associations
  identify neither public-input dependence nor effective access to appeals.
- Existing J7 responses concern establishments like this one, not verified own
  payments. Native amounts and shares are different response modes. No amount
  is constructed as sales times a share; no fixed-fee intercept is identified.

Reproduction
Python 3 with numpy, pandas, scipy and matplotlib. From this directory:
  OPENBLAS_NUM_THREADS=1 python analyse_panel.py
  OPENBLAS_NUM_THREADS=1 python replay_dispersion.py
  OPENBLAS_NUM_THREADS=1 python validate_deflators.py
  OPENBLAS_NUM_THREADS=1 python classification_sensitivity.py
  python make_deliverables.py
analyse_panel.py defaults to 499 bootstrap draws; --bootstrap is available for
quick debugging. The saved inferential results use all 499. Runtime depends on
hardware. The other scripts do not require an external data download.

The original design.json and design.sha256 were written before fitting the new
primary coefficients, after inspecting earlier analyses and support. This is an
exploratory internal design, not external preregistration. The two sensitivity
inference/classification addenda transparently record later additions.
replay_dispersion.py extends bootstrap inference to all three predefined
moments, reuses the exact same random stream and checks that every primary SD
coefficient replays to numerical precision. It does not introduce a new outcome,
threshold or country. classification_sensitivity.py completes the previously
proposed sales-rank comparison and explicitly records its later timing.

Data
The supplied derived files are unchanged in sources/: panel_input.csv,
pair_input.csv, clean_firm_panel.csv, four_country_service_records.csv. The
financial file has 37,478 interviews from 27,219 firms; refresher observations
can enter exposure measurement. Growth requires next scheduled country survey,
same harmonized region/sector, positive performance and verified fiscal timing.
No overlapping raw panel release is appended. Philippine 2009 fiscal outcome
is unverified and excluded as a growth endpoint. Fiscal gaps range 3–10 years;
the corruption survey window and financial fiscal window are not identical.

Source field maps and the original Stata filenames/hashes are included. Legacy
preparation scripts are in sources/preparation_provenance for transparency;
they retain original environment paths and need the original raw files/earlier
workflow if rebuilding from Stata. They are not needed for the analysis above.
Previous growth/payment estimates are supplied as separately frozen comparisons,
not represented as having been newly re-estimated by this extension.

Inference and interpretation
CR1 region-clustered covariance uses the complete design rank and t(G-1).
499 bootstrap draws resample regions within country then firm histories within
regions, recomputing local exposure, support and dispersion. Fixed halves and
initial classifications remain attached to firms. Histories of 308 region movers
are split across geographic blocks. Country common conditions and size trends
are absorbed; arbitrary national residual correlation is not ruled out.
Country-cluster and all16 restricted wild-country sign patterns are disclosed
as very-few-country sensitivity, not a reliable national or causal test.

Performance is nominal revenue per permanent worker, not net profit, physical
productivity or household income. Common multiplicative endpoint deflators are
absorbed, including in the baseline-outcome control; numerical invariance is
verified. Individual real growth and product-specific prices are not measured.
Fixed-cohort dispersion removes entry/exit from the observed cell comparison,
but conditions on survivors. Inverse usable-follow-up weights assume selection
on observed baseline variables. They do not recover closed firms or implement
cross-sectional survey weights as panel attrition weights. No causal reform,
instrument or identified appeal-access mechanism is supplied.

Validation and outputs
Full-FE OLS and clustered covariance agree with absorption to about 1e-15;
rank equality, same main linear/quadratic samples, no own-report exposure,
exact service roster linkage, deflator invariance and bootstrap replay pass.
All 499 requested coefficient draws are valid for every bootstrapped model.
Every planned supported/failed case is in results/model_support.csv; coefficients,
contrasts, all bootstrap draws, selection counts/probabilities, service coverage,
source hashes, diagnostics and logs are included. SHA256.json identifies actual
inputs and code. LaTeX is checked in pdfTeX draft mode without generating a PDF.
