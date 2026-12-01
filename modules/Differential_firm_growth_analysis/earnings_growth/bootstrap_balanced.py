"""Post-fit inference extension for the pre-specified equal-country sensitivity.
Replays the identical primary-bootstrap region/firm draws; no new specification.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import json
import numpy as np
import pandas as pd
from analyse import panel,pairs,measure,fit,P,R
prior=pd.read_csv(R/'bootstrap_draws.csv');blocks={}
for geo,block in panel.groupby('geo',sort=False):
 block=block.reset_index(drop=True);ids,levels=pd.factorize(block.firm);sub=pairs[pairs.geo.eq(geo)].copy();mapping={a:i for i,a in enumerate(levels)};sub['fid']=sub.firm.map(mapping);blocks[geo]=(block,ids,levels,sub)
groups={c:z.geo.unique() for c,z in panel.groupby('country')};rng=np.random.default_rng(20261105);draws=[];errors=[]
for draw in range(499):
 parts=[];copy=0
 for country,geos in groups.items():
  for geo in rng.choice(geos,len(geos),replace=True):
   block,ids,levels,sub=blocks[geo];freq=rng.multinomial(len(levels),np.full(len(levels),1/len(levels)));ss=sub.copy();ss['weight']=freq[ss.fid.astype(int).to_numpy()];out=measure(block,ss,freq[ids],tag=f'|copy{copy}');copy+=1
   if len(out):parts.append(out[out.primary_outcome_ok])
 data=pd.concat(parts,ignore_index=True);info,ans=fit(data,equal_country=True,cov=False,support=False);draws.append(dict(draw=draw+1,theta=ans['beta'][0] if ans else np.nan,N=info['N']))
 if draw in [0,99,199,299,398,498]:
  _,check=fit(data,cov=False,support=False);err=abs(check['beta'][0]-prior.loc[draw,'linear_theta1']);errors.append(float(err));assert err<1e-10
 if (draw+1)%100==0:print('Equal-country bootstrap',draw+1,flush=True)
b=pd.DataFrame(draws);b.to_csv(R/'bootstrap_equal_country.csv',index=False);summary={'requested':499,'successful':int(b.theta.notna().sum()),'percentile_95':b.theta.quantile([.025,.975]).tolist(),'same_resample_replay_max_error':max(errors),'status':'Post-fit inference addition for an already pre-specified sensitivity; no new coefficient specification'};(R/'bootstrap_equal_country_summary.json').write_text(json.dumps(summary,indent=2), encoding='utf-8');print(summary)
