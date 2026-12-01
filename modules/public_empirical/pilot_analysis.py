"""Reproduce a limited public-profile comparison; no unsupported inference."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
source=json.loads((P/'raw/profile_pilot.json').read_text( encoding='utf-8'))
d=pd.DataFrame(source['rows'])
key=['country','survey_year','indicator','size']
assert not d.duplicated(key).any()
assert d['estimate'].dropna().between(0,100).all()
assert d.se.isna().all() and d.n.isna().all()
d.to_csv(P/'results/profile_pilot_long.csv',index=False)
wide=d.pivot(index=['country','survey_year','indicator'],columns='size',values='estimate').reset_index()
wide['small_minus_large_pp']=wide.small-wide.large
wide['inference']='Unavailable: profile lacks subgroup SE and covariance'
wide.to_csv(P/'results/profile_pilot_comparisons.csv',index=False)
primary=wide[wide.indicator=='bribery_incidence'].copy()
assert len(primary)==4 and (primary.small_minus_large_pp<0).all()
primary.to_csv(P/'results/bribery_incidence_pilot.csv',index=False)
fig,axes=plt.subplots(1,2,figsize=(11.8,4.4),sharex=True)
for ax,indicator,title in zip(axes,['bribery_incidence','tax_gifts'],['At least one bribe-payment request','Gifts expected in meetings with tax officials']):
    x=wide[wide.indicator==indicator].sort_values('country')
    for offset,size,color in zip([-.18,0,.18],['small','medium','large'],['#1f6a8a','#cd7b2f','#694c90']):
        ax.scatter(np.arange(len(x))+offset,x[size],label=size.capitalize(),color=color,s=55,zorder=3)
    ax.set_xticks(np.arange(len(x)),[f'{r.country}\n{r.survey_year}' for r in x.itertuples()])
    ax.set_title(title,fontsize=11);ax.set_ylabel('Published percentage');ax.set_ylim(0,47)
    ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
axes[0].legend(frameon=False,ncol=3,loc='upper left',fontsize=9)
fig.suptitle('Public Enterprise Surveys profiles: a four-survey pilot',fontsize=14)
fig.text(.5,.01,'Published point estimates only. Different reference years and transaction eligibility; no sampling intervals available.',ha='center',fontsize=9)
fig.tight_layout(rect=[0,.05,1,.93]);fig.savefig(P/'results/profile_size_comparison.png',dpi=180);plt.close(fig)
status=dict(completed='Four-profile descriptive pilot',surveys=4,source_records=len(d),
    observed_point_estimates=int(d.estimate.notna().sum()),
    countries=list(primary.country),overall_incidence_small_below_large=4,
    uncertainty_unavailable=True,full_WBES_indicator_analysis_run=False,
    Afrobarometer_analysis_run=False,
    outage_loss_surveys_available=int(wide.loc[wide.indicator=='outage_sales_loss','small'].notna().sum()),
    source_sha256=hashlib.sha256((P/'raw/profile_pilot.json').read_bytes()).hexdigest(),
    interpretation='Request incidence is not payment regressivity. Selection, service use and transaction types differ. No causal or significance claim.')
(P/'results/status.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8')
print(primary[['country','survey_year','small','medium','large','small_minus_large_pp']].to_string(index=False))
