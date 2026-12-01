EXPANDED FIRM-PANEL MECHANISM DIAGNOSTICS — 12 November 2026

Open Expanded_firm_panel_report.html for completed results. The primary payment
share model covers 141,383 interviews in 116 countries; separate positive
amounts cover 3,938 interviews in 21 countries. Dispersion models use 966
market-wave-half cells in 46 countries. Growth samples are smaller and receive
no inferential claims under the pre-set support rule. All failures and secondary
models are retained. The main paper is not overwritten; Empirical_expansion_insert.tex
is a concrete manuscript-ready draft incorporating these results.

QUICK REPRODUCTION
Python with numpy, pandas, scipy and matplotlib. Run python run_all.py.
This uses cache/analytical_interviews.csv to recreate samples, all models,
verification, figures, report and the paper insert. It makes no network calls.
The delivered cache is selected numeric/coded input, not constructed fixtures.
Figures and all regression results are rebuilt rather than transcribed.

FULL SOURCE REPRODUCTION
Place the existing uploaded source ZIP archives in a directory, set
WBES_ARCHIVE_DIR to its absolute path, and run python run_all.py --from-archives.
No re-upload or new public download is required for the eligible sources.
input_inventory/ records the inventory-selected files and their Library IDs.
The country source selection is fixed independently of outcome results. Source
DTA hashes are verified on extraction. Full extraction includes selected fields
and labels from one latest readable version for each of 119 economies.
coverage_followup.py requires no RAR reader because all chosen DTA inputs are
in ZIP/data paths. Both corrupted Pakistan 2022 copies are excluded by the prior
inventory; that country's latest readable file is the older 2013 panel.

AUDIT FILES
selected_sources.csv and source_metadata.json retain source provenance.
variable_dictionary_audit.csv records relevant field labels across countries.
variable_mapping.csv maps actual year-specific fields and their value labels.
country_variable_coverage.csv gives nonmissing support, not regression eligibility.
results/country_analysis_roster.csv records country counts in each fitted sample.
monitoring_item_coverage.csv and service_measure_coverage.csv are coverage-only
follow-ups, not additional fitted mechanisms. They were added after the primary
models and do not search for significant interactions.
dated_field_label_flags.csv identifies literal dated labels requiring context.
results/questionnaire_crosschecks.json records selected original J7 question
pages, confirming generic-establishment wording and alternative response routes.

DESIGN AND INTERPRETATION
The original design.json hash is preserved. It is exploratory, not preregistered,
and follows earlier four-country results. implementation_notes.txt gives coding
and support details. All models use equal country total weights within their
own complete-case sample, not population/survey weights. Country-clustered CR1
inference includes the absorbed design rank and t(G-1) critical values; at least
20 countries must support the target regressor. The four planned primary
service-growth tests remain the family even when inference is unavailable.
Firm scale, nominal revenue productivity, net owner earnings and household Ginis
are not interchangeable. Generic payment reports are not verified own payments.
Alternative share/currency response routes produce different samples. Complaint
opportunity is not actual reporting or successful redress. An insignificant
hump diagnostic neither rejects nor validates every possible general model.

VALIDATION
verify.py compares the two-way absorbed estimator and clustered covariance
against an independent dense dummy model on a constructed fixture. It checks
spline tails and independently reconstructs an actual payment coefficient/SE and
cross-fit cell. Contact gating, firm keys, halves, adjacency and future explicit
fiscal timing are checked on the actual source-derived data. Fixture checks are
software validation, not empirical findings. No causal identification is claimed.
