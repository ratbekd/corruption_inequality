
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import pandas as pd,numpy as np,json,zipfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent;OUT=HERE/'results'
s=pd.read_csv(OUT/'combined_summary.csv')
coverage=pd.read_csv(OUT/'coverage.csv')
comparison=pd.read_csv(OUT/'official_vs_grouped.csv')
for sample in s['sample'].unique():
    curves=pd.read_csv(OUT/sample/'curves.csv')
    for (welfare,spec),d in curves.groupby(['welfare','spec']):
        fig,ax=plt.subplots(figsize=(7.5,4.6))
        for model in ['quadratic','spline']:
            c=d[d.model.eq(model)]
            ax.plot(c.corruption,c.relative_gini,label=model.capitalize(),linewidth=2)
            ax.fill_between(c.corruption,c.ci_low,c.ci_high,alpha=.13)
        ax.axhline(0,color='grey',lw=.6)
        title=welfare.capitalize()+(': country and year effects' if spec=='country_year_FE' else ': between-country means')
        ax.set(title=title,xlabel='Corruption proxy: negative WGI estimate',ylabel='Official PIP Gini difference from reference')
        ax.legend(frameon=False)
        labels={'official_all_matched':'All matched PIP records','official_nonimputed':'Excluding imputed source distributions','official_comparable':'One comparable spell per country and welfare type'}
        fig.text(.5,.015,labels[sample]+'; 95% pointwise country-clustered intervals.',ha='center',fontsize=8)
        fig.tight_layout(rect=(0,.035,1,1));fig.savefig(OUT/sample/f'corruption_{welfare}_{spec}.png',dpi=160);plt.close(fig)

brief=s[s.spec.eq('country_year_FE')][['sample','welfare','model','n','countries','slope_low','slope_low_ci_low',
    'slope_low_ci_high','slope_high','slope_high_ci_low','slope_high_ci_high','hump_IUT_p','turning_point','turning_fieller_95']]
brief.to_csv(OUT/'headline_FE_results.csv',index=False)
def row(sample,welfare,model):
    return s[(s['sample']==sample)&(s.welfare==welfare)&(s.spec=='country_year_FE')&(s.model==model)].iloc[0]
q=row('official_nonimputed','consumption','quadratic');sp=row('official_nonimputed','consumption','spline')
cq=row('official_comparable','consumption','quadratic');cs=row('official_comparable','consumption','spline')
text=f'''OFFICIAL PIP GINI UPDATE — 5 NOVEMBER 2026

The attached pip.csv supplies official PIP Ginis and survey metadata. It
replaces the 100-bin approximation as the primary outcome. The same WGI
2026 statistical estimate, negated so higher values mean more corruption,
is used. No country or year matching is interpolated.

INPUT AUDIT
2,479 national observations, 171 countries, 1963-2025. All rows are marked
is_interpolated=False and estimation_type=survey. distribution_type labels
are micro (2,316), group (157), imputed (6). 'Official PIP' therefore does
NOT mean that every estimate comes from complete source microdata.
Gini is on [0,1] in the file and is multiplied by 100 for analysis. Country,
reporting year, welfare type, survey acronym, fractional survey year,
survey_comparability and comparable_spell are retained.

The main download query requested version 20260922_2021_01_02_PROD.
The CSV contains PPP conversion factors but not an embedded release ID;
the requested version and actual input hash are recorded separately.
Version identity is not inferred from the maximum year or poverty line.

SAMPLES (ALL RULES APPLIED WITHOUT CONSULTING TEST RESULTS)
1. official_all_matched: all non-interpolated survey estimates from 1996,
   matched by PIP reporting_year to WGI year. Same keys as the former
   1,975-observation approximation sample, for an outcome-only comparison.
2. official_nonimputed (primary): additionally exclude the six records
   labelled distribution_type=imputed. Group-based official PIP estimates
   remain; their availability is reported in coverage.csv. Main sample:
   income 1,184 observations / 74 countries; consumption 785 / 121.
3. official_comparable: nonimputed, choose one comparable spell per country
   and welfare type with at least two matched observations. Select the
   spell with most observations, breaking ties by latest last year, then
   latest first year, then highest comparability code. This rule uses no
   Gini/corruption magnitudes, regression estimates or p-values. Sample:
   income 959 / 67 countries; consumption 541 / 92. Other observations
   are excluded, not averaged across methodology breaks. Selection is
   fixed before resampling. Country-year effects do not by themselves
   eliminate survey breaks in the unrestricted sample.

Comparability codes are country-specific spell identifiers, not quality
scores; code zero is valid. A PIP comparable spell is not proof of exact
Gini comparability or comparability across countries. The restricted sample
also changes country composition, years and support, so it is a sensitivity
analysis rather than a causal test of survey-method changes.

TIMING
Annual matching uses the supplied reporting_year, not floor(survey_year).
Tanzania has reporting_year 2018 and survey_year 2017.92; its supplied
reporting year is retained. Fractional survey dates are not fabricated
into extra annual observations. There are 129 unmatched records after
1995, as in the earlier analysis. See unmatched.csv.

ESTIMATION
Separate income/consumption; between-country means and country/year FE;
quadratic and four-knot restricted cubic spline. Support endpoints 5th/95th
percentiles; spline knots 5th/35th/65th/95th. Same observations across shape
models within a sample; no covariates or population weights. Country CR1
inference with G/(G-1)*(N-1)/(N-rank) correction and G-1 reference degrees
of freedom; no multiple-testing adjustment. Hump IUT p-value is the larger
of one-sided tests for lower slope>0 and upper slope<0. Pointwise 95%
intervals use two-sided critical values and can include zero even if the
directional hump test rejects at 5%.

Quadratic stationary points use -b1/(2*b2). Fieller sets retain unbounded
or disconnected uncertainty. Whole-country bootstraps use 499 draws and
seed 20261105; retain convex curves and out-of-support roots. Fixed sample
selection and endpoints are conditional choices; the bootstrap does not
model selection of the best spell or survey measurement uncertainty.

Country FE are absorbed using Frisch-Waugh-Lovell, with year indicators
retained explicitly. This estimator was verified against the prior full
dummy estimator on all eight shape/specification/welfare combinations:
coefficients within 1e-8, clustered covariance within 1e-7, same ranks and
degrees of freedom. See validation.txt for additional checks.

CONSUMPTION FIXED-EFFECTS RESULTS
Primary nonimputed sample: quadratic hump p={q.hump_IUT_p:.6f}; spline
p={sp.hump_IUT_p:.6f}. Quadratic root={q.turning_point:.6f}; Fieller set
{q.turning_fieller_95}. Central range [{q.support_low:.6f}, {q.support_high:.6f}].
Comparable-spell sample: quadratic hump p={cq.hump_IUT_p:.6f}; spline
p={cs.hump_IUT_p:.6f}. Root={cq.turning_point:.6f}; Fieller set
{cq.turning_fieller_95}. Central range [{cq.support_low:.6f}, {cq.support_high:.6f}].
Interpret these together with income/between-country specifications below;
a single p-value does not establish robust evidence or causality.

COUNTRY/YEAR FIXED-EFFECTS RESULTS
{brief.to_string(index=False)}

COVERAGE
{coverage.to_string(index=False)}

OFFICIAL VERSUS FORMER GROUPED GINIS (SAME KEYS)
{comparison.groupby('grouped_variant').difference_official_minus_grouped.agg(['count','mean','median','min','max']).to_string()}
Differences are not uniformly positive. Do not interpret the comparison
as pure within-bin inequality loss under an identical underlying vintage:
the former bin exports lack release identifiers, and differences can also
reflect source versions or estimation methods. Old results remain frozen
separately in country_hump_results.zip; no approximate outcomes are pooled
with official outcomes in these regressions.

LIMITS
These are descriptive shape tests, not estimates of the bargaining or
monitoring mechanisms. Survey weights underpin source statistics, but
country regressions are unweighted. Clustering does not propagate all
source-Gini uncertainty, corruption-proxy uncertainty or measurement error.
Official grouped-source estimates are retained; no micro-only sensitivity
or additional controls have been added. No bribery-incidence regression or
enforcement event study is included. No structural c-intensity is calibrated
from the WGI scale. Compare each sample on its own reported support.

REPRODUCIBILITY
inputs/pip.csv and reference_inputs/ contain the data needed to rerun:
the original PIP response, the WGI Control of Corruption slice and prior
grouped panels for exact-key comparisons. The build prefers those bundled
paths and otherwise falls back to the session's original input locations.
The original full WGI workbook is not duplicated; its input hash is frozen
in the original provenance.json. Install requirements.txt and run
build_official.py, then make_report.py. Preserve this frozen results folder
and use fresh results subdirectories for reruns. Raw input hashes, selection
rules, excluded imputed records, selected spells, panels, 24 model fits,
coefficients, slopes, bootstrap draws and figures are saved. update_paper.py
records the manuscript integration used in this session; it requires the
earlier manuscript and is not needed to reproduce statistical results.
No PDF was generated.
'''
(HERE/'READ_ME_results.txt').write_text(text, encoding='utf-8')
print(text[:700]);print('Report prepared.')
