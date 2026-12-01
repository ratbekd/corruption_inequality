"""Weighted linear models with country-clustered CR1 covariance."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import numpy as np
import pandas as pd
from scipy.stats import t

def holm(pvalues):
 p=np.array(pvalues,float);out=np.full(len(p),np.nan);ix=np.flatnonzero(np.isfinite(p))
 order=ix[np.argsort(p[ix])];m=len(order);last=0.
 for j,i in enumerate(order):
  last=max(last,(m-j)*p[i]);out[i]=min(1.,last)
 return out

def fit(d,outcome,exposure,extra=(),min_countries=20):
 base=dict(outcome=outcome,exposure=exposure,p=np.nan,estimate_pp=np.nan,inference_available=False)
 cols=[outcome,exposure,'weight','COUNTRY','URBRUR',*extra]
 x=d.loc[:,list(dict.fromkeys(cols))].dropna().copy()
 counts=x.groupby('COUNTRY').size();eligible=counts[counts>=30].index
 x=x[x.COUNTRY.isin(eligible)].copy()
 if len(x)==0:return dict(base,status='no eligible observations')
 x['w']=x.weight/x.groupby('COUNTRY').weight.transform('sum')
 names=['constant',exposure,*extra]
 A=np.column_stack([np.ones(len(x)),x[exposure],*[x[v].to_numpy() for v in extra]])
 fe=pd.get_dummies(x[['COUNTRY','URBRUR']].astype(str),drop_first=True,dtype=float)
 A=np.column_stack([A,fe.to_numpy()]);names+=list(fe.columns)
 w=x.w.to_numpy();y=x[outcome].to_numpy();Aw=A*np.sqrt(w[:,None]);yw=y*np.sqrt(w)
 b,_,rank,_=np.linalg.lstsq(Aw,yw,rcond=None)
 if rank!=A.shape[1]:return dict(base,status='design is not full rank',n=len(x),rank=int(rank),columns=A.shape[1])
 resid=y-A@b;bread=np.linalg.inv(Aw.T@Aw)
 ids,clusters=np.unique(x.COUNTRY.to_numpy(),return_inverse=True);G=len(ids);N=len(x);K=A.shape[1]
 score=np.zeros((G,K));np.add.at(score,clusters,A*(w*resid)[:,None])
 if G<2 or N<=K:return dict(base,status='insufficient covariance support')
 cov=bread@(score.T@score)@bread*G/(G-1)*(N-1)/(N-K)
 se=float(np.sqrt(max(cov[1,1],0.)))
 support=int((x.groupby('COUNTRY')[exposure].nunique()>1).sum())
 infer=support>=min_countries and se>0
 crit=float(t.ppf(.975,G-1));p=float(2*t.sf(abs(b[1]/se),G-1)) if infer else np.nan
 return dict(outcome=outcome,exposure=exposure,status='estimated',n=N,countries=G,
   countries_with_exposure_variation=support,estimate_pp=float(100*b[1]),se_pp=100*se,
   ci_low_pp=float(100*(b[1]-crit*se)) if infer else np.nan,
   ci_high_pp=float(100*(b[1]+crit*se)) if infer else np.nan,p=p,
   inference_available=infer,country_ids=','.join(map(str,ids)),
   inference_note='Country-clustered CR1, full design rank, t(G-1); equal country weight in each analysis sample. Not complete survey-design inference.')
