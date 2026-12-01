"""Coding and weighting checks on a constructed fixture; no survey results."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,tempfile
import numpy as np
import pandas as pd
from analyse_afro import prepare,analyse
from analyse_wbes import run as run_wbes
from contextlib import redirect_stdout
import io
from weighted_regression import fit,holm
P=Path(__file__).resolve().parent
rng=np.random.default_rng(12112026);N=2400
d=pd.DataFrame({'COUNTRY':np.repeat(np.arange(2,26),100),'RESPNO':[f'TEST{i}' for i in range(N)],
 'URBRUR':rng.integers(1,4,N),'WITHINWT_HH':rng.uniform(.4,2,N),'Q6E':rng.integers(0,5,N),'Q39B':rng.integers(0,2,N)})
for p in ['Q40','Q41','Q42','Q43']:
 d[p+'A']=rng.integers(0,2,N);d[p+'B']=np.where(d[p+'A']==1,rng.integers(1,5,N),7)
 d[p+'C']=np.where(d[p+'A']==1,rng.integers(0,4,N),7)
for code in ['Q41E','Q41F','Q41G','Q41H']:d[code]=np.where(d.Q41A==1,rng.integers(0,4,N),7)
d.loc[0,['Q40A','Q40C']]=[0,0]
d.loc[1,['Q40A','Q40C']]=[1,7]
d.loc[2,['Q40A','Q40C']]=[1,0]
d.loc[3,['Q40A','Q40C']]=[1,1]
d.loc[4,'Q6E']=8
base,long,audit=prepare(d);school=long[long.service=='school'].reset_index(drop=True)
assert np.isnan(school.loc[0,'any_bribe']) and school.loc[0,'contact']==0
assert np.isnan(school.loc[1,'any_bribe'])
assert school.loc[2,'any_bribe']==0 and school.loc[3,'any_bribe']==1
assert np.isnan(school.loc[4,'cash_deprivation'])
a=fit(school,'contact','cash_deprivation');changed=school.copy()
changed['weight']*=changed.COUNTRY.map({c:float(c*c+1) for c in changed.COUNTRY.unique()})
b=fit(changed,'contact','cash_deprivation')
assert abs(a['estimate_pp']-b['estimate_pp'])<1e-10
assert abs(a['se_pp']-b['se_pp'])<1e-10
assert np.allclose(holm([.01,.03,.04]),[.03,.06,.06])
try:prepare(pd.concat([d,d.iloc[[0]]],ignore_index=True))
except ValueError:pass
else:raise AssertionError('Duplicate respondent check failed')
with tempfile.TemporaryDirectory() as tmp:
 temp=Path(tmp);file=temp/'constructed_fixture.csv';d.to_csv(file,index=False)
 with redirect_stdout(io.StringIO()):analyse(file,temp/'afro')
 service=pd.read_csv(temp/'afro/service_gradients.csv')
 assert len(service)==12 and (service.status=='estimated').all()
 assert pd.read_csv(temp/'afro/clinic_cooccurrence.csv').shape[0]==4
 raw=[]
 for country,years in [('A',[2021,2023]),('B',[2022])]:
  for year in years:
   for size,estimate in [('S',.10),('M',.15),('L',.20)]:
    raw.append(dict(ctry=country,yr=year,ind='TEST',group=size,value=estimate,error=.01,count=80))
 source=pd.DataFrame(raw);csv=temp/'constructed_indicators.csv';source.to_csv(csv,index=False)
 cfg=dict(geography_scope='national',unit_multiplier=100,
  columns=dict(country='ctry',year='yr',indicator='ind',size='group',estimate='value',se='error',n='count'),
  size_map={'S':'small','M':'medium','L':'large'},indicator_map={'bribery_incidence':'TEST'},filters={})
 mapping=temp/'mapping.json';mapping.write_text(json.dumps(cfg), encoding='utf-8')
 with redirect_stdout(io.StringIO()):run_wbes(csv,mapping,temp/'wbes')
 comp=pd.read_csv(temp/'wbes/size_comparisons.csv')
 assert len(comp)==2 and int(comp.loc[comp.country=='A','year'].iloc[0])==2023
 assert np.allclose(comp.small_minus_large_pp,-10)
 assert np.allclose(comp.difference_se_upper_bound,2)
 pd.concat([source,source.iloc[[0]]]).to_csv(csv,index=False)
 try:
  with redirect_stdout(io.StringIO()):run_wbes(csv,mapping,temp/'invalid')
 except ValueError as e:assert 'Duplicate' in str(e)
 else:raise AssertionError('Duplicate indicator rows were not rejected')
status=dict(constructed_fixture_only=True,contact_gating_verified=True,noncontact_never_recoded_as_no_bribe=True,
   nonresponse_excluded_from_resources=True,equal_country_weighting_invariant_to_country_weight_scale=True,
   duplicate_respondent_check=True,holm_correction_checked=True,full_pipeline_fixture_checks=True,
   WBES_metadata_units_wave_selection_and_duplicate_checks=True,
   scope='Software fixture checks only. Actual survey execution is documented separately in real_data_checks.json and per-analysis status files.')
(P/'results/code_checks.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8')
print(json.dumps(status,indent=2))
