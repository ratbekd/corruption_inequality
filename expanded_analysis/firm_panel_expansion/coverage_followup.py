"""Coverage-only audit of delivery and monitoring items; no additional regressions."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,re,io,warnings
import numpy as np,pandas as pd
from extract_metadata import raw_bytes
from harmonize import candidates,choose
P=Path(__file__).resolve().parent
M=json.loads((P/'source_metadata.json').read_text( encoding='utf-8'))
def valid_numeric(s,labels):
 x=pd.to_numeric(s,errors='coerce');bad=[]
 for k,v in labels.items():
  if re.search('don.t know|refus|not appli|missing|not avail|not prov',str(v),re.I):
   try:bad.append(float(k))
   except ValueError:pass
 return x.where(x.ge(0)&~x.isin(bad))
def build():
 coverage=[];monitor=[]
 for key,m in M.items():
  main=pd.read_csv(P/'cache'/f'{key}.csv')
  if not len(main):continue
  labels=m['variable_labels'];cv=candidates(labels,'c4',r'days.*electri|electri.*days|receive.*electri|electri.*service')
  mv=[n for n,l in labels.items() if re.search(r'complain|appeal|report.*corrupt|redress|court.*fair|fair.*court',l,re.I)]
  cols=list(set(cv+mv))
  if not cols:continue
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   with pd.read_stata(io.BytesIO(raw_bytes(m['archive'],m['nested_path'])),iterator=True,convert_categoricals=False,convert_dates=False) as rd:
    vl=rd.value_labels();assoc=dict(zip(rd._varlist,rd._lbllist));raw=rd.read(columns=cols)
  for year,g in main.groupby('year'):
   idx=g.source_row.astype(int).to_numpy();g=g.set_index('source_row');req=g.tax_request;cred=g.credit
   for v in choose(mv,int(year)):
    labs={str(k):val for k,val in vl.get(assoc.get(v,''),{}).items()};x=valid_numeric(raw.loc[idx,v],labs);tax_item=bool(re.search(r'(?:BMj1c|EUj2c)$',v,re.I))
    monitor.append(dict(country=m['country'],year=int(year),variable=v,label=labels[v],observations=len(idx),valid_nonnegative_responses=int(x.notna().sum()),valid_with_tax_contact=int((x.notna()&g.tax_contact.eq(1)).sum()) if tax_item else None,valid_joint_tax_request_credit=int((x.notna()&req.notna()&cred.notna()).sum()) if tax_item else None,tax_complaint_opportunity_item=tax_item,value_labels=json.dumps(labs)))
   names=choose(cv,int(year))
   if names:
    v=names[0];labs=vl.get(assoc.get(v,''),{});x=pd.to_numeric(raw.loc[idx,v],errors='coerce');negative_status=[]
    for code,lab in labs.items():
     if re.search(r'denied|still.*process|pending',str(lab),re.I):negative_status.append(float(code))
    applicants=g.electric_contact.eq(1);known=((x>=0)|x.isin(negative_status))&applicants
    coverage.append(dict(country=m['country'],year=int(year),variable=v,label=labels[v],applicants=int(applicants.sum()),observed_request=int((g.electric_request.notna()&applicants).sum()),observed_delivery_status=int(known.sum()),joint_request_delivery_credit=int((known&g.electric_request.notna()&g.credit.notna()).sum()),joint_request_delivery_generator=int((known&g.electric_request.notna()&g.generator.notna()).sum()),negative_noncompletion_codes=json.dumps(negative_status),value_labels=json.dumps({str(k):val for k,val in labs.items()})))
 pd.DataFrame(coverage).to_csv(P/'service_measure_coverage.csv',index=False)
 pd.DataFrame(monitor).to_csv(P/'monitoring_item_coverage.csv',index=False)
 z=pd.DataFrame(monitor);tax=z[z.tax_complaint_opportunity_item]
 summary=dict(scope='Coverage only; no new association selected or estimated after results',monitoring_item_country_wave_records=len(z),tax_complaint_opportunity_countries=int(tax.loc[tax.valid_nonnegative_responses>0,'country'].nunique()),tax_complaint_opportunity_valid_responses=int(tax.valid_nonnegative_responses.sum()),joint_request_credit_and_complaint_opportunity=int(tax.valid_joint_tax_request_credit.sum()),delivery_country_wave_records=len(coverage),measurement_gap='Ability to voice complaints is not actual reporting, implemented redress or sanctions. Electrical requests and waits do not reveal withholding or actual payments for one identified episode.')
 (P/'results/additional_coverage.json').write_text(json.dumps(summary,indent=2)+'\n', encoding='utf-8');print(json.dumps(summary,indent=2))
if __name__=='__main__':build()
