
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import hashlib,json,re
import numpy as np
import pandas as pd
from analyse import panel,pairs,measure,fit,P,R
assert hashlib.sha256((P/'design.json').read_bytes()).hexdigest()==(P/'design.sha256').read_text( encoding='utf-8').strip()
x=pd.read_csv(R/'primary_sample.csv');assert x.primary_outcome_ok.all();assert x.h.gt(0).all();assert x.N0.ge(10).all() and x.N1.ge(10).all();assert x.surplus.gt(0).all() and x.surplus_0.gt(0).all();assert x.geo.eq(x.geo_0).all() and x.sector.eq(x.sector_0).all();assert x.half.eq(x.half_0).all();assert x.groupby('firm').R0.nunique().le(1).all();assert x.groupby('market').h.nunique().eq(1).all()
assert ((pairs.exp0%2).to_numpy()==(1-pairs.half).to_numpy()).all();assert ((pairs.exp1%2).to_numpy()==(1-pairs.half).to_numpy()).all()
b=pd.read_csv(R/'bootstrap_draws.csv');eq=pd.read_csv(R/'bootstrap_equal_country.csv');assert len(b)==len(eq)==499;assert b[['linear_theta1','quadratic_theta1','quadratic_theta2']].notna().all().all() and eq.theta.notna().all()
a=json.loads((R/'validation.json').read_text( encoding='utf-8'));assert a['full_dummy_beta_error']<1e-8 and a['full_dummy_cov_error']<1e-8 and a['full_rank']==a['absorbed_rank']
assert json.loads((R/'bootstrap_equal_country_summary.json').read_text( encoding='utf-8'))['same_resample_replay_max_error']<1e-10
# A common endpoint deflator changes a market intercept only, not the target slope.
d=measure(panel,pairs).query('primary_outcome_ok');_,original=fit(d);d=d.copy();code=pd.factorize(d.market)[0];d['g_adjusted']=d.g_surplus-.001*code;_,adjusted=fit(d,outcome='g_adjusted');err=float(abs(original['beta'][0]-adjusted['beta'][0]));assert err<1e-9
a['common_deflator_invariance_error']=err;(R/'validation.json').write_text(json.dumps(a,indent=2), encoding='utf-8')
s=(P/'differential_growth_section.tex').read_text( encoding='utf-8');assert s.count(chr(92)*2+'%')==0
print('Verified sample rules, independent exposure halves, fixed classification, all 499 resamples, replay identity, full-dummy equivalence and common-deflator invariance.')
