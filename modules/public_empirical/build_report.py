"""Build self-contained report from completed real-data results; never fixtures."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,base64,html
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from weighted_regression import holm
P=Path(__file__).resolve().parent
s=pd.read_csv(P/'results/afro/service_gradients.csv');q=pd.read_csv(P/'results/afro/clinic_cooccurrence.csv');f=pd.read_csv(P/'results/afro/fear_diagnostic.csv');w=pd.read_csv(P/'results/wbes/size_comparisons.csv')
labels={'school':'Schools','clinic':'Clinics / hospitals','documents':'Identity documents','police_assistance':'Police assistance','medicine_shortage':'Medicine / supply shortage','staff_absence':'Medical personnel problem','long_wait':'Long waiting time','poor_facility':'Poor facilities'}
def fmt(x):return f'{x:.2f}' if pd.notna(x) else '—'
def pformat(x):return '<0.001' if x<.001 else f'{x:.3f}'
def estimates(d,key,adjusted=False):
 out=[]
 for r in d.itertuples():
  out.append({'Outcome':labels.get(getattr(r,key),getattr(r,key)), 'Difference (pp)':fmt(r.estimate_pp),'95% CI':f'[{r.ci_low_pp:.2f}, {r.ci_high_pp:.2f}]','N':f'{r.n:,}','Countries':r.countries,'p':pformat(r.p),**({'Holm p':pformat(r.holm_p)} if adjusted else {})})
 return pd.DataFrame(out).to_html(index=False,escape=True,border=0)
fig,axes=plt.subplots(1,3,figsize=(13,4.2),layout='constrained')
for ax,(outcome,title) in zip(axes,[('contact','Service contact'),('any_bribe','Bribery among service contacts'),('difficulty','Difficulty among service contacts')]):
 g=s[s.outcome==outcome];yy=np.arange(len(g))
 ax.errorbar(g.estimate_pp,yy,xerr=np.array([g.estimate_pp-g.ci_low_pp,g.ci_high_pp-g.estimate_pp]),fmt='o',capsize=3,color='#166b87')
 ax.set_yticks(yy,[labels[v] for v in g.service]);ax.invert_yaxis();ax.axvline(0,color='gray',lw=.8);ax.set_title(title,fontsize=11);ax.set_xlabel('Cash-deprived minus never-deprived (pp)');ax.grid(axis='x',alpha=.15)
fig.suptitle('Afrobarometer Round 9: resource gradients\nCountry and residence effects; equal country weights; country-clustered 95% intervals',fontsize=12)
fig.savefig(P/'results/afro_resource_gradients.png',dpi=170);plt.close(fig)
img=base64.b64encode((P/'results/afro_resource_gradients.png').read_bytes()).decode()
summary=[]
for k,g in w.groupby('indicator'):
 summary.append({'Indicator':k.replace('_',' '),'Countries':len(g),'Small > large':int((g.small_minus_large_pp>0).sum()),'Small < large':int((g.small_minus_large_pp<0).sum()),'Equal':int((g.small_minus_large_pp==0).sum()),'Median small−large (pp)':fmt(g.small_minus_large_pp.median())})
audit=json.loads((P/'results/wbes_file_audit.json').read_text( encoding='utf-8'))
secondary=s[s.outcome=='difficulty'].copy();secondary['extra_holm_p']=holm(secondary.p)
secondary[['service','p','extra_holm_p']].to_csv(P/'results/afro/difficulty_multiplicity_supplement.csv',index=False)
body='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Public-data empirical exercises: completed results</title><style>body{font:16px/1.6 system-ui,sans-serif;max-width:1160px;margin:38px auto;padding:0 24px;color:#173342}h1{line-height:1.2}h2{margin-top:36px}table{border-collapse:collapse;width:100%;font-size:14px;margin:18px 0}th,td{padding:9px;border-bottom:1px solid #d3dde0;text-align:right}th:first-child,td:first-child{text-align:left}th{background:#eaf2f5}img{max-width:100%}.scope{background:#eaf2f5;padding:18px}.scroll{overflow:auto}code{overflow-wrap:anywhere}</style>
<h1>Public-data empirical exercises: completed results</h1><p>12 November 2026 · Corruption and inequality</p>
<p class="scope"><b>The strongest result concerns unequal access to services, rather than a universal bribery gradient.</b> The uploaded Afrobarometer file contains 53,444 respondents in 39 countries. The supplied WBES extract supports eligible primary size comparisons for 92 countries. These are completed analyses of supplied public data, replacing the earlier four-country pilot as the main exercise.</p>
<h2>What the evidence contributes</h2><ul><li>Cash-deprived respondents report greater difficulty obtaining all four services. This is consistent with unequal access, but does not show that corruption caused the disadvantage.</li><li>Clinic bribery co-occurs with medicine shortages, medical personnel problems, long waits and poor facilities. These are reports from the same respondent and reference period, not necessarily one episode or provider.</li><li>No conditional deprivation–bribery coefficient survives correction across the eight primary contact/bribery tests. The firm-size incidence comparisons also have mixed signs.</li><li>Perceived reporting fear is greater among cash-deprived respondents. Actual complaints, implemented redress, official sanctions and the full distribution–monitoring–corruption feedback remain unobserved.</li></ul>
<h2>1. Household public-service diagnostics</h2><p>Exposure is any reported cash-income deprivation in the previous year (Q6E=1–4), compared with never (0). This is contemporaneous deprivation, not monetary income, credit access, initial wealth or wealth concentration. Weighted linear probability models include country and urban/rural/peri-urban effects. Within-country household weights are normalized so each country has equal total weight in each estimation sample. Reported intervals use country-clustered CR1 covariance with t(38) critical values. They are conditional-model intervals, not full sample-design or causal inference.</p>
<img alt="Resource gradients for service contact, conditional bribery and difficulty" src="data:image/png;base64,'''+img+'''">
<h3>Primary family: service contact</h3>'''+estimates(s[s.outcome=='contact'],'service',True)+'''
<h3>Primary family: any bribe among contacts</h3>'''+estimates(s[s.outcome=='any_bribe'],'service',True)+'''
<p>Holm p-values above are calculated jointly across all eight primary coefficients. Clinic contact is the only primary result remaining below 0.05 after correction. The positive document-bribery coefficient has unadjusted p=0.017 but adjusted p=0.122. Noncontacts are excluded from conditional bribery, never assigned zero. Conditioning on contact can select different populations; no comparison identifies a structural payment schedule.</p>
<h3>Secondary family: difficulty obtaining service, among contacts</h3>'''+estimates(s[s.outcome=='difficulty'],'service')+'''
<p>Difficulty means difficult or very difficult (B=3–4). The original design designated these outcomes secondary without a multiplicity family. As an additional conservative reporting check, Holm adjustment across these four secondary coefficients leaves all four below 0.013; this check is separate from the eight primary tests and does not redefine them.</p>
<h3>Clinic bribery and service problems</h3>'''+estimates(q,'outcome',True)+'''
<p>These coefficients compare clinic contacts who report any bribe with those reporting none, controlling for cash deprivation, country and residence. Each problem is any occurrence versus never. Holm adjustment covers these four coefficients separately. Results are co-occurrence, not proof of deliberate withholding, the effectiveness of payment, or corruption-induced earnings losses. Need, visit frequency, facility selection and reporting tendencies could generate part of the association.</p>
<h3>Supplementary perceived reporting risk</h3>'''+estimates(f,'outcome')+'''
<p>Q39B distinguishes perceived retaliation or negative consequences from safe reporting. The cash-deprivation association is +5.58 percentage points (95% CI 2.82 to 8.35). This single supplementary diagnostic is not actual reporting behaviour or effective redress. It cannot establish the monitoring derivative with respect to inequality.</p>
<h2>2. Firm-size comparisons in the supplied WBES extract</h2><p>Use national, Global-methodology estimates for small (5–19 workers), medium (20–99) and large (100+) firms. Choose the latest survey within the supplied extract having eligible bribery-incidence estimates and at least 30 observations in each size group. Match secondary indicators to the same selected survey, again requiring three eligible groups. Selected surveys span 2006–2024. Counts describe countries represented in this extract, not a representative global sample.</p>'''+pd.DataFrame(summary).to_html(index=False,border=0)+'''
<p>Bribery incidence uses graft3; tax-meeting gifts corr1; construction-permit gifts corr8. Neither bribery incidence nor firm size measures the monetary bribe share of producer income. Different transaction composition, sector mix and disclosure can affect size differences. No public aggregate regression here tests the regressive-payment lemma.</p>
<p><b>Source limitation:</b> the supplied CSV contains 1,048,575 valid rows covering 127 economies and 294 surveys, followed by a malformed record. It ends partway through the Slovakia 2019 survey. We exclude that entire partial survey and the malformed record before selection. Consequently these are latest eligible surveys in an incomplete supplied extract, not a full global download or current 2026 coverage.</p>
<p>Individual survey results, subgroup sample counts and standard errors are retained below and in CSV. Between-size covariance is unavailable. Where both estimates are interior and both standard errors positive, the normal interval uses the conservative bound SE(small−large) ≤ SE(small)+SE(large). Boundary or zero-SE cases have no interval. These are approximate per-comparison intervals without family-wise adjustment, not conventional independent-group tests.</p>
<p>The file provides bready_in4_median for outage-loss shares. This median is not substituted for the mean loss-share comparison in the design. That planned exercise remains unavailable from these inputs, and outages are not attributed to corruption.</p>
<h2>3. Implications for the paper</h2><table><thead><tr><th>Model implication</th><th>Completed evidence</th><th>Permissible conclusion</th></tr></thead><tbody><tr><td>Regressive producer bribe payments</td><td>Firm size-group request incidence; household conditional bribery</td><td>No monetary payment-share test. Signs are mixed or imprecise.</td></tr><tr><td>Corruption-induced earnings losses</td><td>Household service difficulty and clinic problem co-occurrence</td><td>Service-access analogue only; no earnings effect or causal withholding.</td></tr><tr><td>Inequality hump</td><td>Not estimated by these new exercises</td><td>Retain earlier country results with their existing limitations. No new confirmation.</td></tr><tr><td>Inequality → monitoring → corruption</td><td>Deprivation and perceived reporting fear</td><td>One descriptive link; concentration, implemented monitoring and official response remain untested.</td></tr></tbody></table>
<p>The generalized theory can accommodate heterogeneous service dependence and monitoring effectiveness. These data motivate those margins but do not identify their structural parameters. The paper should describe the exercises as supporting diagnostics, retaining negative results and separating households from producers. A completed empirical feedback test should not be claimed.</p>
<h2>4. Reproducibility and checks</h2><p>The exploratory design was written after the published-profile pilot and before these bulk inputs; it is not preregistered. design.json and its hash are preserved. implementation_audit.txt records source-based exclusions. The package contains both original inputs, the selected numeric household extract, verified WBES mapping, analysis and report code, machine-readable results, and source hashes.</p>
<p>The runtime lacked pyreadstat, so a strict local reader decoded the SAV file’s classic compression. Validation checks the header, dictionary storage positions, complete declared unit count, 39 valid country codes and unique respondent keys, plus independent streaming comparisons of 126 numeric checkpoints and a compression-opcode fixture. A separate weighted Frisch–Waugh–Lovell calculation reproduces the clinic-difficulty coefficient and clustered standard error. This does not constitute cross-validation against a separate SPSS implementation. Fixture checks are labelled software checks and kept separate from survey estimates.</p>
<h2>Sources</h2><ul><li><a href="https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/methodology/Indicator-Description.pdf">Official WBES indicator definitions</a>; supplied CSV snapshot dated 11 November 2024.</li><li><a href="https://www.afrobarometer.org/wp-content/uploads/2025/07/AB_R9.MergeCodebook_25Jun24.final_.pdf">Afrobarometer Round 9 codebook</a>; supplied 39-country merged SAV updated 4 June 2025. Variable labels were also checked directly in the SAV dictionary.</li></ul>
<details><summary>All eligible country size comparisons (expand)</summary><div class="scroll">'''+w.to_html(index=False,border=0,float_format=lambda x:f'{x:.3f}')+'''</div></details><p>The main manuscript has not been overwritten. A standalone LaTeX results insert is included for integration alongside its testable implications.</p></html>'''
(P/'Public_data_empirical_report.html').write_text(body, encoding='utf-8')
print('Built completed-data report')
