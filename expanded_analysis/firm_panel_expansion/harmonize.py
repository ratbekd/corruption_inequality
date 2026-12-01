
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,re,hashlib,io,unicodedata,warnings
import numpy as np
import pandas as pd
from extract_metadata import raw_bytes
P=Path(__file__).resolve().parent
META=json.loads((P/'source_metadata.json').read_text( encoding='utf-8'))
CORE={'sales':('d2',r'sales'),'employment':('l1',r'permanent.*full'),'share':('j7a',r'percent.*sales.*informal|informal.*percent'),'amount':('j7b',r'informal.*payment|payment.*informal'),'tax_contact':('j3',r'inspect.*tax|tax.*inspect'),'tax_request':('j5',r'gift|informal|payment'),'electric_contact':('c3',r'electri.*connection|connection.*electri'),'electric_request':('c5',r'gift|informal|payment'),'generator':('c10',r'generator'),'credit':('k8',r'line.*credit|loan'),'overdraft':('k7',r'overdraft'),'birthyear':('b5',r'year.*(began|begin|start)|establish.*year')}
def suffix(n,base):return n.lower()==base or n.lower().endswith('_'+base)
def scopes(name):return set(map(int,re.findall(r'(?:19|20)\d{2}',name)))
def text(v):
 s=unicodedata.normalize('NFKD',str(v)).encode('ascii','ignore').decode().lower()
 return re.sub(r'[^a-z0-9]+',' ',s).strip()
def candidates(labels,base,pattern):return [n for n,l in labels.items() if suffix(n,base) and re.search(pattern,l,re.I)]
def choose(names,year):
 possible=[n for n in names if not scopes(n) or year in scopes(n)]
 # Most specific wave-scoped field first; then stable column-name order.
 return sorted(possible,key=lambda n:(0 if scopes(n) else 1,len(scopes(n)) if scopes(n) else 999,n))
def yes(s):return pd.to_numeric(s,errors='coerce').map({1:1.,2:0.})
def build():
 audits=[];coverage=[];mapping=[];frames=[];monitor=[]
 for ix,(key,m) in enumerate(META.items()):
  data=raw_bytes(m['archive'],m['nested_path']);assert hashlib.sha256(data).hexdigest()==m['source_sha256']
  with warnings.catch_warnings():
   warnings.simplefilter('ignore')
   with pd.read_stata(io.BytesIO(data),iterator=True,convert_categoricals=False,convert_dates=False) as r:
    labels=r.variable_labels();vl=r.value_labels();assoc=dict(zip(r._varlist,r._lbllist))
    value_maps={n:{str(k):v for k,v in vl.get(assoc.get(n,''),{}).items()} for n in labels}
    cand={out:candidates(labels,base,pat) for out,(base,pat) in CORE.items()}
    cand['fiscal']=[n for n,l in labels.items() if re.search(r'clos.*year.*fiscal|fiscal.*clos.*year|year.*last complete fiscal|^last complete fiscal year$',l,re.I) and not re.search(r'minus|start|begin',l,re.I)]
    cand['region']=[n for n,l in labels.items() if re.search(r'^sampling region\s*$|^sampling region.*code|^stratification\s*region\s*code$',l,re.I)]
    cand['industry']=[n for n,l in labels.items() if re.search(r'^industry sampling sector|^sampling sector$',l,re.I)]
    cand['isic']=[n for n,l in labels.items() if suffix(n,'d1a2') or suffix(n,'d1a2_v4')]
    yr=next((n for n in labels if n.lower()=='year'),None);pid=next((n for n in labels if n.lower()=='panelid' and re.search('same|panel|waves',labels[n],re.I)),None)
    cols=set(n for v in cand.values() for n in v);cols.update(x for x in [yr,pid] if x)
    for n,l in labels.items():
     if re.search(r'complain|appeal|report.*corrupt|redress|court.*fair|fair.*court',l,re.I):monitor.append(dict(country=m['country'],variable=n,label=l))
    if not yr:
     coverage.append(dict(country=m['country'],status='No common numeric survey year',rows=m['header_rows']));continue
    raw=r.read(columns=sorted(cols));raw.columns=[str(x) for x in raw.columns]
  out=pd.DataFrame({'country':m['country'],'key':key,'year':pd.to_numeric(raw[yr],errors='coerce')})
  out['firm']=raw[pid] if pid else np.nan
  if pid:
   numeric=pd.to_numeric(out.firm,errors='coerce');out['firm']=numeric.where(numeric>0).map(lambda v:str(int(v)) if pd.notna(v) and float(v).is_integer() else str(v) if pd.notna(v) else np.nan)
  out['source_row']=np.arange(len(out));out['fiscal']=np.nan
  for v in CORE:out[v]=np.nan
  out['region']='';out['sector']='';out['region_source']='';out['fiscal_source']=''
  for year,idx in out.groupby('year').groups.items():
   if not np.isfinite(year):continue
   year=int(year)
   for v in list(CORE)+['fiscal']:
    names=choose(cand[v],year)
    # Ambiguous overlapping scope is not coalesced automatically.
    if not names:continue
    priority=names[0];equivalent=[n for n in names if (bool(scopes(n)),len(scopes(n)))==(bool(scopes(priority)),len(scopes(priority)))]
    if len(equivalent)>1:
     audits.append(dict(country=m['country'],year=year,field=v,status='ambiguous candidates excluded',candidates=';'.join(equivalent)));continue
    values=pd.to_numeric(raw.loc[idx,priority],errors='coerce');out.loc[idx,v]=values
    if v=='fiscal':out.loc[idx,'fiscal_source']=priority
    mapping.append(dict(country=m['country'],year=year,field=v,variable=priority,label=labels[priority],value_labels=json.dumps(value_maps.get(priority,{}))))
   for n in choose(cand['region'],year):
    idx2=[i for i in idx if out.loc[i,'region']==''];vals=raw.loc[idx2,n];vm=value_maps.get(n,{})
    def region(v):
     if pd.isna(v):return ''
     try:
      fv=float(v)
      if fv<0:return ''
      lab=vm.get(str(int(fv)),vm.get(str(fv),''))
      if lab and not re.search('not applic|don.t know|refus|missing',lab,re.I):return 'label:'+text(lab)
      return 'code:'+n+':'+str(int(fv))
     except (ValueError,TypeError):return 'label:'+text(v) if str(v).strip() else ''
    out.loc[idx2,'region']=vals.map(region);out.loc[idx2,'region_source']=n
    mapping.append(dict(country=m['country'],year=year,field='region',variable=n,label=labels[n],value_labels=json.dumps(vm)))
   for n in choose(cand['isic'],year):
    label=labels[n];rev=4 if re.search(r'rev\.?\s*4',label,re.I) or n.lower().endswith('_v4') else 3 if re.search(r'rev\.?\s*3',label,re.I) or year<=2021 else None
    if rev is None:continue
    code=pd.to_numeric(raw.loc[idx,n],errors='coerce');two=np.floor(code/100)
    # Four-digit activity codes only; two-digit strata codes never substituted.
    good=code.between(1000,9999);man=two.between(10,33) if rev==4 else two.between(15,37)
    services=two.between(41,99) if rev==4 else two.between(45,99)
    sec=pd.Series(np.where(good&man,'manufacturing',np.where(good&services,'services','')),index=idx)
    use=[i for i in idx if out.loc[i,'sector']==''];out.loc[use,'sector']=sec.loc[use]
    mapping.append(dict(country=m['country'],year=year,field='sector_ISIC',variable=n,label=label,value_labels='rev'+str(rev)))
   for n in choose(cand['industry'],year):
    vm=value_maps.get(n,{})
    def broad(v):
     if pd.isna(v):return ''
     try:lab=vm.get(str(int(v)),vm.get(str(float(v)),''))
     except (ValueError,TypeError):lab=str(v)
     t=text(lab)
     if not t:return ''
     if re.search(r'manufactur|food|textil|garment|apparel|leather|wood|paper|print|chemical|rubber|plastic|metal|machiner|furnitur|electrical|electronic|transport equipment|motor vehicle|precision|tobacco|publishing|fabricat|recycl|pharma|beverage|petroleum|coke|refin',t):return 'manufacturing'
     if re.search(r'retail|wholesale|construction|hotel|restaurant|transport|storage|service|communication|computer|repair',t):return 'services'
     return ''
    use=[i for i in idx if out.loc[i,'sector']==''];out.loc[use,'sector']=raw.loc[use,n].map(broad)
    mapping.append(dict(country=m['country'],year=year,field='sector_label',variable=n,label=labels[n],value_labels=json.dumps(vm)))
  for v in ['tax_contact','tax_request','electric_contact','electric_request','generator','credit','overdraft']:out[v]=yes(out[v])
  out['tax_request']=out.tax_request.where(out.tax_contact==1)
  out['electric_request']=out.electric_request.where(out.electric_contact==1)
  for v in ['sales','employment','amount']:out[v]=out[v].where(out[v]>0)
  out['share']=out.share.where(out.share.between(0,100))
  out['fiscal']=out.fiscal.where(out.fiscal.between(1990,2026)&(out.fiscal%1==0))
  out.loc[(out.country=='Philippines')&(out.year==2009),'fiscal']=np.nan
  out['age']=out.fiscal-out.birthyear;out['age']=out.age.where(out.birthyear.between(1800,2026)&out.age.between(0,200))
  out['log_employment']=np.log(out.employment);out['log_rpw']=np.log(out.sales/out.employment);out['log_amount']=np.log(out.amount)
  out['valid_market']=out.region.ne('')&out.sector.ne('');out['market']=out.country+'|'+out.region+'|'+out.sector
  validids=out.firm.notna();dups=out.loc[validids].duplicated(['firm','year'],keep=False)
  if dups.any():out.loc[out.loc[validids].index[dups],'firm']=np.nan;audits.append(dict(country=m['country'],field='firm-year',status='duplicate keys excluded',n=int(dups.sum())))
  out=out[out.year>=2009].copy()
  out['rank']=out.groupby(['country','sector','year']).employment.rank(pct=True)-.5
  # Fixed random half by identified firm, with row fallback only for nonpanel observations.
  def half(row):
   identity=row.firm if pd.notna(row.firm) else f'row{row.source_row}'
   return int(hashlib.sha256((row.country+'|'+identity+'|fixed-half-v1').encode()).hexdigest()[:8],16)%2
  out['half']=[half(r) for r in out.itertuples()]
  coverage.append(dict(country=m['country'],status='audited',rows=len(out),valid_sales=int(out.sales.notna().sum()),valid_employment=int(out.employment.notna().sum()),valid_share=int(out.share.notna().sum()),positive_native_amount=int(out.amount.notna().sum()),fiscal_dates=int(out.fiscal.notna().sum()),identified_firm_rows=int(out.firm.notna().sum()),market_rows=int(out.valid_market.sum()),tax_requests_observed=int(out.tax_request.notna().sum()),electric_requests_observed=int(out.electric_request.notna().sum()),generator_observed=int(out.generator.notna().sum()),credit_observed=int(out.credit.notna().sum())))
  out.to_csv(P/'cache'/f'{key}.csv',index=False);frames.append(out);print(ix+1,m['country'],len(out),'FY',out.fiscal.notna().sum(),'market',out.valid_market.sum(),flush=True)
 pd.concat(frames,ignore_index=True).to_csv(P/'cache/analytical_interviews.csv',index=False)
 pd.DataFrame(mapping).to_csv(P/'variable_mapping.csv',index=False);pd.DataFrame(coverage).to_csv(P/'country_variable_coverage.csv',index=False);pd.DataFrame(audits).to_csv(P/'mapping_issues.csv',index=False);pd.DataFrame(monitor).to_csv(P/'monitoring_dictionary_candidates.csv',index=False)
if __name__=='__main__':build()
