OLKEN ARCHIVAL REPRODUCTION AND FOUR-MECHANISM STRATEGY
11 November 2026

Read Olken_audit_report.html. This updates the earlier access-blocked checkpoint.
The supplied archive is now obtained and all six Stata files inspected.
All 12 Table 4 audit models reproduce the stored .out results to 1e-6 using
the legacy Stata 9 areg correction; modern full-rank CR1 is reported separately.
Some journal-table entries differ from the supplied archive. Both benchmarks
are retained; exact reproduction of every published entry is not claimed.

Run python run_all.py after installing numpy, pandas and scipy. The original
archive is raw/roadsdata.zip. No archived Stata programs are executed.
The scripts extract files, inventory labels, reproduce audit models, check
village links/treatment consistency and build the report. Missing resource
concentration and baseline timing are not filled by guessed variables.
The newly supplied data do not turn the four mechanisms into identified tests.
No new moderator search, Gini from late assets, or causal mediation is run.
No manuscript has been changed. four_mechanism_plan.txt gives the next designs.

results/table4_reproduction.csv: coefficients, two covariance conventions and
comparison with original stored outputs for all four outcomes/three FE choices.
results/journal_archive_comparison.csv: explicit journal/archive differences.
results/readiness.json: raw coverage, household counts, linkage and no-go checks.
published_targets.json: journal benchmarks recorded before data were obtained.
design_gate.json: current status. Earlier access attempts are historical only.

Source: Benjamin A. Olken (2007), Journal of Political Economy 115(2), 200–249;
DOI 10.1086/517935. Original archive supplied by the user. Archive and original
program/output files are retained unchanged and credited. A faithful archival
reproduction is a validation step, not a new empirical contribution by itself.
