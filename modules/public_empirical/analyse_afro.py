"""Round 9 service-access diagnostics. Requires actual supplied public microdata."""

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
from weighted_regression import fit,holm
P=Path(__file__).resolve().parent
SERVICES={'school':'Q40','clinic':'Q41','documents':'Q42','police_assistance':'Q43'}

def read_file(path):
 if path.suffix.lower()=='.sav':
  try:import pyreadstat
  except ImportError:
   from read_sav_local import read_sav
   needed=['COUNTRY','RESPNO','URBRUR','WITHINWT_HH','Q6E','Q39B']+[p+s for p in SERVICES.values() for s in ['A','B','C']]+['Q41E','Q41F','Q41G','Q41H']
   d,meta=read_sav(path,needed)
  else:d,meta=pyreadstat.read_sav(str(path),apply_value_formats=False)
 elif path.suffix.lower()=='.dta':d=pd.read_stata(path,convert_categoricals=False)
 elif path.suffix.lower()=='.csv':d=pd.read_csv(path,low_memory=False)
 else:raise SystemExit('Use the Round 9 SAV, DTA, or numeric CSV export.')
 d.columns=[str(x).upper() for x in d.columns]
 if d.columns.duplicated().any():raise ValueError('Duplicate column names after case normalization')
 return d

def recode(s,valid,label,audit):
 numeric=pd.to_numeric(s,errors='coerce')
 audit.append(dict(variable=label,n=len(s),valid=int(numeric.isin(valid).sum()),
  missing_or_outside_valid=int((~numeric.isin(valid)).sum()),codes={str(k):int(v) for k,v in numeric.value_counts(dropna=False).items()}))
 return numeric.where(numeric.isin(valid))

def prepare(d):
 needed=['COUNTRY','RESPNO','URBRUR','WITHINWT_HH','Q6E','Q39B']+[v+s for v in SERVICES.values() for s in ['A','B','C']]+['Q41E','Q41F','Q41G','Q41H']
 absent=[v for v in needed if v not in d]
 if absent:raise ValueError('Missing verified Round 9 columns: '+','.join(absent))
 if d.duplicated(['COUNTRY','RESPNO']).any():raise ValueError('Repeated country/respondent keys; do not append overlapping survey files')
 audit=[];base=d[['COUNTRY','RESPNO']].copy()
 base['COUNTRY']=pd.to_numeric(base.COUNTRY,errors='raise')
 if not base.COUNTRY.between(2,40).all():raise ValueError('Country codes do not match the selected Round 9 codebook')
 base['URBRUR']=recode(d.URBRUR,[1,2,3],'URBRUR',audit)
 base['weight']=pd.to_numeric(d.WITHINWT_HH,errors='coerce').where(lambda x:x>0)
 resource=recode(d.Q6E,list(range(5)),'Q6E',audit)
 base['cash_deprivation']=resource.where(resource.isna(),(resource>0).astype(float))
 base['cash_frequency']=resource
 fear=recode(d.Q39B,[0,1],'Q39B',audit)
 base['fear_retaliation']=fear
 stacks=[]
 for service,prefix in SERVICES.items():
  x=base.copy();x['service']=service
  x['contact']=recode(d[prefix+'A'],[0,1],prefix+'A',audit)
  raw_b=recode(d[prefix+'C'],[0,1,2,3],prefix+'C',audit)
  raw_d=recode(d[prefix+'B'],[1,2,3,4],prefix+'B',audit)
  x['any_bribe']=raw_b.where(raw_b.isna(),(raw_b>0).astype(float)).where(x.contact==1)
  x['difficulty']=raw_d.where(raw_d.isna(),(raw_d>=3).astype(float)).where(x.contact==1)
  x['bribe_frequency']=raw_b.where(x.contact==1)
  if service=='clinic':
   for code,name in zip(['Q41E','Q41F','Q41G','Q41H'],['medicine_shortage','staff_absence','long_wait','poor_facility']):
    q=recode(d[code],[0,1,2,3],code,audit)
    x[name]=q.where(q.isna(),(q>0).astype(float)).where(x.contact==1)
  stacks.append(x)
 return base,pd.concat(stacks,ignore_index=True),audit

def analyse(path,out):
 out.mkdir(exist_ok=True,parents=True);d=read_file(path)
 base,long,audit=prepare(d)
 pd.DataFrame(audit).to_json(out/'coding_audit.json',orient='records',indent=2)
 desc=[];est=[]
 for service,group in long.groupby('service',sort=False):
  for country,g in group.groupby('COUNTRY'):
   for resource,gg in g.groupby('cash_deprivation'):
    for outcome in ['contact','any_bribe','difficulty']:
     z=gg[[outcome,'weight']].dropna()
     desc.append(dict(service=service,country=country,cash_deprivation=resource,outcome=outcome,n=len(z),weighted_percent=float(100*np.average(z[outcome],weights=z.weight)) if len(z) else np.nan))
  for outcome in ['contact','any_bribe','difficulty']:
   r=fit(group,outcome,'cash_deprivation');r.update(service=service,family='primary' if outcome in ['contact','any_bribe'] else 'secondary_difficulty');est.append(r)
 e=pd.DataFrame(est);mask=e.family=='primary'
 e.loc[mask,'holm_p']=holm(e.loc[mask,'p'])
 e.to_csv(out/'service_gradients.csv',index=False)
 pd.DataFrame(desc).to_csv(out/'country_service_resource_rates.csv',index=False)
 clinic=long[long.service=='clinic'].copy();quality=[]
 for outcome in ['medicine_shortage','staff_absence','long_wait','poor_facility']:
  quality.append(fit(clinic,outcome,'any_bribe',extra=['cash_deprivation']))
 q=pd.DataFrame(quality);q['holm_p']=holm(q.p);q.to_csv(out/'clinic_cooccurrence.csv',index=False)
 pd.DataFrame([fit(base,'fear_retaliation','cash_deprivation')]).to_csv(out/'fear_diagnostic.csv',index=False)
 status=dict(status='Run on supplied microdata',source_file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
   source_rows=len(d),countries=int(d.COUNTRY.nunique()),round=9,
   resource='Any cash-income deprivation (Q6E=1..4) versus none (Q6E=0); not monetary income or wealth concentration.',
   uncertainty='Country-clustered conditional-model inference; no actual episode timing, reporting action, effective redress, or causal mediation observed.',
   weighting='Within-country HH weights, normalized to equal country totals in each estimation sample.',
   tests='Holm correction across 8 primary contact/bribery coefficients and, separately, 4 clinic co-occurrence coefficients.',
   assumptions='Country and urban/rural effects. No causal interpretation or monetary payment-share estimate.')
 (out/'status.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8')
 print(json.dumps(status,indent=2))

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('file',type=Path);ap.add_argument('--out',type=Path,default=P/'results/afro')
 a=ap.parse_args();analyse(a.file,a.out)
