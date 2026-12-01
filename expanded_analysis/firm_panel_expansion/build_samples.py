
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import pandas as pd,numpy as np,json
P=Path(__file__).resolve().parent

def build():
 all_rows=pd.read_csv(P/'cache/analytical_interviews.csv',dtype={'firm':'string'});all_rows['cell']=all_rows.market+'|'+all_rows.year.astype(int).astype(str);d=all_rows[all_rows.valid_market].copy();d['cell']=d.market+'|'+d.year.astype(int).astype(str);d['country_wave']=d.country+'|'+d.year.astype(int).astype(str)
 ids=all_rows[all_rows.firm.notna()].copy();ids['firm_key']=ids.country+'|'+ids.firm
 assert not ids.duplicated(['firm_key','year']).any()
 schedules={c:sorted(g.year.unique()) for c,g in all_rows.groupby('country')}
 ids['next_year']=[(schedules[c][schedules[c].index(y)+1] if schedules[c].index(y)+1<len(schedules[c]) else np.nan) for c,y in zip(ids.country,ids.year)]
 pairs=ids.merge(ids,how='left',left_on=['firm_key','next_year'],right_on=['firm_key','year'],suffixes=('_0','_1'),indicator=True)
 pairs=pairs[pairs.next_year_0.notna()].copy();pairs['reinterviewed']=pairs._merge.eq('both')
 retention=pairs.groupby('country_0').agg(baseline_scheduled_opportunities=('firm_key','size'),next_wave_reinterviews=('reinterviewed','sum')).reset_index().rename(columns={'country_0':'country'})
 retention['retention_rate']=retention.next_wave_reinterviews/retention.baseline_scheduled_opportunities;retention.to_csv(P/'results/followup_availability.csv',index=False)
 pairs=pairs[pairs.reinterviewed & pairs.valid_market_0 & pairs.valid_market_1.fillna(False) & (pairs.market_0==pairs.market_1)].copy();pairs['h']=pairs.fiscal_1-pairs.fiscal_0
 ok=pairs.h.between(1,15)&(pairs.fiscal_1>pairs.year_0)&pairs.log_rpw_0.notna()&pairs.log_rpw_1.notna()&pairs.age_0.notna()
 pairs=pairs[ok].copy();pairs['growth']= (pairs.log_rpw_1-pairs.log_rpw_0)/pairs.h
 pairs['country']=pairs.country_0;pairs['market']=pairs.market_0;pairs['pair_market']=pairs.market+'|'+pairs.year_0.astype(int).astype(str)+'-'+pairs.year_1.astype(int).astype(str)
 pairs['pair_country']=pairs.country+'|'+pairs.year_0.astype(int).astype(str)+'-'+pairs.year_1.astype(int).astype(str)
 pairs['log_age']=np.log1p(pairs.age_0);pairs['rank']=pairs.rank_0;pairs['no_generator']=1-pairs.generator_0
 pairs.to_csv(P/'cache/adjacent_growth_pairs.csv',index=False)
 # Cross-fitted level and cohort cells: opposite-half tax requests, contact gated upstream.
 exposure=d.groupby(['cell','half']).tax_request.agg(['mean','count']).reset_index();lookup={(r.cell,int(r.half)):(float(r['mean']),int(r['count'])) for _,r in exposure.iterrows()}
 levels=[]
 for (cell,half),g in d[d.log_rpw.notna()].groupby(['cell','half']):
  B,n=lookup.get((cell,1-int(half)),(np.nan,0))
  if len(g)<20 or n<10 or not np.isfinite(B):continue
  levels.append(dict(country=g.country.iloc[0],market=g.market.iloc[0],market_half=g.market.iloc[0]+'|'+str(half),country_wave=g.country_wave.iloc[0],year=int(g.year.iloc[0]),half=int(half),sd=g.log_rpw.std(ddof=0),iqr=g.log_rpw.quantile(.75)-g.log_rpw.quantile(.25),bribe=B,exposure_n=n,outcome_n=len(g)))
 pd.DataFrame(levels).to_csv(P/'cache/dispersion_levels.csv',index=False)
 changes=[]
 for key,g in pairs.groupby(['pair_market','half_0','fiscal_0','fiscal_1']):
  if len(g)<20:continue
  cell=g.cell_0.iloc[0];half=int(g.half_0.iloc[0]);B,n=lookup.get((cell,1-half),(np.nan,0))
  if n<10 or not np.isfinite(B):continue
  y0=g.log_rpw_0.to_numpy();y1=g.log_rpw_1.to_numpy()
  changes.append(dict(country=g.country.iloc[0],pair_country=g.pair_country.iloc[0],market_half=g.market.iloc[0]+'|'+str(half),year0=int(g.year_0.iloc[0]),year1=int(g.year_1.iloc[0]),fiscal0=int(key[2]),fiscal1=int(key[3]),half=half,delta_sd=float(np.std(y1)-np.std(y0)),delta_iqr=float(np.quantile(y1,.75)-np.quantile(y1,.25)-np.quantile(y0,.75)+np.quantile(y0,.25)),bribe=B,exposure_n=n,outcome_n=len(g)))
 pd.DataFrame(changes).to_csv(P/'cache/dispersion_changes.csv',index=False)
 status=dict(interviews_valid_market=len(d),countries_valid_market=int(d.country.nunique()),adjacent_growth_pairs=len(pairs),growth_countries=int(pairs.country.nunique()),level_cells=len(levels),cohort_change_cells=len(changes),scheduled_opportunities=int(retention.baseline_scheduled_opportunities.sum()),reinterviews=int(retention.next_wave_reinterviews.sum()))
 (P/'results/sample_build.json').write_text(json.dumps(status,indent=2)+'\n', encoding='utf-8');print(json.dumps(status,indent=2))
if __name__=='__main__':build()
