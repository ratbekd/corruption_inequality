"""Fixed-design SWIID interaction analysis. Run from this project's root.
Dependencies: numpy pandas scipy openpyxl. No selection by significance.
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
import json, re, unicodedata, hashlib
import numpy as np
import pandas as pd
from scipy import stats
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'swiid_interaction/results'; OUT.mkdir(exist_ok=True)
DRAWS=100

def norm(s):
 if 'Ã' in s:
  try: s=s.encode('latin1').decode('utf8')
  except (UnicodeEncodeError,UnicodeDecodeError): pass
 return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().replace('&','and'))

def pool(Q,U,dfcom):
 # Q=M x p; U=M x p x p
 qb=Q.mean(0); ub=U.mean(0); b=np.atleast_2d(np.cov(Q,rowvar=False,ddof=1)); t=ub+(1+1/len(Q))*b
 return qb,ub,b,t

def contrast(Q,U,L,dfcom):
 L=np.asarray(L); q=Q@L; u=np.einsum('i,mij,j->m',L,U,L); m=len(q)
 qb=q.mean(); ub=u.mean(); b=q.var(ddof=1); total=ub+(1+1/m)*b; se=np.sqrt(max(total,0))
 lam=min(max((1+1/m)*b/total,1e-12),1-1e-12) if total>0 else 1e-12
 dfold=(m-1)/lam**2; dfobs=(dfcom+1)/(dfcom+3)*dfcom*(1-lam); df=1/(1/dfold+1/dfobs)
 tval=qb/se if se else np.nan; crit=stats.t.ppf(.975,df)
 return dict(estimate=qb,se=se,df=df,lo=qb-crit*se,hi=qb+crit*se,p=2*stats.t.sf(abs(tval),df),p_positive=stats.t.sf(tval,df),p_negative=stats.t.cdf(tval,df),between_variance=b,within_variance=ub)

def demean(A,g):
 return A-pd.DataFrame(A).groupby(g).transform('mean').to_numpy()

def fit(X,Y,g):
 # Exactly absorb country intercepts; year indicators retained in X.
 Xw=demean(X,g); Yw=demean(Y,g); pinv=np.linalg.pinv(Xw); beta=pinv@Yw; res=Yw-Xw@beta
 G=len(np.unique(g)); rank=np.linalg.matrix_rank(Xw)+G; N=len(g); correction=G/(G-1)*(N-1)/(N-rank)
 p=X.shape[1]-len(years)+1
 U=np.zeros((DRAWS,p,p)); target=pinv[:p,:]
 for group in np.unique(g):
  ix=g==group; projected=target[:,ix]@res[ix,:]
  U+=np.einsum('im,jm->mij',projected,projected)
 U*=correction
 return beta[:p,:].T,U,rank,Xw,Yw

w=pd.read_csv(ROOT/'official_pip/reference_inputs/wgi_cc_2026.csv'); w['D']=1-w.wgi_control_score/100
ge=pd.read_excel(ROOT/'upload/wgidataset_with_sourcedata-2026.xlsx',sheet_name='ge',usecols=['Economy (code)','Year','Governance score (0-100)'])
ge.columns=['country_code','year','GE']; ge.to_csv(OUT/'wgi_ge_source.csv',index=False)
baseline=ge[ge.year.isin([1996,1998,2000])].groupby('country_code').GE.agg(['mean','count']);baseline=baseline[baseline['count']==3].rename(columns={'mean':'GE_baseline'})
cols=['country','year']+[f'_{m}_gini_{o}' for o in ['mkt','disp'] for m in range(1,101)]
s=pd.read_stata(ROOT/'swiid_analysis/swiid9_92/swiid9_92.dta',columns=cols,convert_categoricals=False)
alias=json.loads((ROOT/'swiid_analysis/country_aliases.json').read_text( encoding='utf-8')); alias['Brunei']='BRN'; lookup={norm(a):b for a,b in w[['country_name','country_code']].drop_duplicates().itertuples(index=False,name=None)}
s['country_code']=s.country.map(lambda x:alias.get(x,lookup.get(norm(x)))); s.year=s.year.astype(int)
unmapped=s.loc[s.country_code.isna(),['country']].drop_duplicates();unmapped.to_csv(OUT/'unmapped_countries.csv',index=False)
s=s[s.year.between(2007,2025)].merge(baseline[['GE_baseline']],on='country_code',how='inner',validate='many_to_one')
for k in [0,1,3,5]:
 a=w[['country_code','year','D']].copy();a.year+=k;a=a.rename(columns={'D':f'D{k}'})
 s=s.merge(a,on=['country_code','year'],how='inner',validate='many_to_one')
s=s.dropna(subset=cols[2:]);s=s[s.groupby('country_code').year.transform('size')>=2].sort_values(['country_code','year']).reset_index(drop=True)
assert not s.duplicated(['country_code','year']).any()
countries=s[['country_code','country','GE_baseline']].drop_duplicates();mu=countries.GE_baseline.mean();sd=countries.GE_baseline.std(ddof=1)
s['Z']=(s.GE_baseline-mu)/sd;countries['Z']=(countries.GE_baseline-mu)/sd
countries.to_csv(OUT/'country_moderator.csv',index=False)
s.drop(columns=cols[2:]).to_csv(OUT/'common_sample.csv',index=False)
years=sorted(s.year.unique()); yr=pd.get_dummies(s.year,dtype=float).iloc[:,1:].to_numpy();g=s.country_code.to_numpy()
zlow,zhigh=countries.Z.quantile([.25,.75]);zmedian=countries.Z.median()
audit={'N':len(s),'countries':len(countries),'year_min':int(s.year.min()),'year_max':int(s.year.max()),'GE_mean':mu,'GE_sd':sd,'Z25':zlow,'Z75':zhigh,'GE25':mu+zlow*sd,'GE75':mu+zhigh*sd,'median_years_per_country':float(s.groupby('country_code').size().median()),'unmapped':unmapped.country.tolist(),'support':{}}
coeffs=[];slopes=[];models=[];peaks=[];drawrows=[];checks={}
for k in [0,1,3,5]:
 d=s[f'D{k}'].to_numpy();z=s.Z.to_numpy();low=s.Z<=zmedian;high=s.Z>zmedian
 lq=np.quantile(d[low],[.1,.9]);hq=np.quantile(d[high],[.1,.9]);lo=max(lq[0],hq[0]);hi=min(lq[1],hq[1]);assert lo<hi
 audit['support'][str(k)]={'lowZ_D10_D90':lq.tolist(),'highZ_D10_D90':hq.tolist(),'overlap':[lo,hi],'N_in_overlap':int(((d>=lo)&(d<=hi)).sum()),'corr_D_Z':float(np.corrcoef(d,z)[0,1]),'countries_in_overlap':int(s.loc[(d>=lo)&(d<=hi),'country_code'].nunique())}
 for outcome in ['mkt','disp']:
  Y=s[[f'_{m}_gini_{outcome}' for m in range(1,101)]].to_numpy()
  for inter in [False,True]:
   name=f'{outcome}_lag{k}_'+('interaction' if inter else 'benchmark'); terms=['D','D2']+(['D_Z','D2_Z'] if inter else [])
   shape=np.column_stack([d,d*d,d*z,d*d*z]) if inter else np.column_stack([d,d*d]);X=np.column_stack([shape,yr]);p=len(terms)
   Q,U,rank,Xw,Yw=fit(X,Y,g);qb,ub,b,T=pool(Q,U,len(countries)-1)
   np.savez_compressed(OUT/(name+'.npz'),Q=Q,U=U,Qbar=qb,Ubar=ub,B=b,T=T)
   row=dict(model=name,outcome=outcome,lag=k,interaction=inter,N=len(s),countries=len(countries),rank=rank,primary=(k==3 and outcome=='mkt' and inter),interaction_wald_chi2=np.nan,interaction_wald_asymptotic_p=np.nan)
   if inter:
    stat=qb[2:]@np.linalg.solve(T[2:,2:],qb[2:]);row.update(interaction_wald_chi2=stat,interaction_wald_asymptotic_p=stats.chi2.sf(stat,2))
   models.append(row)
   for j,term in enumerate(terms):
    L=np.eye(p)[j];coeffs.append(dict(model=name,term=term,**contrast(Q,U,L,len(countries)-1)))
    for m in range(100):drawrows.append(dict(model=name,draw=m+1,term=term,estimate=Q[m,j],cluster_se=np.sqrt(U[m,j,j])))
   if inter:
    for zn,zval in [('Z25',zlow),('Z75',zhigh)]:
     for end,x in [('lower',lo),('upper',hi)]:
      L=.1*np.array([1,2*x,zval,2*x*zval]);slopes.append(dict(model=name,Z=zn,z=zval,D=x,endpoint=end,**contrast(Q,U,L,len(countries)-1)))
     a=qb[0]+qb[2]*zval;bb=qb[1]+qb[3]*zval;root=-a/(2*bb) if abs(bb)>1e-14 else np.nan
     grid=np.linspace(0,1,2001);ok=[]
     for x in grid:
      r=contrast(Q,U,[1,2*x,zval,2*x*zval],len(countries)-1);ok.append(r['lo']<=0<=r['hi'])
     ok=np.asarray(ok);starts=np.where(ok & np.r_[True,~ok[:-1]])[0];ends=np.where(ok & np.r_[~ok[1:],True])[0];sets=[[float(grid[a]),float(grid[b])] for a,b in zip(starts,ends)]
     group=low.to_numpy() if zn=='Z25' else high.to_numpy()
     peaks.append(dict(model=name,Z=zn,z=zval,stationary_point=root,kind='maximum' if bb<0 else 'minimum',within_overlap=bool(lo<root<hi),derivative_inversion_95_on_0_1=json.dumps(sets),N_left=int((d<root).sum()),N_right=int((d>root).sum()),group_N_left=int(((d<root)&group).sum()),group_N_right=int(((d>root)&group).sum())))
   # One meaningful numerical verification against full country+year dummy OLS and CR1.
   if name=='mkt_lag3_interaction':
    full=np.column_stack([shape,pd.get_dummies(s.country_code,dtype=float).to_numpy(),yr]);pf=np.linalg.pinv(full);bf=pf@Y[:,0];rf=Y[:,0]-full@bf;uf=np.zeros((p,p))
    for group in np.unique(g):
     ix=g==group;v=pf[:p,ix]@rf[ix];uf+=np.outer(v,v)
    uf*=len(countries)/(len(countries)-1)*(len(s)-1)/(len(s)-np.linalg.matrix_rank(full))
    checks={'max_beta_error_full_dummy':float(abs(bf[:p]-Q[0]).max()),'max_cov_error_full_dummy':float(abs(uf-U[0]).max()),'full_rank':int(np.linalg.matrix_rank(full)),'absorbed_rank':int(rank)}
    assert checks['max_beta_error_full_dummy']<1e-7 and checks['max_cov_error_full_dummy']<1e-6
   print(name,flush=True)
for name,rows in [('coefficients',coeffs),('slopes',slopes),('models',models),('stationary_points',peaks),('draw_coefficients',drawrows)]:pd.DataFrame(rows).to_csv(OUT/(name+'.csv'),index=False)
(OUT/'sample_audit.json').write_text(json.dumps(audit,indent=2), encoding='utf-8');(OUT/'validation.json').write_text(json.dumps(checks,indent=2), encoding='utf-8')
print(json.dumps(audit,indent=2));print(checks)
