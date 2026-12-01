PUBLIC-DATA EMPIRICAL EXERCISES — COMPLETED RESULTS
12 November 2026

Open Public_data_empirical_report.html for the self-contained report and figure.

INPUTS AND COVERAGE
Both original user-supplied public files are included:
raw/afrobarometer_round9.sav — 53,444 respondents, 39 countries.
raw/wbes_indicators_20241111_original.csv — incomplete November 2024 extract.
The latter has 1,048,575 valid records covering 127 economies and 294 surveys,
then a malformed final record, and stops within Slovakia 2019. The entire
partial survey and malformed row are excluded. It is not global coverage.
Latest eligible primary comparisons represent 92 countries, surveys 2006–2024.

REPRODUCE
Python 3 with numpy, pandas, scipy and matplotlib (see requirements.txt).
Run python run_all.py from this directory. This processes supplied local files;
it makes no network requests. The strict local classic-compression SAV reader
is used if pyreadstat is unavailable. It rejects unsupported file formats.
The full original SAV, numeric subset and dictionary are included. The decoder
is checked against source metadata and independent streaming checkpoints,
not a separate SPSS implementation. A weighted FWL check reproduces one actual
coefficient and its clustered standard error. Other pipeline fixture checks
remain explicitly separate from real-source results.

DESIGN
The exploratory design.json and original hash are unchanged. It was prepared
after inspecting profile summaries and before these bulk inputs, not preregistered.
See implementation_audit.txt for source-based processing decisions.
Afrobarometer: any cash-income deprivation versus none; four service contacts
and four conditional bribery outcomes form the eight-test primary Holm family.
Difficulty is secondary. A separately labelled additional Holm check across
four difficulty outcomes is supplied. Four clinic co-occurrence coefficients
have their own planned Holm family. Perceived fear is supplementary.
Models include country and residence effects, equal-country normalized HH
weights, country-clustered CR1 covariance and t(G−1) intervals. Noncontacts
are excluded from conditional outcomes, not recoded zero. No causal design or
full complex-survey inference is claimed.
WBES: explicit verified mapping in config/wbes_mapping.json. Select latest
survey within this extract with all three primary size groups and N>=30 each;
secondary indicators use that same wave and all-three eligibility. Unknown
covariance is handled with SE_small+SE_large for conservative normal intervals,
only for interior estimates with positive SEs. No family-wise testing claim.
The source outage-loss median is not substituted for the planned mean.

RESULTS
See results/afro and results/wbes for full unrounded estimates, counts and
coding/source audits. All eight primary coefficients, including null results,
are retained. Request incidence cannot test monetary payment regressivity.
Household service diagnostics cannot identify producer earnings losses.
Perceived reporting fear cannot identify implemented redress or the feedback.
The existing country hump results are not re-estimated by these exercises.
A manuscript-ready LaTeX insert is included, but the main paper is not overwritten.

HISTORICAL PILOT
raw/profile_pilot.json and the profile_pilot* results retain the earlier four-
country pilot for provenance, not a separate current global analysis. The prior
access_audit.json records earlier failed downloads, before the user supplied
these raw files. It does not describe current execution status.
MANIFEST_SHA256.json records package file hashes, excluding itself.
