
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
P=Path(__file__).resolve().parent;out=[]
for src in json.loads((P/'source_metadata.json').read_text( encoding='utf-8')):
 labs=src['labels'];costcols=[k for k in labs if k in ['n2a','n2e','n2b','n2p','n2i'] or re.search(r'_n2[bp]$',k)];fycols=[k for k,v in labs.items() if re.search('close year|last complete fiscal year|last completed fiscal year',v,re.I) and re.search(r'y$|year',k,re.I)]
 cols=list(dict.fromkeys(['panelid','year','d2','l1','j3','j5','b5']+costcols+fycols));d=pd.read_stata(src['path'],columns=cols,convert_categoricals=False)
 for yr,g in d.groupby('year'):
  row={'country':src['country'],'wave':int(yr),'N':len(g)}
  for c in costcols:row[c+'_nonnegative']=int(g[c].ge(0).sum())
  print(src['country'],int(yr),{c:dict(g[c].value_counts().head(6)) for c in fycols if g[c].notna().any()});out.append(row)
 d['country']=src['country'];d['firm']=src['country']+'_'+d.panelid.astype(str);d.to_csv(P/(src['country']+'_financial_input.csv'),index=False)
 (P/(src['country']+'_field_map.json')).write_text(json.dumps({'cost_fields':{k:labs[k] for k in costcols},'fiscal_fields':{k:labs[k] for k in fycols}},indent=2), encoding='utf-8')
pd.DataFrame(out).to_csv(P/'financial_coverage.csv',index=False);print(pd.DataFrame(out).fillna('').to_string(index=False))
