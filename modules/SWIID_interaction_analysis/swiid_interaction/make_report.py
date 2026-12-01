
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,html,hashlib,shutil,zipfile
import pandas as pd
P=Path(__file__).resolve().parent; R=P/'results'; a=json.loads((R/'sample_audit.json').read_text( encoding='utf-8')); design=json.loads((P/'design.json').read_text( encoding='utf-8'))
m=pd.read_csv(R/'models.csv'); c=pd.read_csv(R/'coefficients.csv'); sl=pd.read_csv(R/'slopes.csv'); pk=pd.read_csv(R/'stationary_points.csv'); v=json.loads((R/'validation.json').read_text( encoding='utf-8'))
def table(df):return df.to_html(index=False,border=0,float_format=lambda x:f'{x:.4f}',na_rep='—',escape=True)
primary='mkt_lag3_interaction'; sup=a['support']['3']; pj=m.loc[m.model==primary,'interaction_wald_asymptotic_p'].iloc[0]; dj=m.loc[m.model=='disp_lag3_interaction','interaction_wald_asymptotic_p'].iloc[0]
intro=f'''<h1>Public-service quality as a moderator</h1><p class="lead">The fixed-design SWIID analysis does not provide clear evidence that initial public-service quality changes the corruption–inequality relationship.</p>
<p>All 100 uncertainty draws were used in every specification. The main sample contains <b>{a['N']:,} country-years in {a['countries']} countries, {a['year_min']}–{a['year_max']}</b>. No factor or lag was selected for statistical significance. The market-income, three-year-lag interaction diagnostic has p={pj:.3f}; the disposable-income counterpart has p={dj:.3f}. These are asymptotic pooled joint Wald diagnostics, not exact finite-sample multiple-imputation tests.</p>
<h2>Mechanism and design fixed before estimation</h2><p>The model's peak c†=[1+W(vQ₀/e)]/δ increases with initial service quality Q₀, holding other parameters fixed. This motivates testing whether initial service quality modifies the conditional shape. It does not imply that weak service quality always makes corruption more unequalizing. The first verbal suggestion that weaker services necessarily imply stronger effects was refined before fitting, on the basis of this expression.</p>
<p>The moderator Z is the country mean of WGI Government Effectiveness scores in 1996, 1998 and 2000 (all three required), standardized once across the eligible countries with equal country weights. It is a broad proxy for initial service quality and government capacity; it does not directly measure service reliability, household exposure or statutory services withheld.</p>
<p><b>Equation:</b> Giniᵢₜ = αᵢ + λₜ + β₁Dᵢ,ₜ₋ₖ + β₂D²ᵢ,ₜ₋ₖ + η₁Dᵢ,ₜ₋ₖZᵢ + η₂D²ᵢ,ₜ₋ₖZᵢ + uᵢₜ. D=1−CCScore/100, so larger values mean more corruption. Z's main effect is absorbed by country fixed effects. Ginis are in 0–100 points.</p>
<p>The primary specification uses the market-income Gini and k=3. Disposable-income Gini and k=0,1,5 are pre-specified sensitivities, with the same country-year observations throughout. Models without interactions are benchmarks. The primary outcome follows the producer-earnings mechanism; household disposable income is also reported because taxes and transfers can change the final distribution. No controls for average income or contemporaneous service quality have been added. This remains an exploratory conditional association, not a fully specified or identified causal inequality model.</p>
<p>The design was saved at {html.escape(design['fixed_at_utc'])}, before regression coefficients were computed. This is an internal analysis plan, not an external preregistration. A subsequent country-name encoding correction restored eligible observations without changing the design. The corrected sample includes Brunei, Côte d’Ivoire and São Tomé and Príncipe where eligible. Historical entities and unmatched territories are not forced onto present-country identifiers.</p>
<h2>Support limits what can be learned</h2><p>For the three-year lag, D and Z correlate {sup['corr_D_Z']:.3f}. The overlap of the central 10th–90th percentile D ranges in the below- and above-median Z groups is only <b>{sup['overlap'][0]:.3f}–{sup['overlap'][1]:.3f}</b>, containing {sup['N_in_overlap']} country-years in {sup['countries_in_overlap']} countries. All observations remain in estimation; this overlap restricts where we summarize slopes. These broad groups do not guarantee dense support at each precise Z value.</p>
<p>The low and high moderator values are country percentiles 25 and 75: original GE scores {a['GE25']:.2f} and {a['GE75']:.2f}. Their standardized values are {a['Z25']:.3f} and {a['Z75']:.3f}. No alternate moderator was searched when overlap proved limited.</p>
<h2>Primary conditional slopes</h2><p>Entries below are local changes in Gini points per 0.1 increase in D (0.1 times the derivative), with 95% intervals. They are not the exact finite change over a 0.1 interval. Every primary endpoint interval includes zero.</p>'''
body=intro+table(sl[sl.model==primary][['Z','D','endpoint','estimate','lo','hi','df','p']])
body+='''<h2>Turning points are weakly determined</h2><p>The point estimates below are stationary points of the fitted quadratic at the two Z values. A point estimate alone is insufficient to establish a hump. Inverting the scalar derivative test over D∈[0,1], at grid spacing 0.0005, retains the entire interval at both moderator values in the primary specification. Thus the data do not locate a peak. These are confidence sets restricted to the feasible proxy scale, not bounded Fieller intervals on the entire real line. Left/right counts describe observations relative to the point estimate, not precision. Group counts use below-/above-median Z respectively.</p>'''
body+=table(pk[pk.model==primary].drop(columns=['model','z']))
body+='''<h2>Every pre-specified outcome and lag</h2><p>The interaction diagnostic tests η₁=η₂=0 jointly using the pooled covariance and a χ²₂ reference distribution. It is asymptotic and does not use finite-sample MI joint degrees of freedom. All eight interaction models are shown. There is no robust evidence for this moderator; this does not establish that the mechanism is absent.</p>'''+table(m[m.interaction][['outcome','lag','N','countries','interaction_wald_chi2','interaction_wald_asymptotic_p','primary']])
body+='''<h2>Estimation and uncertainty</h2><p>In each of SWIID 9.92's 100 draws, OLS absorbs country intercepts and includes calendar-year effects. Each draw has a CR1 covariance clustered by country, with G/(G−1)·(N−1)/(N−rank) correction, including absorbed effects in rank. Coefficients and covariance matrices are pooled by Rubin's rules: T=Ū+(1+1/100)B. Scalar coefficients and contrasts use Barnard–Rubin degrees of freedom, setting complete-data reference df to G−1 (a cluster-based convention). Confidence intervals therefore include both SWIID outcome uncertainty and within-draw cluster-robust estimation uncertainty. They do not include uncertainty in either WGI proxy or cross-country residual dependence beyond country clusters.</p>
<p>The supplied SWIID documentation instructs users to analyze all 100 draws rather than regress only the summary means. Sources: supplied SWIID 9.92 archive and SWIIDv9_92.bib (Solt, 2020; April 2026 release); supplied WGI 2026 workbook. <a href="https://amices.org/mice/reference/pool.scalar.html">Official mice documentation</a> describes scalar Rubin pooling and Barnard–Rubin inference. The bundled older-version SWIID usage PDF has stale version references; the actual current .dta columns, not those example filenames, are used.</p>
<h2>Implications for the paper</h2><p>This is a transparent test of one theory-motivated moderator, with uncertainty propagated consistently. It does not strengthen the evidence for a conditional hump: the interaction is imprecise, the comparison range is narrow, and the stationary points are poorly located. Retain it as exploratory country-level evidence or an appendix; continue to prioritize firm-level tests of payment burdens and earnings/productivity dispersion. Do not describe baseline GE as an exogenous service-quality treatment, infer that lags solve reverse causality, or interpret market-versus-disposable results as an identified redistribution channel.</p>
<h2>All coefficients, including benchmarks</h2>'''+table(c[['model','term','estimate','se','lo','hi','df','p']])
body+='<h2>All conditional endpoint slopes</h2>'+table(sl[['model','Z','D','endpoint','estimate','lo','hi','p']])
body+='<h2>Validation and reproducibility</h2><p>The absorbed implementation was compared with full country and year dummy OLS for the first primary draw. Maximum absolute coefficient difference: '+f"{v['max_beta_error_full_dummy']:.2e}; covariance difference: {v['max_cov_error_full_dummy']:.2e}. Both ranks equal {v['full_rank']}."+'</p><p>The companion archive contains the fixed design and its hash, executable analysis, all 100 draw-specific coefficient estimates and cluster standard errors, covariance matrices, sample membership, baseline scores, country crosswalk, support diagnostics and all results. Original SWIID and WGI input files are required to rerun; they are not duplicated in the archive.</p>'
style='body{max-width:1100px;margin:40px auto;padding:0 24px;font:16px/1.55 system-ui,sans-serif;color:#172b36}h1{font-size:32px}h2{margin-top:34px;color:#174c5e}.lead{font-size:20px}table{border-collapse:collapse;font-size:13px;display:block;overflow-x:auto;margin:20px 0}th,td{padding:7px 10px;border-bottom:1px solid #dae3e8;text-align:right;white-space:nowrap}th{background:#eaf1f4}td:first-child,th:first-child{text-align:left}a{color:#176279}@media print{body{max-width:none;margin:0}table{font-size:10px}h2{break-after:avoid}}'
(P/'SWIID_interaction_report.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>SWIID interaction analysis</title><style>'+style+'</style><body>'+body+'</body></html>', encoding='utf-8')
readme='''Fixed-design SWIID interaction analysis — 5 November 2026

Open SWIID_interaction_report.html for interpretation. See design.json and its SHA-256 hash for the design recorded before fitting. This is not external preregistration.

Reproduction: Python 3 with numpy, pandas, scipy and openpyxl. Unzip into a project directory. Place the originally supplied swiid9_92.dta in swiid_analysis/swiid9_92/ and wgidataset_with_sourcedata-2026.xlsx in upload/. Then run from the project root:
  OPENBLAS_NUM_THREADS=1 python swiid_interaction/analyse.py
  python swiid_interaction/make_report.py

The archive includes the exact CC input slice and country aliases used. No country-year interpolation. All 100 outcome draws are used, not only posterior means. A draw number is kept together across countries and outcomes. All specifications use the same observations. Modelled SWIID values remain modelled even though no interpolation was performed by this analysis.

Results/*.npz store Q (100 x p), U (100 x p x p), pooled coefficient mean, within/between covariance and total covariance. Term order is D,D2 (benchmark); D,D2,D_Z,D2_Z (interaction). Draw coefficients CSV includes each within-draw cluster SE. Cluster correction includes all fixed effects.

Joint interaction p-values are explicitly asymptotic pooled Wald diagnostics, not finite-sample D1 tests. Scalar inference uses Rubin pooling and Barnard–Rubin df with G-1 reference cluster df. No significance-driven factor, outcome, lag, sample, or normalization selection.

The manuscript has not been overwritten by this exploratory analysis. Read the report before deciding where these results belong in the paper.
'''
(P/'README.txt').write_text(readme, encoding='utf-8')
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in []} if False else {}
for source in ['upload/wgidataset_with_sourcedata-2026.xlsx','swiid_analysis/swiid9_92/swiid9_92.dta']:
 path=P.parent/source;manifest[source]={'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
(P/'input_checksums.json').write_text(json.dumps(manifest,indent=2), encoding='utf-8')
with zipfile.ZipFile(P.parent/'SWIID_interaction_analysis.zip','w',zipfile.ZIP_DEFLATED) as z:
 for path in sorted(P.rglob('*')):
  if path.is_file():z.write(path,path.relative_to(P.parent))
 for extra in ['official_pip/reference_inputs/wgi_cc_2026.csv','swiid_analysis/country_aliases.json']:
  z.write(P.parent/extra,extra)
print(P/'SWIID_interaction_report.html');print(P.parent/'SWIID_interaction_analysis.zip')
