"""Propagate exposure uncertainty for every prespecified dispersion check.
The same random stream replays the primary bootstrap, with a coefficient check.
Run after analyse_panel.py finishes.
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
import json
import numpy as np
import pandas as pd
from scipy import stats
from pathlib import Path
P=a.P;R=a.R
# Inference-only addition: all originally specified dispersion outcomes, not a
# choice between outcomes based on their conventional significance.
addendum=dict(status='Inference extension after inspection of conventional coefficients, before inspecting IQR bootstrap results',reason='Complete bootstrap reporting for both predefined dispersion sensitivities, using exactly the original region/firm draws; no new outcome, threshold or country selection.',models=['balanced_sd','balanced_iqr','balanced_sd_baseline_control'],seed=20261109)
(R/'dispersion_inference_addendum.json').write_text(json.dumps(addendum,indent=2), encoding='utf-8')
boot=pd.read_csv(R/'bootstrap_draws.csv');blocks={}
for geo,p in a.panel.groupby('geo',sort=False):
 p=p.reset_index(drop=True);ids,lev=pd.factorize(p.firm);q=a.pairs[a.pairs.geo.eq(geo)].copy();q['fid']=q.firm.map(dict(zip(lev,range(len(lev)))));blocks[geo]=(p,ids,lev,q)
groups={c:p.geo.unique() for c,p in a.panel.groupby('country')};rng=np.random.default_rng(20261109);rows=[];max_error=0.
for rep in range(len(boot)):
 chunks=[];j=0
 for country,geos in groups.items():
  for geo in rng.choice(geos,len(geos),replace=True):
   p,ids,lev,q=blocks[geo];f=rng.multinomial(len(lev),np.full(len(lev),1/len(lev)));qq=q.copy();qq['weight']=f[qq.fid.to_numpy(int)];z=a.exposure(p,qq,f[ids]);z['geo']=z.geo+'|'+str(j);z['market']=z.market+'|'+str(j);j+=1;chunks.append(z)
 cells=a.dispersion_cells(pd.concat(chunks,ignore_index=True));row=dict(draw=rep+1)
 for name,y,base in [('balanced_sd','g_sd',False),('balanced_iqr','g_iqr',False),('balanced_sd_baseline_control','g_sd',True)]:
  info,fit=a.cellfit(cells,y,base,cov=False,support_check=False)
  for j in range(2):row[name+'_b'+str(j+1)]=fit['beta'][j] if fit else np.nan
 for j in range(2):
  col='balanced_sd_b'+str(j+1)
  if np.isfinite(row[col]) and np.isfinite(boot.iloc[rep][col]):max_error=max(max_error,abs(row[col]-boot.iloc[rep][col]))
 rows.append(row)
 if (rep+1)%100==0:print('Replayed',rep+1,flush=True)
assert max_error<1e-8
pd.DataFrame(rows).to_csv(R/'dispersion_bootstrap_all.csv',index=False)
(R/'dispersion_replay_validation.json').write_text(json.dumps(dict(max_SD_coefficient_replay_error=max_error,draws=len(boot)),indent=2), encoding='utf-8')
# Joint conditional F diagnostics and explicit endpoint associations for every
# dispersion definition, paired with exposure-recomputing percentile intervals.
cells=pd.read_csv(R/'balanced_dispersion_cells.csv');db=pd.DataFrame(rows);ends=np.quantile(cells.B0,[.1,.9]);out=[];joint=[]
for name,y,base in [('balanced_sd','g_sd',False),('balanced_iqr','g_iqr',False),('balanced_sd_baseline_control','g_sd',True)]:
 info,fit=a.cellfit(cells,y,base);b=fit['beta'][:2];V=fit['V'];W=b@np.linalg.solve(V,b);joint.append(dict(model=name,joint_F=W/2,df_num=2,df_den=info['regions']-1,p=stats.f.sf(W/2,2,info['regions']-1)))
 for lab,B in zip(['p10','p90'],ends):
  L=np.array([.1,.2*B]);est=L@b;se=np.sqrt(L@V@L);vals=.1*db[name+'_b1']+.2*B*db[name+'_b2'];out.append(dict(model=name,endpoint=lab,B0=B,estimate=est,region_lower=est-stats.t.ppf(.975,info['regions']-1)*se,region_upper=est+stats.t.ppf(.975,info['regions']-1)*se,bootstrap_lower=vals.quantile(.025),bootstrap_upper=vals.quantile(.975),bootstrap_success=vals.notna().sum()))
m=a.exposure(a.panel,a.pairs);info,fit=a.growth(m,quad=True);b=fit['beta'][:2];joint.append(dict(model='lag_quadratic',joint_F=(b@np.linalg.solve(fit['V'],b))/2,df_num=2,df_den=info['regions']-1,p=stats.f.sf((b@np.linalg.solve(fit['V'],b))/2,2,info['regions']-1)))
pd.DataFrame(out).to_csv(R/'dispersion_slopes.csv',index=False);pd.DataFrame(joint).to_csv(R/'joint_tests.csv',index=False)
# Bootstrap both-end sign criterion without calling percentile signs a joint test.
summary={col:dict(success=int(db[col].notna().sum()),requested=len(db),lower=float(db[col].quantile(.025)),upper=float(db[col].quantile(.975))) for col in db.columns if col!='draw'}
(R/'dispersion_bootstrap_summary.json').write_text(json.dumps(summary,indent=2), encoding='utf-8');print('All dispersion replay checks passed; all predefined sensitivity intervals retained.',flush=True)
