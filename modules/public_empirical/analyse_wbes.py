"""Analyse public national indicators after an explicit, verified metadata mapping."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import pandas as pd
from scipy.stats import norm
P=Path(__file__).resolve().parent

def run(file,mapping,out):
 cfg=json.loads(mapping.read_text( encoding='utf-8'));cols=cfg['columns']
 required=['country','year','indicator','size','estimate','se','n']
 if any(not cols.get(k) for k in required):raise ValueError('Map the actual source columns first; do not guess them.')
 if len(set(cols[k] for k in required))!=len(required):raise ValueError('Distinct source columns are required for the seven mapped fields.')
 if cfg.get('geography_scope')!='national':raise ValueError('Only verified national records are in this design.')
 if cfg.get('unit_multiplier') is None:raise ValueError('Specify the verified conversion from source units to percentage points.')
 size_map=cfg['size_map'];targets=cfg['indicator_map']
 if set(size_map.values())!={'small','medium','large'}:raise ValueError('Map all three actual source size identifiers.')
 if not targets.get('bribery_incidence'):raise ValueError('Map the actual bribery-incidence identifier.')
 inv={v:k for k,v in targets.items() if v is not None};chunks=[];filtered=0
 for d in pd.read_csv(file,dtype=str,encoding=cfg.get('encoding','utf-8-sig'),chunksize=200000):
  absent=set(cols.values())-set(d.columns)
  if absent:raise ValueError('Source is missing mapped columns: '+','.join(absent))
  for column,allowed in cfg.get('filters',{}).items():
   if column not in d:raise ValueError('Missing filter column '+column)
   d=d[d[column].isin([str(x) for x in allowed])]
  d=d[d[cols['size']].isin(size_map)&d[cols['indicator']].isin(inv)]
  filtered+=len(d)
  if len(d):chunks.append(d[[cols[x] for x in required]].rename(columns={cols[x]:x for x in required}))
 if not chunks:raise ValueError('No rows match the verified metadata mapping.')
 d=pd.concat(chunks,ignore_index=True)
 d['size']=d['size'].map(size_map);d['indicator']=d['indicator'].map(inv)
 d['year']=pd.to_numeric(d.year,errors='raise')
 if not (d.year%1==0).all():raise ValueError('Survey years are not integral.')
 d.year=d.year.astype(int)
 for c in ['estimate','se','n']:d[c]=pd.to_numeric(d[c],errors='coerce')
 d['estimate']*=cfg['unit_multiplier'];d['se']*=cfg['unit_multiplier']
 key=['country','year','indicator','size']
 if d.duplicated(key).any():raise ValueError('Duplicate country/year/indicator/size rows. Resolve geographic or subgroup filters; no silent averaging.')
 d['point_eligible']=d.estimate.between(0,100)&(d.n>=30)
 base=d[(d.indicator=='bribery_incidence')&d.point_eligible]
 waves=base.groupby(['country','year']).size().reset_index(name='sizes')
 waves=waves[waves.sizes==3].sort_values('year').groupby('country',as_index=False).tail(1)
 selected=d.merge(waves[['country','year']],on=['country','year'],how='inner')
 rows=[]
 for (country,year,indicator),g in selected.groupby(['country','year','indicator']):
  g=g.set_index('size')
  if not {'small','medium','large'}<=set(g.index):continue
  s,m,l=(g.loc[x] for x in ['small','medium','large'])
  if not (s.point_eligible and m.point_eligible and l.point_eligible):continue
  delta=s.estimate-l.estimate
  safe=bool(s.se>0 and l.se>0 and 0<s.estimate<100 and 0<l.estimate<100)
  se_upper=s.se+l.se if safe else np.nan
  rows.append(dict(country=country,year=int(year),indicator=indicator,small=s.estimate,medium=m.estimate,large=l.estimate,
    small_minus_large_pp=delta,small_se=s.se,large_se=l.se,small_n=s.n,medium_n=m.n,large_n=l.n,
    difference_se_lower_bound=abs(s.se-l.se) if safe else np.nan,difference_se_upper_bound=se_upper,
    conservative_normal_ci_low=delta-norm.ppf(.975)*se_upper,conservative_normal_ci_high=delta+norm.ppf(.975)*se_upper,
    interval_note='Normal approximation using SE_small + SE_large; covariance unavailable. Boundary/zero-SE cases receive no interval.'))
 out.mkdir(exist_ok=True,parents=True)
 selected.to_csv(out/'selected_indicator_records.csv',index=False)
 pd.DataFrame(rows).to_csv(out/'size_comparisons.csv',index=False)
 status=dict(status='Run on supplied public indicator CSV',sha256=hashlib.sha256(file.read_bytes()).hexdigest(),mapping=cfg,
   filtered_rows=filtered,selected_surveys=len(waves),comparisons=len(rows),
   rule='Latest survey per country with all three bribery-incidence sizes and n>=30 in each. Other indicators use that same country-survey.',
   scope='Descriptive national size-group means; request incidence is not a payment burden, and outage losses are not attributed to corruption.')
 (out/'status.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8');print(json.dumps(status,indent=2))

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('file',type=Path);ap.add_argument('--mapping',type=Path,required=True)
 ap.add_argument('--out',type=Path,default=P/'results/wbes');a=ap.parse_args();run(a.file,a.mapping,a.out)
