Differential firm growth analysis — 5 November 2026

Read Differential_growth_report.html. The main outcome is an incomplete manufacturing surplus proxy, not net profit or net-of-bribe earnings. Initial rank is employment, not monetary income. No causal governance shock is identified.

Reproduce from included inputs with Python 3, numpy, pandas, scipy:
 OPENBLAS_NUM_THREADS=1 python earnings_growth/analyse.py
 OPENBLAS_NUM_THREADS=1 python earnings_growth/bootstrap_balanced.py
 OPENBLAS_NUM_THREADS=1 python earnings_growth/context_audit.py
 python earnings_growth/make_report.py

The minimal WGI slice used for context is included at official_pip/reference_inputs/wgi_cc_2026.csv. panel_input.csv and pair_input.csv are the prepared analytical inputs. audit_inputs.py and prepare.py rebuild them from the original supplied Stata files and earlier cleaned firm panel, if those source paths are adapted. Preserve exact source firm-ID strings before CSV serialization, including float32 scientific formatting; the audit asserts complete matches. Philippine fiscal-year codes are decoded from value labels, not interpreted literally. Legacy dates and unverified-wave exclusions are documented.

The original design was fixed before fitting and is verified by SHA-256. Eight specifications were planned; a later-interval sensitivity fails the 20-region support rule and has no coefficient. The pre-specified equal-country model changed the point estimate, prompting the separately timestamped post-fit inference addendum. Its bootstrap replays exactly the same region/firm resamples; selected primary coefficient replays agree with zero discrepancy. No new outcome, moderator, sample or factor was selected by significance.

Results include primary/quad 499-draw bootstrap estimates, 499 equal-country bootstrap estimates, CR1 intervals, all sample counts, data coverage, country information shares, numerical checks and a LaTeX manuscript fragment. No full manuscript replacement is implied. Conditional quintile/percentile comparisons refer to initially smaller/larger firms; they must not be relabelled poor/rich households.

Exposure rates use opposite-half inspected respondents, minimum10 valid at both endpoints. Missing/non-inspected/refused responses are not zeros. Region-block resampling preserves firm histories within region blocks but not across-region covariance for movers. Systematic errors in variables, endogenous inspection/reporting, survivor attrition and product-specific prices remain. Survey cross-sectional weights are not panel attrition weights. The common exposure effect is absorbed by market FE, so absolute growth effects are not estimated.
