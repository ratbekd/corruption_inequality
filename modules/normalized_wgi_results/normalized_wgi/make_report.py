
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import pandas as pd,numpy as np,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent;OUT=HERE/'results'
s=pd.read_csv(OUT/'combined_summary.csv');cmp=pd.read_csv(OUT/'estimate_vs_score_comparison.csv')
affine=json.loads((HERE/'normalization_check.json').read_text( encoding='utf-8'))
keys=['sample','welfare','spec','model']
cols=keys+['n_normalized_score','countries_normalized_score','hump_IUT_p_negative_estimate','hump_IUT_p_normalized_score',
    'turning_point_negative_estimate','turning_point_normalized_score','turning_fieller_95_normalized_score']
brief=cmp[cmp.spec.eq('country_year_FE')][cols];brief.to_csv(OUT/'headline_comparison.csv',index=False)
for sample in s['sample'].unique():
    curves=pd.read_csv(OUT/sample/'curves.csv')
    for (welfare,spec),d in curves.groupby(['welfare','spec']):
        fig,ax=plt.subplots(figsize=(7.5,4.6))
        for model in ['quadratic','spline']:
            a=d[d.model.eq(model)]
            ax.plot(a.corruption,a.relative_gini,label=model.capitalize(),lw=2)
            ax.fill_between(a.corruption,a.ci_low,a.ci_high,alpha=.13)
        ax.axhline(0,color='grey',lw=.6)
        title=welfare.capitalize()+' inequality'+(': country and year effects' if spec=='country_year_FE' else ': between-country means')
        ax.set(title=title,xlabel='D = 1 - WGI corruption-control score / 100',ylabel='PIP Gini difference from reference')
        ax.legend(frameon=False)
        tag={'official_all_matched':'All matched records','official_nonimputed':'Excluding imputed distributions',
             'official_comparable':'One comparable spell per country and welfare type'}[sample]
        fig.text(.5,.015,tag+'; higher D = more corruption; 95% pointwise intervals.',ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.035,1,1));fig.savefig(OUT/sample/f'corruption_{welfare}_{spec}.png',dpi=160);plt.close(fig)

def get(welfare,model='quadratic',sample='official_nonimputed'):
    return s[(s['sample']==sample)&(s.welfare==welfare)&(s.model==model)&(s.spec=='country_year_FE')].iloc[0]
q=get('consumption');sp=get('consumption','spline');cq=get('consumption',sample='official_comparable');cs=get('consumption','spline','official_comparable')
maxp=float((cmp.hump_IUT_p_negative_estimate-cmp.hump_IUT_p_normalized_score).abs().max())
report=f'''NORMALIZED WGI SCORE RERUN — 5 NOVEMBER 2026

REQUESTED CHANGE
D = 1 - WGI absolute Control of Corruption score / 100.
The denominator is 100, the published scale maximum, not a sample-specific
maximum. D is on [0,1]; higher D means weaker corruption control and more
corruption. D is an empirical proxy, not the model's structural intensity c.

WHAT WAS HELD FIXED
All official-PIP Ginis, source exclusions, year matching, sample selection,
comparable-spell rules, weighting, controls, clustering, knots' percentile
rules, endpoints' percentile rules and bootstrap settings are unchanged.
The three sample files have exactly the same records as before. Only the
corruption measure and the values of its sample quantiles change. The full
24 models were re-estimated; all twelve quadratic country bootstraps use
499 draws and seed 20261105. No inequality outcomes were recomputed.

IMPORTANT CHECK: THIS SUPPLIED RELEASE IS AN AFFINE RESCALING
Across all {affine['wgi_rows']} WGI Control of Corruption country-year records:
  score = {affine['score_intercept']:.10f} + {affine['score_slope']:.10f} * estimate
  new D = {affine['normalized_intercept']:.10f} + {affine['normalized_slope_on_negative_estimate']:.10f} * previous D,
where previous D = -WGI statistical estimate. The maximum residual in the
second relationship is {affine['normalized_max_abs_residual']:.3g}, consistent with rounding.
Therefore normalized-score coefficients and turning-point coordinates differ,
but fitted quadratic/spline shapes and inference are the same to numerical
precision. This is a verified property of the supplied workbook, not an
assumption that all governance scores and releases share such a mapping.
Maximum difference in hump p-values across 24 fitted models: {maxp:.3g}.
This normalization is NOT an independent robustness check or new identifying
variation, and cannot turn a convex quadratic into a concave one.

FINDINGS
Main consumption FE: quadratic hump p={q.hump_IUT_p:.6f}; spline p={sp.hump_IUT_p:.6f}.
Comparable-spell consumption FE: quadratic p={cq.hump_IUT_p:.6f}; spline p={cs.hump_IUT_p:.6f}.
The fragile full-sample consumption indication remains unsupported by the
spline and by the comparable-spell sensitivity. Income and between-country
results do not establish a hump. No causal feedback is identified.

The main consumption quadratic peak is now D={q.turning_point:.6f}; its
central support is [{q.support_low:.6f}, {q.support_high:.6f}]. Its 95% Fieller
set is {q.turning_fieller_95}. The restricted-sample consumption root is
{cq.turning_point:.6f}, with Fieller set {cq.turning_fieller_95}. A point on a
[0,1] proxy scale is not a precisely identified or structural threshold.
Slopes are Gini points per unit of D; a unit spans 100 WGI score points.

COMPARISON (COUNTRY AND YEAR FIXED EFFECTS)
{brief.to_string(index=False)}

SAMPLE AND INFERENCE NOTES
The main sample excludes six PIP distribution_type=imputed records and
retains official micro- and group-source estimates. Main income N=1184,
G=74; consumption N=785, G=121. The one-comparable-spell sample contains
income N=959, G=67; consumption N=541, G=92. The unrestricted same-key
sample includes all 1975 original matched official estimates. Comparability
selection is fixed, uses no outcomes or coefficients and changes both
coverage and precision. See official_pip_results.zip for the original raw
PIP input, source audit and exact spell-selection rules.

Quadratic and restricted cubic spline use the same observations within a
sample. Knots remain at 5/35/65/95 percentiles and endpoint tests at 5/95.
All observations are used to fit; no annual interpolation, population
weights or covariates. Country CR1 with finite-sample rank correction;
t/F reference distributions use G-1 degrees of freedom. Hump p-values are
intersection-union directional tests, not omnibus nonlinearity tests.
Fieller sets, convex bootstrap draws and extrapolated roots are retained.
No multiple-testing adjustment or causal interpretation is added.

REPRODUCIBILITY
inputs/ contains all three prior official-PIP analysis panels, with WGI
scores and previous corruption measures, plus the previous combined summary.
Run rerun_score.py, then make_report.py, with requirements.txt installed.
Preserve the frozen results or use a fresh output folder for a rerun.
normalization_check.json documents the full-workbook affine check. The
updated paper uses normalized-score units in definitions, tables, support,
coefficients and turning points. No PDF was generated.
'''
(HERE/'READ_ME_results.txt').write_text(report, encoding='utf-8')
print('Score rerun report prepared; maximum hump-p difference:',maxp)
