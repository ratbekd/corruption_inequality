"""Rebuild transaction rows and survey-availability audit from the supplied local files."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,re
import pandas as pd
P=Path(__file__).resolve().parent;root=P.parent;R=P/'results';R.mkdir(exist_ok=True)
inv=pd.read_csv(root/'panel_audit/archive_inventory.csv').fillna('');v=pd.read_csv(root/'panel_audit/variable_dictionary.csv').fillna('')
payment=v.label.str.contains('brib|informal.*pay|unofficial.*pay|gift',case=False,regex=True)&v.label.str.contains('amount|value|cost|how much|paid',case=False,regex=True)&~v.label.str.contains('expected|requested|obstacle|contract|average|avg.|percent|percentage|%|Total Annual Informal|total annual sales',case=False,regex=True)
v[payment].to_csv(P/'own_payment_candidates.csv',index=False)
monitor=v.label.str.contains('complain|report.*corrupt|corrupt.*report|denounc|whistle|retaliat',case=False,regex=True);v[monitor].to_csv(P/'monitoring_candidates.csv',index=False)
(P/'dictionary_screen_counts.json').write_text(json.dumps({'distinct_datasets_screened':int(v.sha256.nunique()),'label_rows':len(v),'amount_candidate_dataset_versions':int(v.loc[payment,'sha256'].nunique()),'monitoring_candidate_dataset_versions':int(v.loc[monitor,'sha256'].nunique()),'warning':'Metadata candidates only; overlapping releases are not independent samples. Broad regex can both overinclude and miss truncated/foreign-language labels.'},indent=2), encoding='utf-8')
# Rebuild Cambodia transactions, preserving the recorded kind/type codes and amounts.
src=json.loads((P/'transaction_sources.json').read_text( encoding='utf-8'))[0]
with pd.io.stata.StataReader(src['path']) as rr:labs=rr.variable_labels()
cols=['year','panelid','l1','l2','b5','b6']+[k for k in labs if 'q113' in k];d=pd.read_stata(src['path'],columns=cols,convert_categoricals=False);d=d[d.year.eq(2013)];out=[]
for j in range(7):
 base=5+7*j;cc=[f'_2013_q113_{base}',f'_2013_q113a_{base+1}',f'_2013_q113b_{base+2}',f'_2013_q113c_{base+3}',f'_2013_q113d_{base+4}',f'_2013_q113e_{base+5}',f'_2013_q113f_{base+6}'];x=d[['panelid','l1','l2','b5','b6']+cc].copy();x.columns=['firm','l1','l2','startyear','start_emp','kind','type','agent','days','cost','request','amount'];x['slot']=j+1;out.append(x)
pd.concat(out).to_csv(P/'cambodia_raw_transactions.csv',index=False)
# Audit application/wait/request triples, without inferring an actual payment.
services={'electricity':('c3','c4','c5'),'water':('c12','c13','c14'),'construction':('g2','g3','g4'),'import_license':('j10','j11','j12'),'operating_license':('j13','j14','j15')};long=[];coverage=[]
for src in json.loads((root/'firm_mechanisms/source_files.json').read_text( encoding='utf-8')):
 cols=['year','panelid']+list({c for triple in services.values() for c in triple});df=pd.read_stata(src['path'],columns=cols,convert_categoricals=False)
 for service,(app,wait,req) in services.items():
  for year,g in df.groupby('year'):
   a=g[g[app].eq(1)];known=a[req].isin([1,2]);completed=a[wait].ge(0);pending=a[wait].eq(-6);denied=a[wait].eq(-5)
   coverage.append(dict(country=src['country'],year=int(year),service=service,interviews=len(g),applied=len(a),known_request=int(known.sum()),request_yes=int(a[req].eq(1).sum()),observed_completed=int(completed.sum()),pending=int(pending.sum()),denied=int(denied.sum()),wait_unknown=int((~completed&~pending&~denied).sum())))
  xx=df[['panelid','year',app,wait,req]].copy();xx.columns=['firm','year','applied','days_raw','request_raw'];xx['country']=src['country'];xx['service']=service;long.append(xx)
pd.concat(long).to_csv(R/'four_country_service_records.csv',index=False);pd.DataFrame(coverage).to_csv(R/'four_country_service_coverage.csv',index=False)
# Metadata/positive-count leads in additional older modules; never pool them or run significance searches.
leads=[]
for src in json.loads((P/'transaction_sources.json').read_text( encoding='utf-8'))[1:]:
 candidates=v[(v.name.eq(src['name']))&payment];cc=candidates.variable.tolist()
 if not cc:continue
 df=pd.read_stata(src['path'],columns=['year']+cc,convert_categoricals=False)
 for field in cc:
  for year,g in df.groupby('year'):
   if g[field].notna().any():leads.append(dict(dataset=src['name'],year=int(year),field=field,label=candidates.set_index('variable').loc[field,'label'],nonmissing=int(g[field].notna().sum()),positive=int(g[field].gt(0).sum()),zero=int(g[field].eq(0).sum()),status='lead only; requires full question and universe validation'))
pd.DataFrame(leads).to_csv(R/'additional_module_leads.csv',index=False)
print('Prepared Cambodia rows; five-service coverage; broader metadata and older-module leads.')
