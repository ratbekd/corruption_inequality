
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,re,hashlib,unicodedata
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent

def broad(code,rev):
 if not np.isfinite(code) or code<=0:return None
 # Main-product codes are four-digit ISIC codes, sometimes stored without leading zero.
 div=int(code)//100 if code>=100 else int(code)
 if rev==4:
  if 10<=div<=33:return 'manufacturing'
  if 45<=div<=47:return 'trade'
  if 41<=div<=43 or 49<=div<=96:return 'other_services'
 else:
  if 15<=div<=37:return 'manufacturing'
  if 50<=div<=52:return 'trade'
  if div==45 or 55<=div<=93:return 'other_services'
 return None

def region_name(s,country):
 s=str(s).strip().lower().replace('&','and');s=re.sub(r'\s+',' ',s)
 if country=='India':
  if 'andhra' in s or 'telangana' in s:return 'andhra_pradesh_and_telangana'
  if 'arunachal' in s:return 'northeast_group'
  if 'gujarat' in s:return 'gujarat_group'
  if 'punjab' in s:return 'punjab_group'
  if 'tamil' in s:return 'tamil_nadu_group'
  if 'jammu' in s:return 'jammu_kashmir_group'
  if s in ['orissa','odisha']:return 'odisha'
  if s in ['uttaranchal','uttarakhand']:return 'uttarakhand'
 return re.sub('[^a-z0-9]+','_',s).strip('_')

frames=[];mapping=[];coverage=[]
for entry in json.loads((P/'source_files.json').read_text( encoding='utf-8')):
 country=entry['country'];cols=entry['fields'];d=pd.read_stata(entry['path'],columns=cols,convert_categoricals=False)
 regcols=[x for x in cols if x=='a2' or x.endswith('_a2')];reg=pd.read_stata(entry['path'],columns=regcols,convert_categoricals=True)
 rn=pd.Series(None,index=d.index,dtype=object)
 for col in regcols:
  a=reg[col].astype(object);valid=d[col].gt(0)&d[col].notna();rn.loc[valid]=a.loc[valid].astype(str)
 d['region_raw']=rn;d['region']=rn.map(lambda x:region_name(x,country) if pd.notna(x) else None)
 for yr,g in d.groupby('year'):
  for raw,clean in g[['region_raw','region']].drop_duplicates().itertuples(index=False,name=None):mapping.append(dict(country=country,year=int(yr),original=raw,harmonized=clean))
 isiccols=[x for x in cols if re.search(r'd1a2(_v4)?$',x)];codes=pd.Series(np.nan,index=d.index);rev=pd.Series(0,index=d.index)
 for isrev in [3,4]:
  for col in isiccols:
   if ('v4' in col)==(isrev==4):
    good=d[col].gt(0)&d[col].notna();codes.loc[good]=d.loc[good,col];rev.loc[good]=isrev
 d['isic']=codes;d['revision']=rev;d['sector']=[broad(a,b) for a,b in zip(codes,rev)]
 d['country']=country;d['year']=d.year.astype(int)
 d['firm']=country+'_'+d.panelid.astype(str);d['half']=d.firm.map(lambda s:int(hashlib.sha256(('firm-split-20261105:'+s).encode()).hexdigest()[:8],16)%2)
 d['sales']=d.d2.where(d.d2.gt(0));d['employment']=d.l1.where(d.l1.gt(0));d['log_emp']=np.log(d.employment);d['log_rpw']=np.log(d.sales/d.employment)
 d['share']=d.j7a.where(d.j7a.between(0,100));d['reported_amount']=d.j7b.where(d.j7b.ge(0));d['log_amount']=np.log(d.reported_amount.where(d.reported_amount.gt(0)))
 d['tax_req']=np.where(d.j3.eq(1)&d.j5.isin([1,2]),d.j5.eq(1).astype(float),np.nan)
 d['tax_contact']=d.j3.eq(1).astype(int);d['tax_answer']=d.j3.eq(1)&d.j5.isin([1,2])
 for yr,g in d.groupby('year'):
  coverage.append(dict(country=country,year=yr,N=len(g),region_known=int(g.region.notna().sum()),sector_known=int(g.sector.notna().sum()),valid_sales_employment=int(g.log_rpw.notna().sum()),valid_share=int(g.share.notna().sum()),positive_share=int(g.share.gt(0).sum()),positive_amount=int(g.log_amount.notna().sum()),valid_tax_request=int(g.tax_req.notna().sum()),tax_contacts=int(g.tax_contact.sum()),requests=int(g.tax_req.eq(1).sum())))
 d=d[d.panelid.gt(0)&d.region.notna()&d.sector.notna()].copy();assert not d.duplicated(['firm','year']).any()
 d['geo']=country+'_'+d.region;d['cy']=country+'_'+d.year.astype(str);d['cell']=d.geo+'_'+d.sector+'_'+d.year.astype(str)
 keep=['country','year','firm','half','region','geo','sector','cy','cell','isic','revision','sales','employment','log_emp','log_rpw','share','reported_amount','log_amount','tax_req','tax_contact','tax_answer','wmedian']
 frames.append(d[keep])
d=pd.concat(frames,ignore_index=True);assert not d.duplicated(['firm','year']).any();d.to_csv(P/'clean_firm_panel.csv',index=False)
pd.DataFrame(coverage).to_csv(P/'cleaning_coverage.csv',index=False);pd.DataFrame(mapping).to_csv(P/'region_crosswalk.csv',index=False)
# Inspect cell coverage before fitting any regressions.
rows=[]
for cell,g in d.groupby('cell'):
 for half in [0,1]:
  a=g[g.half==half];b=g[g.half!=half];rows.append(dict(country=g.country.iloc[0],cell=cell,half=half,N_outcome=int(a.log_rpw.notna().sum()),N_inspected_valid=int(b.tax_req.notna().sum())))
x=pd.DataFrame(rows);x.to_csv(P/'split_support_before_fit.csv',index=False)
for minimum in [5,10]:
 good=x.N_outcome.ge(20)&x.N_inspected_valid.ge(minimum);print('Threshold',minimum,'eligible cell directions',int(good.sum()),'cells',x.loc[good,'cell'].nunique(),'bycountry',x.loc[good].country.value_counts().to_dict())
print('Clean',len(d),'firms',d.firm.nunique(),'regions',d.geo.nunique())
