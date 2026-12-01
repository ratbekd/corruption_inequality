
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
from pypdf import PdfReader
P=Path(__file__).resolve().parent;root=P.parent
v=pd.read_csv(root/'panel_audit/archive_inventory.csv')
names=['India_2014_2022_2025.dta','Kenya _2007_2013_2018_2025_.dta','Nepal_2009_2013_2023.dta','Philippines_2009_2015_2023.dta'];entries=[];out=[]
for n in names:
 country=n.split('_')[0].strip();path=v.loc[v.name.eq(n)&v.local_path.notna(),'local_path'].iloc[0]
 with pd.io.stata.StataReader(path) as r:labs=r.variable_labels()
 wanted=['panelid','year','idstd','d2','l1','j3','j5','j7a','j7b','wmedian']
 extra=[k for k in labs if k=='a2' or re.search(r'_a2$',k) or re.search(r'd1a2(_v4)?$',k)]
 cols=list(dict.fromkeys(wanted+extra));d=pd.read_stata(path,columns=cols,convert_categoricals=False)
 entries.append(dict(country=country,filename=n,path=path,fields=cols,labels={k:labs[k] for k in cols}))
 for yr,g in d.groupby('year'):
  a=dict(country=country,year=int(yr),N=len(g),weight_valid=int(g.wmedian.gt(0).sum()),tax_contact_valid=int((g.j3.eq(1)&g.j5.isin([1,2])).sum()),tax_request_yes=int((g.j3.eq(1)&g.j5.eq(1)).sum()))
  for c in extra:a[c+'_valid']=int(g[c].gt(0).sum())
  out.append(a)
 # Read latest and earlier actual J7 pages, preserving source/page references.
 docs=v[v.route.str.contains(country,case=False)&v.name.str.contains('Questionnaire|Services|Manufacturing',case=False)&v.extension.eq('.pdf')&v.local_path.notna()]
 excerpts=[]
 for _,rec in docs.iterrows():
  for j,page in enumerate(PdfReader(rec.local_path).pages):
   t=page.extract_text() or ''
   if 'informal' in t.lower() and re.search(r'j7[ab]',t,re.I):excerpts.append(dict(file=rec['name'],page=j+1,text=t))
 (P/(country+'_questionnaire_excerpts.json')).write_text(json.dumps(excerpts,indent=2), encoding='utf-8')
 # Inspect decoded regional labels once for harmonization.
 rd=pd.read_stata(path,columns=['year']+[x for x in extra if x=='a2' or x.endswith('_a2')],convert_categoricals=True)
 print(country)
 for yr,g in rd.groupby('year'):
  print(int(yr),{c:g[c].dropna().astype(str).unique().tolist()[:45] for c in rd if c!='year'})
(P/'source_files.json').write_text(json.dumps(entries,indent=2), encoding='utf-8');pd.DataFrame(out).to_csv(P/'coverage.csv',index=False)
