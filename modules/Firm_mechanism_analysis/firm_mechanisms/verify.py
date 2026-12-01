"""Independent small-country full-dummy check of firm/cell absorption and covariance."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import json,hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from analyse import firm_fit
P=Path(__file__).resolve().parent
d=pd.read_csv(P/'clean_firm_panel.csv');result,detail=firm_fit(d[d.country.eq('Nepal')],'share',['firm','cell']);ds,Y,X,w,res,v=detail
full=np.column_stack([ds.log_emp,pd.get_dummies(ds[['firm','cell']],dtype=float).to_numpy()]);pinv=np.linalg.pinv(full);beta=pinv@ds.share.to_numpy();resid=ds.share.to_numpy()-full@beta
score=pd.Series(pinv[0,:]*resid).groupby(ds.firm.to_numpy()).sum();G=ds.firm.nunique();rank=np.linalg.matrix_rank(full);V=(score**2).sum()*G/(G-1)*(len(ds)-1)/(len(ds)-rank)
a=json.loads((P/'results/validation.json').read_text( encoding='utf-8'));a.update(panel_Nepal_beta_full_dummy_error=float(abs(beta[0]-result['estimate'])),panel_Nepal_cov_full_dummy_error=float(abs(V-v)),panel_Nepal_rank_full=int(rank),panel_Nepal_rank_absorbed=int(result['rank']))
assert a['panel_Nepal_beta_full_dummy_error']<1e-8
assert a['panel_Nepal_cov_full_dummy_error']<1e-8
assert rank==result['rank']
assert hashlib.sha256((P/'design.json').read_bytes()).hexdigest()==(P/'design.sha256').read_text( encoding='utf-8').strip()
boot=pd.read_csv(P/'results/bootstrap_primary.csv');assert len(boot)==499 and boot[['b1','b2']].notna().all().all()
(P/'results/validation.json').write_text(json.dumps(a,indent=2), encoding='utf-8');print(a)
