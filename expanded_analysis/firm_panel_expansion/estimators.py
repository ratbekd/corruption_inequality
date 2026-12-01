"""Absorbed weighted linear models with full-rank country-clustered CR1 inference."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import numpy as np,pandas as pd
from scipy.stats import t,f
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

def holm(p):
 a=np.array(p,float);out=np.full(len(a),np.nan);ix=np.flatnonzero(np.isfinite(a));order=ix[np.argsort(a[ix])];last=0.
 for j,k in enumerate(order):last=max(last,(len(order)-j)*a[k]);out[k]=min(1.,last)
 return out

def absorb(A,codes,w,tol=1e-10):
 z=A.copy()
 for it in range(1000):
  old=z.copy()
  for g in codes:
   den=np.bincount(g,weights=w);means=np.column_stack([np.bincount(g,weights=w*z[:,j],minlength=len(den))/den for j in range(z.shape[1])]);z-=means[g]
  if np.max(np.abs(z-old))<tol:return z,it+1
 raise ValueError('Absorption failed to converge')

def fe_rank(codes):
 if len(codes)==1:return int(codes[0].max()+1)
 a,b=codes;na=int(a.max()+1);nb=int(b.max()+1)
 graph=coo_matrix((np.ones(len(a)),(a,na+b)),shape=(na+nb,na+nb));components=connected_components(graph,directed=False,return_labels=False)
 return int(na+nb-components)

def fit(data,y,x,fe,name,min_cell=5,min_country=30):
 req=list(dict.fromkeys([y,*x,*fe,'country']));d=data[req].replace([np.inf,-np.inf],np.nan).dropna().copy()
 for _ in range(30):
  n=len(d)
  for v in fe:d=d[d.groupby(v)[v].transform('size')>=min_cell]
  d=d[d.groupby('country').country.transform('size')>=min_country]
  if len(d)==n:break
 base=dict(model=name,outcome=y,regressors=x,fixed_effects=fe,n=len(d),countries=int(d.country.nunique()),status='not estimated')
 if len(d)<max(50,len(x)*3) or d.country.nunique()<2:return base,None
 codes=[pd.factorize(d[v],sort=True)[0] for v in fe];w=(len(d)/d.country.nunique()/d.groupby('country').country.transform('size')).to_numpy()
 Z,it=absorb(d[[y,*x]].to_numpy(float),codes,w);Y=Z[:,0];X=Z[:,1:];W=X*np.sqrt(w[:,None]);b,_,rank,_=np.linalg.lstsq(W,Y*np.sqrt(w),rcond=None)
 if rank!=len(x):base['status']='target/control design not full rank';return base,None
 K=fe_rank(codes)+rank;N=len(d);G=d.country.nunique()
 if N<=K:base['status']='insufficient residual degrees of freedom';return base,None
 inv=np.linalg.inv(W.T@W);err=Y-X@b;cid,ids=pd.factorize(d.country,sort=True);scores=np.zeros((G,len(x)));np.add.at(scores,cid,X*(w*err)[:,None]);V=inv@(scores.T@scores)@inv*G/(G-1)*(N-1)/(N-K)
 se=np.sqrt(np.maximum(np.diag(V),0));support=[int(pd.Series(X[:,j]**2*w).groupby(cid).sum().gt(1e-12).sum()) for j in range(len(x))]
 infer=[s>=20 and v>0 for s,v in zip(support,se)];crit=t.ppf(.975,G-1)
 base.update(status='estimated',absorbed_rank=int(K-rank),full_rank=int(K),absorption_iterations=it,coefficients=[dict(term=xx,estimate=float(bb),se=float(ss),ci_low=float(bb-crit*ss) if inf else None,ci_high=float(bb+crit*ss) if inf else None,p=float(2*t.sf(abs(bb/ss),G-1)) if inf else None,residual_support_countries=supp,inference_available=bool(inf)) for xx,bb,ss,inf,supp in zip(x,b,se,infer,support)],covariance=V.tolist(),country_ids=list(ids),country_counts=d.country.value_counts().to_dict())
 # Partial target-information shares expose concentration beyond equal country totals.
 shares={}
 for j in range(min(2,len(x))):
  other=np.delete(X,j,axis=1);target=X[:,j]
  residual=target-other@np.linalg.lstsq(other*np.sqrt(w[:,None]),target*np.sqrt(w),rcond=None)[0] if other.shape[1] else target
  info=pd.Series(w*residual**2).groupby(cid).sum();share=info/info.sum();shares[x[j]]={str(ids[k]):float(v) for k,v in share.items()}
 base['target_information_shares']=shares
 return base,dict(data=d,X=X,Y=Y,w=w,b=b,V=V,G=G,K=K,ids=cid,fe_codes=codes,resid=err)

def spline(z,knots):
 z=np.asarray(z,float);k=np.asarray(knots,float);scale=(k[-1]-k[0])**2
 if len(set(k))!=len(k):raise ValueError('Non-distinct spline knots')
 tail=np.maximum(z-k[-1],0)**3;pen=np.maximum(z-k[-2],0)**3
 cols=[z]
 for knot in k[:-2]:cols.append((np.maximum(z-knot,0)**3-pen*(k[-1]-knot)/(k[-1]-k[-2])+tail*(k[-2]-knot)/(k[-1]-k[-2]))/scale)
 return np.column_stack(cols)

def fieller(b,V,G):
 # Ratio peak = -b1/(2*b2); inversion of t interval for b1+2*z*b2.
 q=t.ppf(.975,G-1)**2;A=4*(b[1]**2-q*V[1,1]);B=4*(b[0]*b[1]-q*V[0,1]);C=b[0]**2-q*V[0,0];disc=B*B-4*A*C
 if abs(A)<1e-14:
  if abs(B)<1e-14:return dict(type='whole real line' if C<=0 else 'empty',bounds=[])
  root=-C/B;return dict(type='half line below' if B>0 else 'half line above',bounds=[float(root)])
 if disc<0:return dict(type='whole real line' if A<0 else 'empty',bounds=[])
 roots=sorted([(-B-np.sqrt(disc))/(2*A),(-B+np.sqrt(disc))/(2*A)])
 return dict(type='bounded interval' if A>0 else 'two unbounded intervals',bounds=list(map(float,roots)))
