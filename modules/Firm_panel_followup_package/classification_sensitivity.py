"""Complete the previously proposed employment-versus-sales classification check.
This sensitivity was specified after the main follow-up results, not retrospectively
represented as part of the initial frozen design. No sample or outcome is selected
by its resulting significance.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import analyse_panel as a
import numpy as np,pandas as pd,json
from datetime import datetime,timezone
R=a.R
plan=dict(status='Additional sensitivity fixed before fitting its coefficients, after main follow-up estimates were inspected',fixed_at_utc=datetime.now(timezone.utc).isoformat(),reason='Complete the previously proposed comparison of initial employment with initial sales classifications',rank='Initial sales percentile among all cleaned country-sector-wave firms with positive sales; freeze earliest observed interview before growth-survivor selection; missing initial sales rank remains missing.',models=['initial_sales_rank','employment_same_sales_rank_sample','initial_sales_rank_earlier_classification'],outcome='Same annual log revenue/worker growth, same controls and FE, conditional region-clustered inference; no significance-driven model choice.')
(R/'classification_addendum.json').write_text(json.dumps(plan,indent=2), encoding='utf-8')
p=a.panel.copy();p['sales_rank']=p.sales.where(p.sales.gt(0)).groupby([p.country,p.sector,p.year]).rank(pct=True,method='average');first=p.sort_values(['firm','year']).groupby('firm',sort=False).head(1)[['firm','sales_rank']]
m=a.exposure(a.panel,a.pairs).merge(first,on='firm',how='left',validate='many_to_one');m=m[m.sales_rank.notna()].copy();sales=m.copy();sales['Z']=sales.sales_rank-.5
models=[('initial_sales_rank',sales),('employment_same_sales_rank_sample',m),('initial_sales_rank_earlier_classification',sales[sales.initial_wave<sales.year_0])]
a.support=[];a.coeff=[]
for name,d in models:
 info,fit=a.growth(d);a.summarize(name,info,fit);print(name,info,fit['beta'][0] if fit else None,flush=True)
for file,new in [('coefficients.csv',a.coeff),('model_support.csv',a.support)]:
 old=pd.read_csv(R/file);old=old[~old.model.isin([n for n,d in models])];pd.concat([old,pd.DataFrame(new)],ignore_index=True).to_csv(R/file,index=False)
print('Sales-classification sensitivity complete.')
