
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,html,pandas as pd
P=Path(__file__).resolve().parent;R=P/'results'
r=pd.read_csv(R/'table4_reproduction.csv');j=pd.read_csv(R/'journal_archive_comparison.csv');checks=json.loads((R/'table4_checks.json').read_text( encoding='utf-8'));ready=json.loads((R/'readiness.json').read_text( encoding='utf-8'))
status=dict(checked_on='2026-11-11',replication_archive_obtained=True,raw_data_files_inspected=6,archived_table4_models_reproduced=12,archived_output_precision_tolerance=1e-6,exact_journal_reproduction=False,journal_archive_discrepancies_documented=True,new_heterogeneity_regression_run=False,original_manuscript_changed=False,baseline_wealth_concentration_verified=False)
(P/'design_gate.json').write_text(json.dumps(status,indent=2), encoding='utf-8');(P/'requirements.txt').write_text('numpy\npandas\nscipy\n', encoding='utf-8')
header='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Olken replication and four-mechanism strategy</title><style>body{max-width:1180px;margin:40px auto;padding:0 25px;background:#fcfcfa;color:#173a49;font:16px/1.6 system-ui}h1,h2{line-height:1.2}.status{background:#e8f2ef;padding:18px;border-left:4px solid #267e6d}table{display:block;overflow-x:auto;border-collapse:collapse;font-size:12px}td,th{padding:9px;border-bottom:1px solid #d6e0e4;text-align:right}td:first-child,th:first-child{text-align:left}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}</style><h1>Monitoring, extraction and the four empirical mechanisms</h1><p>11 November 2026</p><p class="status">All six Stata data files were inspected. Twelve Table 4 regressions reproduce the archive's own coefficient, standard-error and p-value outputs within 10⁻⁶. This is an archival reproduction, not an exact reproduction of every journal-table entry. No new heterogeneity regression or manuscript change has been made.</p>'''
report=header+'<h2>Reproduction result</h2><p>The combined road/ancillary outcome has 538 villages. The no-fixed-effects audit coefficient is −0.090954, with subdistrict-clustered standard error 0.042566 and p=0.034261. It is a change in a log expenditure discrepancy, not a direct producer bribe payment or an exact fraction stolen.</p><p>The archived Stata 9 areg inference uses a finite-sample scale that excludes absorbed fixed effects from the N−k correction. Matching that convention reproduces the stored outputs. Full-design-rank CR1 inference is supplied separately. The combined-outcome stratum coefficient in the archive is −0.090372, whereas the journal table reports −0.084. The unresolved source discrepancy is retained rather than changing the sample to force a match.</p>'
report+='<h2>Journal versus archival output</h2>'+j.to_html(index=False,float_format=lambda x:f'{x:.6f}',border=0)+'<h2>All twelve reproduced models</h2>'+r.to_html(index=False,float_format=lambda x:f'{x:.6f}',border=0)
report+='<h2>Data readiness and timing</h2><p>The household file contains 4,679 observations in 608 villages, with a median of six and mean of 7.70 households per village. Its resource proxy is predicted per-capita expenditure. The published methods place collection around the end of construction and explain that expenditures are predicted from assets. This does not establish a pretreatment population wealth distribution. The released village poverty measure is not wealth concentration. Two road-file villages lack balance-file matches; linked assignments agree. No records are silently reclassified.</p>'
report+='<p>The archive therefore supports an enforcement-to-extraction component. It does not directly identify producer payment regressivity, earnings losses, an earnings-inequality hump or the complete concentration–monitoring–corruption chain.</p><h2>Concrete strategy for the four objectives</h2><pre>'+html.escape((P/'four_mechanism_plan.txt').read_text( encoding='utf-8'))+'</pre>'
report+='<h2>Checks</h2><pre>'+html.escape(json.dumps(checks,indent=2))+'</pre><pre>'+html.escape(json.dumps(ready,indent=2))+'</pre>'
report+='''<h2>Sources and interpretation</h2><ul><li>Benjamin A. Olken (2007), <em>Monitoring Corruption: Evidence from a Field Experiment in Indonesia</em>, Journal of Political Economy 115(2), 200–249, DOI 10.1086/517935. Original data and Stata code supplied by the user as roadsdata.zip, author README dated 7 March 2007.</li><li><a href="https://www.povertyactionlab.org/sites/default/files/research-paper/27_Olken_Monitoring_Corruption.pdf">Published paper</a>: Table 4 benchmarks and Appendix A for household timing. Participation and elite-capture analyses are already in the paper.</li><li><a href="https://economics.mit.edu/people/faculty/benjamin-olken/publications-forthcoming-papers">Author's publication/data page</a>.</li><li><a href="https://www.wider.unu.edu/database/viet-nam-sme-database">UNU-WIDER Viet Nam SME candidate data</a>: official description confirms enterprise/accounts modules; the payment wording and identifying variation are not verified here.</li></ul><p>Run python run_all.py after installing requirements.txt. The original archive is included unchanged with provenance. Code never executes archived Stata scripts. Published results are credited; new calculations are labeled separately. The original model and empirical paper are not revised on the strength of a reproduced result alone.</p></html>'''
(P/'Olken_audit_report.html').write_text(report, encoding='utf-8')
(P/'README.txt').write_text('''OLKEN ARCHIVAL REPRODUCTION AND FOUR-MECHANISM STRATEGY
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
''', encoding='utf-8')
print('Reproduction report and four-mechanism strategy written.')
