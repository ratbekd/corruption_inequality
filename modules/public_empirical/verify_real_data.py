"""Real-source integrity, independent streaming checkpoints and FWL inference check."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,hashlib,struct
import numpy as np
import pandas as pd
from analyse_afro import read_file,prepare
from weighted_regression import fit,holm
from read_sav_local import dictionary,decode
P=Path(__file__).resolve().parent
source=P/'raw/afrobarometer_round9.sav';m=dictionary(source)
d=pd.read_csv(P/'raw/afro_selected/afro_round9_selected.csv');d.columns=d.columns.str.upper()
assert len(d)==53444 and d.COUNTRY.nunique()==39 and not d.duplicated(['COUNTRY','RESPNO']).any()
# Independent, scalar streaming traversal of selected checkpoints, no use of decode().
checkcases=[0,1,17,1000,26722,53443]
vars=[v for v in m['variables'] if v['type']==0 and v['name'].upper() in d.columns]
targets={case*m['units']+v['index']:(case,v['name'].upper()) for case in checkcases for v in vars}
raw=source.read_bytes()[m['data_offset']:];p=0;unit=0;checked=0
while unit < m['units']*m['ncases']:
 codes=raw[p:p+8];assert len(codes)==8;p+=8
 for code in codes:
  if code==0:continue
  if unit==m['units']*m['ncases']:
   assert code in (0,252);continue
  assert code!=252
  value=None
  if code==253:
   if unit in targets:value=struct.unpack_from('<d',raw,p)[0]
   p+=8
  elif unit in targets:
   value=np.nan if code==255 else (struct.unpack('<d',b' '*8)[0] if code==254 else code-m['bias'])
  if unit in targets:
   row,col=targets[unit];assert np.isclose(value,d.loc[row,col],equal_nan=True), (row,col,value,d.loc[row,col]);checked+=1
  unit+=1
assert checked==len(targets)
# Opcode fixture: two integers, a literal, blank string bytes, system missing.
test=bytes([100,101,253,254,255,0,0,0])+struct.pack('<d',1.25)
x,consumed=decode(test,5,100)
assert np.allclose(x[:3],[0,1,1.25]) and np.isnan(x[4]) and consumed==len(test)
base,long,_=prepare(d)
z=long[long.service=='clinic'][['difficulty','cash_deprivation','COUNTRY','URBRUR','weight']].dropna().copy()
z=z[z.COUNTRY.isin(z.groupby('COUNTRY').size().loc[lambda x:x>=30].index)]
w=(z.weight/z.groupby('COUNTRY').weight.transform('sum')).to_numpy()
F=np.column_stack([np.ones(len(z)),pd.get_dummies(z[['COUNTRY','URBRUR']].astype(str),drop_first=True,dtype=float).to_numpy()])
x=z.cash_deprivation.to_numpy();y=z.difficulty.to_numpy()
# Frisch-Waugh-Lovell residualization with QR, rather than full model covariance inversion.
Q,_=np.linalg.qr(F*np.sqrt(w[:,None]),mode='reduced')
xr=x*np.sqrt(w)-Q@(Q.T@(x*np.sqrt(w)));yr=y*np.sqrt(w)-Q@(Q.T@(y*np.sqrt(w)))
b=xr@yr/(xr@xr);er=yr-b*xr
scores=pd.Series(xr*er).groupby(z.COUNTRY.to_numpy()).sum().to_numpy()
G=z.COUNTRY.nunique();K=F.shape[1]+1;N=len(z)
se=np.sqrt(sum(scores**2)/(xr@xr)**2*G/(G-1)*(N-1)/(N-K))
r=fit(long[long.service=='clinic'],'difficulty','cash_deprivation')
assert np.isclose(100*b,r['estimate_pp'],atol=1e-9) and np.isclose(100*se,r['se_pp'],atol=1e-9)
wbes=pd.read_csv(P/'results/wbes/size_comparisons.csv')
india=wbes[(wbes.country=='IND')&(wbes.indicator=='bribery_incidence')].iloc[0]
assert india.year==2022 and abs(india.small-25.9)<.05 and abs(india.large-36.0)<.05
assert len(wbes[wbes.indicator=='bribery_incidence'])==92
assert not ((wbes.country=='SVK')&(wbes.year==2019)).any()
status=json.loads((P/'results/afro/status.json').read_text( encoding='utf-8'))
status['original_sav_file']=source.name;status['original_sav_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
status['reader']='Local strict classic-compression reader; header/dictionary checks, complete declared unit count, unique respondent keys, 126 independently streamed numeric checkpoints. Not cross-validated against readstat.'
(P/'results/afro/status.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8')
ws=json.loads((P/'results/wbes/status.json').read_text( encoding='utf-8'));ws['source_audit']=json.loads((P/'results/wbes_file_audit.json').read_text( encoding='utf-8'));(P/'results/wbes/status.json').write_text(json.dumps(ws,indent=2)+'\n', encoding='utf-8')
checks=dict(actual_Afrobarometer_run=True,actual_WBES_run=True,respondents=len(d),countries=39,streaming_numeric_checkpoints=checked,compression_opcode_fixture=True,FWL_coefficient_and_cluster_SE_match=True,India_profile_incidence_match=True,partial_WBES_tail_excluded=True,reader_limit='Independent checkpoint traversal, not validation by a separate SPSS library.')
(P/'results/real_data_checks.json').write_text(json.dumps(checks,indent=2)+'\n', encoding='utf-8');print(json.dumps(checks,indent=2))
