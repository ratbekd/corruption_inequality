
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import t, chi2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"results";OUT.mkdir(exist_ok=True)
# Fixed sample and exact compatibility audit.
m=pd.read_csv(ROOT/'sources/matched_country_years.csv')
summary=pd.read_csv(ROOT/'sources/swiid9_92_summary.csv')
audit=m.merge(summary,on=['country','year'],validate='one_to_one',suffixes=('_matched','_summary'))
assert len(audit)==2698
for name in ['gini_mkt','gini_disp','abs_red','rel_red']:
    assert np.array_equal(audit[name+'_matched'],audit[name+'_summary'])
assert np.allclose(m.gini_mkt-m.gini_disp,m.abs_red)
d=pd.read_stata(ROOT/'sources/swiid9_92.dta',convert_categoricals=False)
d['country']=d['country'].str.replace("CÃ´te d'Ivoire","Côte d'Ivoire",regex=False)
m=m.merge(d,on=['country','year'],validate='one_to_one',suffixes=('','_draw'))
assert len(m)==2698 and m.country.nunique()==71
assert (m.exposure_year==m.year-1).all()
M=m[[f'_{j}_gini_mkt' for j in range(1,101)]].to_numpy();D=m[[f'_{j}_gini_disp' for j in range(1,101)]].to_numpy()
assert np.isfinite(M).all() and np.isfinite(D).all()
Y=[M,D,M-D,100*(M-D)/M]
c=m.corruption_lag1.to_numpy();groups=pd.factorize(m.country)[0];G=groups.max()+1;n=len(m)
# Full country/year indicators, one omitted year; retained rank enters CR1.
F=pd.concat([pd.get_dummies(m.country,dtype=float),pd.get_dummies(m.year,dtype=float).iloc[:,1:]],axis=1).to_numpy()
assert np.linalg.matrix_rank(F)==F.shape[1]
Q=np.linalg.qr(F,mode='reduced')[0]
def residual(v):return v-Q@(Q.T@v)
def spline(x,knots):
    k=np.asarray(knots);u=np.maximum(x[:,None]-k[None,:],0)**3
    z=[x]
    for j in range(len(k)-2):z.append((u[:,j]-u[:,-2]*(k[-1]-k[j])/(k[-1]-k[-2])+u[:,-1]*(k[-2]-k[j])/(k[-1]-k[-2]))/(k[-1]-k[0])**2)
    return np.column_stack(z)
knots=np.quantile(c,[.05,.275,.5,.725,.95]); records=[];profiles=[]
# Independent full-dummy OLS validation of a joint draw and CR1 covariance.
full=np.column_stack([c,F]);fullinv=np.linalg.inv(full.T@full);fullbeta=np.linalg.lstsq(full,M[:,0],rcond=None)[0];fullerr=M[:,0]-full@fullbeta
fullmeat=np.zeros((full.shape[1],full.shape[1]))
for g in range(G):
    sc=full[groups==g].T@fullerr[groups==g];fullmeat+=np.outer(sc,sc)
fullcov=fullinv@fullmeat@fullinv*G/(G-1)*(n-1)/(n-full.shape[1])
xr=residual(c[:,None]);yr=residual(M[:,[0]]);iv=np.linalg.inv(xr.T@xr);be=iv@xr.T@yr;ee=yr-xr@be
me=sum(float((xr[groups==g].T@ee[groups==g]).item())**2 for g in range(G))
vv=float(iv.item()**2*me*G/(G-1)*(n-1)/(n-F.shape[1]-1))
assert np.isclose(be.item(),fullbeta[0],rtol=1e-8,atol=1e-8)
assert np.isclose(vv,fullcov[0,0],rtol=1e-8,atol=1e-8)
for model,X in [('linear',c[:,None]),('spline',spline(c,knots)),('spline_original',spline(c,[.012,.164,.480,.719,.895]))]:
    X=residual(X);inv=np.linalg.inv(X.T@X);p=X.shape[1];rank=F.shape[1]+p
    for outcome,y in zip(['market','disposable','derived_absolute_gap','derived_relative_gap'],Y):
        y=residual(y);beta=inv@X.T@y;err=y-X@beta
        meat=np.zeros((100,p,p))
        for g in range(G):
            score=X[groups==g].T@err[groups==g];meat+=np.einsum('im,jm->mij',score,score)
        U=np.einsum('ij,mjk,kl->mil',inv,meat,inv)*G/(G-1)*(n-1)/(n-rank)
        b=beta.mean(axis=1);within=U.mean(axis=0);between=np.cov(beta,bias=False).reshape(p,p);T=within+1.01*between
        def contrast(v):
            est=float(v@b);var=float(v@T@v);bw=float(v@between@v);frac=1.01*bw/var if var>0 else 0
            old=99/frac**2 if frac>0 else np.inf;obs=(G-1)*(G)/(G+2)*(1-frac);df=1/(1/old+1/obs);se=np.sqrt(var);crit=t.ppf(.975,df)
            return est,se,est-crit*se,est+crit*se,df
        if model=='linear':
            est,se,lo,hi,df=contrast(np.array([.1]));records.append(dict(model=model,outcome=outcome,estimate=est,se=se,lower=lo,upper=hi,df=df,p=2*t.sf(abs(est/se),df)))
        else:
            w=float(b[1:]@np.linalg.solve(T[1:,1:],b[1:]));records.append(dict(model=model,outcome=outcome,nonlinearity_p_asymptotic=chi2.sf(w,p-1)))
            grid=np.linspace(knots[0],knots[-1],151);ks=knots if model=='spline' else [.012,.164,.480,.719,.895]
            V=spline(grid,ks)-spline(np.array([.193]),ks)
            for x,v in zip(grid,V):
                est,se,lo,hi,df=contrast(v) if np.any(v) else (0,0,0,0,70)
                profiles.append(dict(model=model,outcome=outcome,corruption=x,estimate=est,se=se,lower=lo,upper=hi,df=df))
pd.DataFrame(records).to_csv(OUT/'pooled_estimates.csv',index=False);pr=pd.DataFrame(profiles);pr.to_csv(OUT/'pooled_profiles.csv',index=False)
fig,ax=plt.subplots(1,2,figsize=(10,3.5))
for j,outcome in enumerate(['market','disposable']):
    z=pr[(pr.model=='spline')&(pr.outcome==outcome)];a=ax[j];a.plot(z.corruption,z.estimate);a.fill_between(z.corruption,z.lower,z.upper,alpha=.2);a.axhline(0,color='gray',lw=.8);a.set(title=outcome.capitalize()+' Gini',xlabel='Previous-year political corruption',ylabel='Difference from corruption 0.193')
fig.tight_layout();fig.savefig(ROOT/'pooled_swiid.png',dpi=200)
print(pd.DataFrame(records).to_string(index=False));print('Pooled sample and estimation checks passed.')
