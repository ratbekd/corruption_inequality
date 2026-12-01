"""Freeze one inventory-selected latest readable panel per economy and audit dictionaries."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import pandas as pd
import zipfile,io,json,hashlib,warnings,re,os
P=Path(__file__).resolve().parent
INV=P/'input_inventory'
RAW=Path(os.environ.get('WBES_ARCHIVE_DIR',str(P.parent/'panel_audit_inputs/corruption and inequality')))
def raw_bytes(archive,route):
 parts=route.split('!');z=zipfile.ZipFile(RAW/archive)
 try:
  for part in parts[:-1]:
   data=z.read(part);z.close();z=zipfile.ZipFile(io.BytesIO(data))
  return z.read(parts[-1])
 finally:z.close()
def main():
 c=pd.read_csv(INV/'country_panel_coverage.csv');d=pd.read_csv(INV/'dataset_inventory.csv');rows=[];meta={};warnings_out=[]
 for ix,r in c.iterrows():
  q=d[(d.country==r.country)&(d.archive==r.latest_archive)&(d.filename==r.latest_filename)&d.readable]
  assert len(q)==1,(r.country,len(q))
  q=q.iloc[0];key=hashlib.sha256(r.country.encode()).hexdigest()[:12]
  data=raw_bytes(q.archive,q.nested_path);assert hashlib.sha256(data).hexdigest()==q.sha256
  with warnings.catch_warnings(record=True) as got:
   warnings.simplefilter('always')
   with pd.read_stata(io.BytesIO(data),iterator=True,convert_categoricals=False,convert_dates=False) as rd:
    labels=rd.variable_labels();values={str(k):{str(code):label for code,label in vv.items()} for k,vv in rd.value_labels().items()}
    row=dict(country=r.country,key=key,archive=q.archive,nested_path=q.nested_path,source_sha256=q.sha256,source_survey_label=int(q.release_year),observed_years=q.observed_years,header_rows=int(rd._nobs),variables=len(labels))
    meta[key]=dict(**row,variable_labels=labels,value_labels=values)
    for name,label in labels.items():
     if re.search(r'brib|informal pay|gift|fiscal|financial year|end of.*year|permanent.*full|court|appeal|complain|generator|overdraft|line of credit|total annual sales|sales.*fiscal|region|sector|last complete',label,re.I) or name.lower() in ['year','panelid','idstd','a2','a2a','a4a','a4b','a14y','a20y','a20m','d2','l1','j7','j7a','j7b','j3','j5','c3','c4','c5','c9a','c9b','c10','c11','k8','k9','b5','a6a','w_median']:
      rows.append(dict(country=r.country,key=key,variable=name,label=label))
   warnings_out.append(dict(country=r.country,warnings=sorted(set(str(x.message).strip() for x in got))))
  print(ix+1,r.country,row['header_rows'],flush=True)
 (P/'source_metadata.json').write_text(json.dumps(meta,indent=2,default=str)+'\n', encoding='utf-8')
 pd.DataFrame(rows).to_csv(P/'variable_dictionary_audit.csv',index=False)
 pd.DataFrame([{k:v for k,v in x.items() if k not in ['variable_labels','value_labels']} for x in meta.values()]).to_csv(P/'selected_sources.csv',index=False)
 (P/'reader_warnings.json').write_text(json.dumps(warnings_out,indent=2)+'\n', encoding='utf-8')
if __name__=='__main__':main()
