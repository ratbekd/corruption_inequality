"""Fixed exploratory follow-up to four-country Enterprise Surveys analyses.
Run from any cwd. Dependencies: numpy pandas scipy matplotlib.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
from decimal import Decimal
import hashlib,json,itertools,argparse
import numpy as np
import pandas as pd
from scipy import stats
from scipy.special import expit
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent; R=P/'results';R.mkdir(exist_ok=True)
assert hashlib.sha256((P/'design.json').read_bytes()).hexdigest()==(P/'design.sha256').read_text( encoding='utf-8').strip()
MIN_G=20; MIN_N=200

def norm(x):return str(int(Decimal(str(x))))
def read_inputs():
 p=pd.read_csv(P/'sources/panel_input.csv');q=pd.read_csv(P/'sources/pair_input.csv');c=pd.read_csv(P/'sources/clean_firm_panel.csv');s=pd.read_csv(P/'sources/four_country_service_records.csv')
 assert not p.duplicated(['firm','year']).any() and not q.duplicated(['firm','year_0','year']).any()
 assert p.groupby('firm').half.nunique().max()==1
 waves={country:sorted(g.year.unique()) for country,g in p.groupby('country')}; nxt={(c,a):b for c,w in waves.items() for a,b in zip(w[:-1],w[1:])}
 p['next_year']=[nxt.get((a,b),np.nan) for a,b in zip(p.country,p.year)]
 q['scheduled_next']=[nxt.get((a,b),np.nan)==z for a,b,z in zip(q.country,q.year_0,q.year)]
 p['cellid'],lev=pd.factorize(p.cell);lookup=dict(zip(lev,range(len(lev))));q['exp0']=2*q.cell_0.map(lookup)+(1-q.half);q.exp0=q.exp0.astype(int)
 p['exp0']=2*p.cellid+(1-p.half);p.exp0=p.exp0.astype(int)
 p['firm_num']=p.firm.str.split('_',n=1).str[1].map(norm);s['firm_num']=s.firm.map(norm)
 assert not p.duplicated(['country','firm_num','year']).any()
 elec=s[s.service.eq('electricity')].copy();assert not elec.duplicated(['country','firm_num','year']).any()
 lookup=elec[['country','firm_num','year']].copy();lookup['raw_next']=1;lookup.year=lookup.year.astype(int)
 p=p.merge(lookup.rename(columns={'year':'next_year'}),on=['country','firm_num','next_year'],how='left',validate='many_to_one');p.raw_next=p.raw_next.fillna(0)
 e=elec[['country','firm_num','year','applied','days_raw','request_raw']]
 ep=p[['country','firm_num','year','firm']].merge(e,on=['country','firm_num','year'],how='left',validate='one_to_one',indicator=True)
 assert ep._merge.eq('both').all()
 p=p.merge(ep[['firm','year','applied','days_raw','request_raw']],on=['firm','year'],validate='one_to_one')
 q=q.merge(p[['firm','year','applied','days_raw','request_raw']].rename(columns={'year':'year_0','applied':'applied_0','days_raw':'days_0','request_raw':'request_0'}),on=['firm','year_0'],how='left',validate='many_to_one')
 return p,q,c,s,2*len(lev)
panel,pairs,clean,services,K=read_inputs()

def exposure(p,q,freq=None,minimum=10):
 f=np.ones(len(p)) if freq is None else np.asarray(freq);v=p.tax_req.notna().to_numpy();key=2*p.cellid.to_numpy()+p.half.to_numpy();cnt=np.bincount(key[v],weights=f[v],minlength=K);total=np.bincount(key[v],weights=f[v]*p.tax_req.to_numpy()[v],minlength=K)
 means=np.divide(total,cnt,out=np.full(K,np.nan),where=cnt>0);out=q.copy();keys=out.exp0.to_numpy();out['B0']=means[keys];out['N0']=cnt[keys]
 if 'weight' not in out:out['weight']=1.
 return out[out.N0.ge(minimum)&out.weight.gt(0)].copy()

def demean(A,c,w):
 A=np.asarray(A); A=A[:,None] if A.ndim==1 else A
 sums=np.bincount(c,weights=w);mean=np.column_stack([np.bincount(c,weights=w*A[:,j])/sums for j in range(A.shape[1])]);return A-mean[c]

def cluster_cov(A,err,w,groups,rank):
 # A and err have already been multiplied by sqrt(weights).
 err=np.asarray(err);inv=np.linalg.pinv(A);codes,levels=pd.factorize(groups);G=len(levels);scores=np.zeros((G,A.shape[1]));np.add.at(scores,codes,(inv*err[None,:]).T)
 return scores.T@scores*G/(G-1)*(len(A)-1)/(len(A)-rank)

def growth(d,quad=False,outcome='g_rpw',baseline=True,equal=False,cov=True,support=True):
 names=['Z_B0']+(['Z_B0_squared'] if quad else [])
 d=d[d.scheduled_next].dropna(subset=[outcome,'g_rpw','Z','B0','log_age0','log_rpw_0','sales_0']).copy()
 d=d[d.weight.gt(0)];d=d[d.groupby('market').market.transform('size').ge(2)].copy()
 info=dict(N=len(d),firms=d.firm.nunique(),regions=d.geo.nunique(),countries=d.country.nunique(),status='estimated')
 if len(d)<5:return {**info,'status':'insufficient support'},None
 Z=d.Z.to_numpy();tgt=np.column_stack([Z*d.B0]+([Z*d.B0**2] if quad else []));trends=pd.get_dummies(d.csperiod,dtype=float).to_numpy()*Z[:,None]
 controls=[d.log_age0.to_numpy()]
 if baseline:controls.append(np.log(d.sales_0.to_numpy()) if outcome=='g_sales' else d.log_rpw_0.to_numpy())
 X=np.column_stack([tgt,np.column_stack(controls),trends]);Y=d[outcome].to_numpy();w=d.weight.to_numpy(float)
 if equal:w=w/d.groupby('country').weight.transform('sum').to_numpy()
 codes,levels=pd.factorize(d.market);Xw=demean(X,codes,w);Yw=demean(Y,codes,w).ravel();A=Xw*np.sqrt(w)[:,None];AY=Yw*np.sqrt(w);rnk=np.linalg.matrix_rank(A);rank=rnk+len(levels);pt=tgt.shape[1]
 info['rank']=int(rank)
 if np.linalg.matrix_rank(A[:,pt:])+pt!=rnk or len(d)-rank<10 or (support and (len(d)<MIN_N or info['regions']<MIN_G)):
  return {**info,'status':'insufficient support or unidentified target'},None
 beta=np.linalg.lstsq(A,AY,rcond=None)[0];err=AY-A@beta
 V=cluster_cov(A,err,w,d.geo,rank)[:pt,:pt] if cov else None
 return info,dict(d=d,A=A,AY=AY,beta=beta,V=V,pt=pt,names=names,rank=rank,w=w,err=err)

def summarize(model,info,a):
 support.append(dict(model=model,**info))
 if a is None:return
 G=info['regions'];crit=stats.t.ppf(.975,G-1)
 for j,name in enumerate(a['names']):
  b=a['beta'][j];se=np.sqrt(max(0,a['V'][j,j]));coeff.append(dict(model=model,term=name,estimate=b,se=se,lower=b-crit*se,upper=b+crit*se,p=2*stats.t.sf(abs(b/se),G-1),N=info['N'],regions=G,countries=info['countries']))

# Stable normalization of pre-period follow-up risk, not inverse closure weights.
def selection(q):
 p=panel.copy();p['age']=p.fiscal_year-p.b5;p['log_age']=np.log1p(p.age.where(p.age.ge(0)))
 p=p[p.next_year.notna()&p.sales.gt(0)&p.employment.gt(0)].dropna(subset=['log_age','log_rpw']).copy()
 # Target inclusion is the same analytical opportunity as primary growth, before local exposure eligibility.
 eligible=q[q.scheduled_next].dropna(subset=['g_rpw','log_age0','Z','log_rpw_0','sales_0'])
 keys=set(zip(eligible.firm,eligible.year_0));p['usable']=[float((a,b) in keys) for a,b in zip(p.firm,p.year)]
 strata=p.country+'|'+p.sector+'|'+p.year.astype(str);fe=pd.get_dummies(strata,dtype=float).to_numpy()
 num=p[['log_emp','log_rpw','log_age']].to_numpy();num=(num-num.mean(axis=0))/num.std(axis=0);X=np.column_stack([num,fe]);Y=p.usable.to_numpy();b=np.zeros(X.shape[1]);converged=False
 for i in range(100):
  pr=np.clip(expit(X@b),1e-8,1-1e-8);ww=pr*(1-pr);H=X.T@(ww[:,None]*X)+np.eye(X.shape[1])*1e-8;step=np.linalg.solve(H,X.T@(Y-pr)-1e-8*b);b+=step
  if np.max(np.abs(step))<1e-7:converged=True;break
 if not converged:raise RuntimeError('Selection logit failed convergence')
 pr=expit(X@b);p['predicted']=pr;p['clipped']=np.clip(pr,.05,.95);p['stratum_rate']=p.groupby(strata).usable.transform('mean');p['ipw']=np.minimum(10,p.stratum_rate/p.clipped)
 p.groupby(['country','year']).agg(baseline=('firm','size'),raw_reinterview=('raw_next','sum'),usable=('usable','sum'),mean_employment=('employment','mean')).reset_index().to_csv(R/'followup_counts.csv',index=False)
 p['initial_group']=pd.cut(p.R0,[-np.inf,.25,.75,np.inf],labels=['bottom_quartile','middle','top_quartile'])
 p.groupby(['country','initial_group'],observed=True).agg(N=('firm','size'),raw_rate=('raw_next','mean'),usable_rate=('usable','mean')).reset_index().to_csv(R/'followup_by_initial_size.csv',index=False)
 p[['country','firm','year','next_year','raw_next','usable','predicted','ipw']].to_csv(R/'followup_probabilities.csv',index=False)
 audit=dict(N=len(p),raw_reinterview=int(p.raw_next.sum()),usable=int(p.usable.sum()),converged=converged,iterations=i+1,clipped_predictions=int(((pr<.05)|(pr>.95)).sum()),weight_min=float(p.ipw.min()),weight_max=float(p.ipw.max()))
 (R/'selection_audit.json').write_text(json.dumps(audit,indent=2), encoding='utf-8');return p[['firm','year','ipw']].rename(columns={'year':'year_0'})

# Balanced survivor cohort, never mix entrants into a change in dispersion.
def dispersion_cells(d):
 d=d[d.scheduled_next].dropna(subset=['log_rpw_0','log_rpw','B0']).copy();rows=[]
 for market,g in d.groupby('market',sort=False):
  w=g.weight.to_numpy(float);n=w.sum()
  if n<20 or len(g)<2:continue
  x0=g.log_rpw_0.to_numpy();x1=g.log_rpw.to_numpy();h=g.h.to_numpy();assert np.ptp(h)<1e-10 and g.B0.nunique()==1
  def sd(x):return np.sqrt(np.sum(w*(x-np.average(x,weights=w))**2)/(n-1))
  def iqr(x):
   # Frequency bootstrap weights are integer, point sample weights are all 1.
   xx=np.repeat(x,w.astype(int));return np.quantile(xx,.75)-np.quantile(xx,.25)
  rows.append(dict(market=market,country=g.country.iloc[0],geo=g.geo.iloc[0],csperiod=g.csperiod.iloc[0],B0=g.B0.iloc[0],N0=g.N0.iloc[0],N_firms=int(n),h=h[0],sd0=sd(x0),sd1=sd(x1),g_sd=(sd(x1)-sd(x0))/h[0],g_iqr=(iqr(x1)-iqr(x0))/h[0]))
 return pd.DataFrame(rows)

def cellfit(d,outcome='g_sd',base=False,cov=True,support_check=True):
 if d.empty:return dict(status='insufficient support',N=0,regions=0,countries=0),None
 names=['B0','B0_squared'];X=np.column_stack([d.B0,d.B0**2]+([d.sd0] if base else []));F=pd.concat([pd.get_dummies(d.csperiod,dtype=float),pd.get_dummies(d.geo,dtype=float)],axis=1).to_numpy();A=np.column_stack([X,F]);rank=np.linalg.matrix_rank(A);info=dict(N=len(d),regions=d.geo.nunique(),countries=d.country.nunique(),rank=int(rank),status='estimated')
 if np.linalg.matrix_rank(A[:,2:])+2!=rank or len(d)-rank<10 or (support_check and (len(d)<30 or info['regions']<MIN_G)):return {**info,'status':'insufficient support or unidentified target'},None
 Y=d[outcome].to_numpy();b=np.linalg.lstsq(A,Y,rcond=None)[0];e=Y-A@b;V=cluster_cov(A,e,np.ones(len(d)),d.geo,rank)[:2,:2] if cov else None
 return info,dict(d=d,A=A,AY=Y,beta=b,V=V,pt=2,names=names,rank=rank,w=np.ones(len(d)),err=e)

def service_diagnostics(measured):
 # Exact roster matches established in read_inputs; only electricity preselected.
 ep=panel.copy();ep['request']=ep.request_raw.map({1:1.,2:0.});ep['noncomplete']=np.where(ep.days_raw.ge(0),0.,np.where(ep.days_raw.isin([-5,-6]),1.,np.nan))
 applicants=ep[ep.applied.eq(1)].copy();applicants.groupby(['country','year']).agg(applicants=('firm','size'),known_request=('request','count'),request_yes=('request','sum'),known_status=('noncomplete','count'),noncomplete=('noncomplete','sum')).reset_index().to_csv(R/'electricity_availability.csv',index=False)
 d=measured[measured.scheduled_next&measured.applied_0.eq(1)&measured.request_0.isin([1,2])].dropna(subset=['g_rpw','log_age0','log_rpw_0','Z']).copy()
 info=dict(status='insufficient support',N=len(d),regions=d.geo.nunique(),countries=d.country.nunique())
 if len(d)>=MIN_N and d.geo.nunique()>=MIN_G:
  req=d.request_0.eq(1).astype(float).to_numpy();X=np.column_stack([req,req*d.Z,d.Z,d.log_rpw_0,d.log_age0]);F=pd.concat([pd.get_dummies(d.csperiod,dtype=float),pd.get_dummies(d.geo,dtype=float)],axis=1).to_numpy();A=np.column_stack([X,F]);rank=np.linalg.matrix_rank(A)
  if np.linalg.matrix_rank(A[:,2:])+2==rank and len(d)-rank>=10:
   b=np.linalg.lstsq(A,d.g_rpw,rcond=None)[0];e=d.g_rpw-A@b;V=cluster_cov(A,e,np.ones(len(d)),d.geo,rank)[:2,:2];info.update(status='estimated',rank=int(rank));summarize('electricity_request_later_growth',info,dict(beta=b,V=V,names=['own_request','own_request_Z']))
  else:support.append(dict(model='electricity_request_later_growth',**info))
 else:support.append(dict(model='electricity_request_later_growth',**info))
 # Same-interview diagnostic among applicants; outcome is completion, not bribe paid.
 a=applicants.dropna(subset=['request','noncomplete','log_emp','log_rpw']).copy();F=pd.concat([pd.get_dummies(a.country+'|'+a.year.astype(str)+'|'+a.sector,dtype=float),pd.get_dummies(a.geo,dtype=float)],axis=1).to_numpy();A=np.column_stack([a.request,a.log_emp,a.log_rpw,F]);rank=np.linalg.matrix_rank(A);info=dict(N=len(a),regions=a.geo.nunique(),countries=a.country.nunique(),rank=int(rank),status='estimated')
 if len(a)>=MIN_N and info['regions']>=MIN_G and np.linalg.matrix_rank(A[:,1:])+1==rank and len(a)-rank>=10:
  b=np.linalg.lstsq(A,a.noncomplete,rcond=None)[0];e=a.noncomplete-A@b;V=cluster_cov(A,e,np.ones(len(a)),a.geo,rank)[:1,:1];summarize('electricity_request_noncompletion',info,dict(beta=b,V=V,names=['own_request']))
 else:support.append(dict(model='electricity_request_noncompletion',**{**info,'status':'insufficient support'}))
 return applicants

def country_wild(a):
 A=a['A'];Y=a['AY'];d=a['d'];fullinv=np.linalg.pinv(A);b=a['beta'];vc=cluster_cov(A,a['err'],a['w'],d.country,a['rank']);se=np.sqrt(vc[0,0]);obs=b[0]/se
 nuisance=A[:,1:];fit0=nuisance@np.linalg.lstsq(nuisance,Y,rcond=None)[0];u=Y-fit0;codes,lev=pd.factorize(d.country);rows=[]
 for signs in itertools.product([-1,1],repeat=len(lev)):
  yy=fit0+u*np.array(signs)[codes];bb=fullinv@yy;err=yy-A@bb;vv=cluster_cov(A,err,a['w'],d.country,a['rank']);tt=bb[0]/np.sqrt(vv[0,0]);rows.append(dict(signs=str(signs),t=float(tt)))
 pd.DataFrame(rows).to_csv(R/'wild_country_draws.csv',index=False)
 out=dict(countries=len(lev),country_cluster_se=float(se),country_cluster_t_df=int(len(lev)-1),country_cluster_p=float(2*stats.t.sf(abs(obs),len(lev)-1)),wild_patterns=len(rows),wild_two_sided_p=float(np.mean(np.abs([r['t'] for r in rows])>=abs(obs)-1e-10)),note='Four-country sensitivity; not a reliable causal test or a claim of exact finite-sample validity.')
 (R/'country_inference_sensitivity.json').write_text(json.dumps(out,indent=2), encoding='utf-8')

support=[];coeff=[]
def run(B=499):
 measured=exposure(panel,pairs);sel=selection(pairs);measured=measured.merge(sel,on=['firm','year_0'],how='left',validate='many_to_one');measured.to_csv(R/'measured_growth_pairs.csv',index=False)
 specs=[('lag_linear',measured,dict()),('lag_quadratic',measured,dict(quad=True)),('no_baseline_control',measured,dict(baseline=False)),('sales_growth',measured,dict(outcome='g_sales')),('equal_country',measured,dict(equal=True)),('earlier_classification',measured[measured.initial_wave<measured.year_0],dict())]
 ip=measured[measured.ipw.notna()].copy();ip['weight']=ip.ipw;specs.append(('followup_weighted',ip,dict()))
 for c in sorted(measured.country.unique()):specs.append(('leave_out_'+c,measured[measured.country.ne(c)],dict()))
 fits={}
 for name,d,kw in specs:
  info,a=growth(d,**kw);summarize(name,info,a);fits[name]=a;print(name,info,flush=True)
 primary=fits['lag_linear'];quadratic=fits['lag_quadratic']
 if primary is None:raise RuntimeError('Primary design failed; retain support audit without substituting a preferred model')
 primary['d'].to_csv(R/'primary_growth_sample.csv',index=False)
 assert len(primary['d'])==len(quadratic['d']) and np.array_equal(primary['d'].firm,quadratic['d'].firm)
 country_wild(primary)
 # Independent full-FE OLS, including its full-rank finite-sample correction.
 d=primary['d'];w=primary['w'];F=pd.get_dummies(d.market,dtype=float).to_numpy();Z=d.Z.to_numpy();X=np.column_stack([Z*d.B0,d.log_age0,d.log_rpw_0,pd.get_dummies(d.csperiod,dtype=float).to_numpy()*Z[:,None],F]);Y=d.g_rpw.to_numpy();bb=np.linalg.lstsq(X,Y,rcond=None)[0];rank=np.linalg.matrix_rank(X);V=cluster_cov(X,Y-X@bb,w,d.geo,rank)
 validation=dict(full_dummy_coefficient_error=float(abs(bb[0]-primary['beta'][0])),full_dummy_covariance_error=float(abs(V[0,0]-primary['V'][0,0])),rank_equal=bool(rank==primary['rank']),same_linear_quadratic_sample=True,no_own_reports=bool((pairs.exp0%2==1-pairs.half).all()),service_roster_exact_match=True)
 assert validation['full_dummy_coefficient_error']<1e-8 and validation['full_dummy_covariance_error']<1e-8 and validation['rank_equal']
 (R/'validation.json').write_text(json.dumps(validation,indent=2), encoding='utf-8')
 cells=dispersion_cells(measured);cells.to_csv(R/'balanced_dispersion_cells.csv',index=False)
 for name,y,base in [('balanced_sd','g_sd',False),('balanced_iqr','g_iqr',False),('balanced_sd_baseline_control','g_sd',True)]:
  info,a=cellfit(cells,y,base);summarize(name,info,a);fits[name]=a;print(name,info,flush=True)
 service_diagnostics(measured)
 pd.DataFrame(support).to_csv(R/'model_support.csv',index=False);pd.DataFrame(coeff).to_csv(R/'coefficients.csv',index=False)
 d=primary['d'];d.groupby(['country','year_0','year']).agg(N=('firm','size'),firms=('firm','nunique'),regions=('geo','nunique'),min_h=('h','min'),median_h=('h','median'),max_h=('h','max'),B0=('B0','mean')).reset_index().to_csv(R/'interval_support.csv',index=False)
 audit=dict(panel_rows=len(panel),firms=panel.firm.nunique(),pairs_before_baseline_exposure=len(pairs),pairs_baseline_exposure=len(measured),next_scheduled_exposure_pairs=int(measured.scheduled_next.sum()),primary_N=len(d),primary_firms=d.firm.nunique(),primary_regions=d.geo.nunique(),country_counts=d.country.value_counts().to_dict(),baseline_exposure_range=d.B0.quantile([.1,.9]).to_dict(),region_movers=int(panel.groupby('firm').geo.nunique().gt(1).sum()),balanced_cells=len(cells))
 (R/'sample_audit.json').write_text(json.dumps(audit,indent=2), encoding='utf-8')
 # Country shares of residualized interaction information, after nuisance adjustment.
 T=primary['A'][:,0];C=primary['A'][:,1:];tr=T-C@np.linalg.lstsq(C,T,rcond=None)[0];inf=pd.DataFrame(dict(country=d.country.to_numpy(),geo=d.geo.to_numpy(),information=tr**2));info=inf.groupby('country').information.sum();(info/info.sum()).rename('information_share').to_csv(R/'country_information_shares.csv')
 # Region within country, then whole observed histories within each region block.
 # Financial endpoints and frozen ranks remain attached to firm histories.
 blocks={}
 for geo,p in panel.groupby('geo',sort=False):
  p=p.reset_index(drop=True);ids,lev=pd.factorize(p.firm);q=pairs[pairs.geo.eq(geo)].copy();q['fid']=q.firm.map(dict(zip(lev,range(len(lev)))));assert q.fid.notna().all();blocks[geo]=(p,ids,lev,q)
 groups={c:p.geo.unique() for c,p in panel.groupby('country')};rng=np.random.default_rng(20261109);draws=[]
 for rep in range(B):
  chunks=[];j=0
  for country,geos in groups.items():
   for geo in rng.choice(geos,len(geos),replace=True):
    p,ids,lev,q=blocks[geo];f=rng.multinomial(len(lev),np.full(len(lev),1/len(lev)));qq=q.copy();qq['weight']=f[qq.fid.to_numpy(int)];z=exposure(p,qq,f[ids]);z['geo']=z.geo+'|'+str(j);z['market']=z.market+'|'+str(j);j+=1;chunks.append(z)
  dd=pd.concat(chunks,ignore_index=True);row=dict(draw=rep+1)
  for name,quad in [('lag_linear',False),('lag_quadratic',True)]:
   info,a=growth(dd,quad=quad,cov=False,support=False);row[name+'_N']=info['N'];row[name+'_b1']=a['beta'][0] if a else np.nan
   if quad:row[name+'_b2']=a['beta'][1] if a else np.nan
  cc=dispersion_cells(dd);info,a=cellfit(cc,cov=False,support_check=False);row['balanced_sd_N']=info['N'];row['balanced_sd_b1']=a['beta'][0] if a else np.nan;row['balanced_sd_b2']=a['beta'][1] if a else np.nan;draws.append(row)
  if (rep+1)%50==0:print('Bootstrap',rep+1,flush=True)
 boot=pd.DataFrame(draws);boot.to_csv(R/'bootstrap_draws.csv',index=False);bs={}
 for col in boot.columns:
  if '_b' in col:bs[col]=dict(success=int(boot[col].notna().sum()),requested=B,lower=float(boot[col].quantile(.025)),upper=float(boot[col].quantile(.975)))
 (R/'bootstrap_summary.json').write_text(json.dumps(bs,indent=2), encoding='utf-8')
 # Relative annual growth gradient per +0.1 baseline incidence, rank75 minus25.
 ends=np.quantile(primary['d'][['market','B0']].drop_duplicates().B0,[.1,.9]);contr=[]
 for label,a,tag in [('lag_linear',primary,'lag_linear'),('lag_quadratic',quadratic,'lag_quadratic')]:
  for name,b0 in zip(['p10','p90'],ends):
   L=np.array([5.]+([10*b0] if a['pt']==2 else []));est=float(L@a['beta'][:a['pt']]);se=np.sqrt(L@a['V']@L);vals=5*boot[tag+'_b1']+(10*b0*boot[tag+'_b2'] if a['pt']==2 else 0);contr.append(dict(model=label,endpoint=name,B0=b0,annual_log_pp=est,region_se=se,bootstrap_lower=vals.quantile(.025),bootstrap_upper=vals.quantile(.975)))
 pd.DataFrame(contr).to_csv(R/'relative_growth_contrasts.csv',index=False)
 # Plot a conditional gradient, with exposure-recomputing percentile bands.
 grid=np.linspace(ends[0],ends[1],101);b1=boot.lag_quadratic_b1.to_numpy();b2=boot.lag_quadratic_b2.to_numpy();curves=5*(b1[:,None]+2*b2[:,None]*grid);lo,hi=np.nanquantile(curves,[.025,.975],axis=0);mid=5*(quadratic['beta'][0]+2*quadratic['beta'][1]*grid)
 fig,ax=plt.subplots(figsize=(7,4));ax.plot(grid,mid);ax.fill_between(grid,lo,hi,alpha=.2);ax.axhline(0,color='gray',lw=.8);ax.set(xlabel='Baseline local tax-bribe-request incidence',ylabel='Annual growth gap (100 × log change/year)\n(rank 75 minus rank 25), per +0.1 incidence',title='Firm revenue per worker: differential growth');ax.grid(alpha=.15);fig.tight_layout();fig.savefig(P/'firm_panel_growth.png',dpi=200);plt.close(fig)
 print('All checks passed; models, bootstrap and contrasts written.',flush=True)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--bootstrap',type=int,default=499);args=parser.parse_args();run(args.bootstrap)
