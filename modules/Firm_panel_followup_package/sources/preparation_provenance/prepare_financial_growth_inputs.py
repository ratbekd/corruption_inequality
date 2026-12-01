
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent;root=P.parent
base=pd.read_csv(root/'firm_mechanisms/clean_firm_panel.csv');base['rank_wave']=base.groupby(['country','sector','year']).employment.rank(method='average',pct=True)
first=base.sort_values('year').drop_duplicates('firm').set_index('firm');base['R0']=base.firm.map(first.rank_wave);base['initial_wave']=base.firm.map(first.year)
rows=[];audit=[]
legacy={('India',2014):(2013,'2014 questionnaire explicitly FY2012/2013'),('Kenya',2007):(2006,'2007 questionnaire and legacy field labels refer to 2006'),('Nepal',2009):(2008,'legacy fiscal-year labels explicitly 2007/2008'),('Nepal',2013):(2012,'legacy fiscal-year labels explicitly 2011/2012')}
for country,g in base.groupby('country',sort=False):
 f=pd.read_csv(P/(country+'_financial_input.csv'));assert 'firm' in f, 'Preserve exact source ID formatting before CSV serialization'
 assert g[['firm','year']].merge(f[['firm','year']],on=['firm','year'],how='inner').shape[0]==len(g), 'Financial keys must match every cleaned row'
 b=g.merge(f.drop(columns=['country','panelid','d2','l1','j3','j5']),on=['firm','year'],how='left',validate='one_to_one')
 b['electricity']=np.nan
 for c in b:
  if c=='n2b' or c.endswith('_n2b'):b['electricity']=b.electricity.fillna(b[c].where(b[c].ge(0)))
 b['cost_complete']=b.n2a.ge(0)&b.n2e.ge(0)&b.electricity.ge(0)
 b['surplus']=b.sales-b.n2a-b.n2e-b.electricity;b.loc[~b.cost_complete,'surplus']=np.nan
 b['fiscal_year']=np.nan;b['fy_source']='unverified'
 for c in b:
  if c.endswith('_a20y'):
   valid=b[c].between(1990,2026);b.loc[valid,'fiscal_year']=b.loc[valid,c];b.loc[valid,'fy_source']='reported '+c
 if country=='Philippines':
  mapping={2:2014,3:2014,4:2015};valid=b.year.eq(2015)&b.eaa3a3y.isin(mapping);b.loc[valid,'fiscal_year']=b.loc[valid,'eaa3a3y'].map(mapping);b.loc[valid,'fy_source']='decoded eaa3a3y value labels (codes are not years)'
 for (cc,year),(fy,source) in legacy.items():
  if cc==country:
   valid=b.year.eq(year);b.loc[valid,'fiscal_year']=fy;b.loc[valid,'fy_source']=source
 for wave,z in b.groupby('year'):
  audit.append(dict(country=country,wave=int(wave),N=len(z),manufacturing=int(z.sector.eq('manufacturing').sum()),manufacturing_complete_costs=int((z.sector.eq('manufacturing')&z.cost_complete).sum()),manufacturing_positive_surplus=int((z.sector.eq('manufacturing')&z.surplus.gt(0)).sum()),verified_fiscal_year=int(z.fiscal_year.notna().sum()),fy_sources=';'.join(z.fy_source.unique())))
 rows.append(b[['country','year','firm','half','geo','region','sector','cell','sales','employment','log_emp','log_rpw','tax_req','R0','initial_wave','n2a','n2e','electricity','surplus','cost_complete','fiscal_year','fy_source','b5']])
d=pd.concat(rows,ignore_index=True).sort_values(['firm','year']);d.to_csv(P/'panel_input.csv',index=False);pd.DataFrame(audit).to_csv(P/'outcome_audit.csv',index=False)
# Consecutive observed firm interviews, not assumed annual observations.
start=d.groupby('firm').shift(1).add_suffix('_0');pairs=pd.concat([d,start],axis=1);pairs=pairs[pairs.year_0.notna()].copy()
pairs['same_market']=pairs.geo.eq(pairs.geo_0)&pairs.sector.eq(pairs.sector_0);pairs['h']=pairs.fiscal_year-pairs.fiscal_year_0;pairs['h_survey']=pairs.year-pairs.year_0
pairs['age0']=pairs.fiscal_year_0-pairs.b5_0;pairs['log_age0']=np.log1p(pairs.age0.where(pairs.age0.ge(0)));pairs['Z']=pairs.R0-.5
pairs['csperiod']=pairs.country+'|'+pairs.sector+'|'+pairs.year_0.astype(int).astype(str)+'-'+pairs.year.astype(int).astype(str)+'|'+pairs.fiscal_year_0.astype(str)+'-'+pairs.fiscal_year.astype(str)
pairs['market']=pairs.geo+'|'+pairs.csperiod+'|h'+pairs.half.astype(str);pairs['cell_0']=pairs.cell_0.astype(str)
pairs['g_sales']=np.log(pairs.sales/pairs.sales_0)/pairs.h;pairs['g_surplus']=np.log(pairs.surplus.where(pairs.surplus.gt(0))/pairs.surplus_0.where(pairs.surplus_0.gt(0)))/pairs.h
pairs['g_rpw']=(pairs.log_rpw-pairs.log_rpw_0)/pairs.h
pairs['primary_outcome_ok']=pairs.sector.eq('manufacturing')&pairs.sector_0.eq('manufacturing')&pairs.surplus.gt(0)&pairs.surplus_0.gt(0)
pairs=pairs[pairs.same_market&pairs.h.gt(0)&pairs.h_survey.gt(0)&pairs.log_age0.notna()&pairs.R0.notna()].reset_index(drop=True);pairs.to_csv(P/'pair_input.csv',index=False)
# Opposite-half exposure requires ten inspected respondents with known answers at both endpoints.
e=d.dropna(subset=['tax_req']).groupby(['cell','half']).tax_req.agg(['mean','size']);look={(a,int(b)): (r['mean'],r['size']) for (a,b),r in e.iterrows()}
for side,suffix in [('start','_0'),('end','')]:
 vals=[look.get((cell,1-int(half)),(np.nan,0)) for cell,half in zip(pairs['cell'+suffix],pairs.half)];pairs['B_'+side]=[v[0] for v in vals];pairs['N_'+side]=[v[1] for v in vals]
valid=pairs.N_start.ge(10)&pairs.N_end.ge(10);z=pairs[valid];print('All potential pairs',len(pairs),'exposure-qualified',len(z),'regions',z.geo.nunique());print('Main surplus',int(z.primary_outcome_ok.sum()),'regions',z[z.primary_outcome_ok].geo.nunique(),'by country',z[z.primary_outcome_ok].country.value_counts().to_dict());print('Sales',int(z.g_sales.notna().sum()));pairs[['firm','year_0','year','geo','sector','market','primary_outcome_ok','B_start','B_end','N_start','N_end']].to_csv(P/'support_before_fit.csv',index=False)
