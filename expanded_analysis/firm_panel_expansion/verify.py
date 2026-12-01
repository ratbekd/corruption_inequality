"""Meaningful numerical and source-coding checks, separate from survey findings."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import numpy as np,pandas as pd,json,hashlib
from estimators import fit,fe_rank,spline
P=Path(__file__).resolve().parent
rng=np.random.default_rng(121126);N=24*3*30
D=pd.DataFrame({'country':np.repeat(np.arange(24),90),'wave':np.tile(np.repeat(np.arange(3),30),24),'market':np.tile(np.repeat(np.arange(3),10),24*3),'x':rng.normal(size=N)})
D['market_id']=D.country.astype(str)+'|'+D.market.astype(str);D['cw']=D.country.astype(str)+'|'+D.wave.astype(str)
D['y']=.8*D.x+.2*D.country-.3*D.wave+ rng.normal(size=N)
r,st=fit(D,'y',['x'],['market_id','cw'],'fixture',min_cell=2,min_country=30);assert st is not None
# Independent dense dummy construction and Moore-Penrose inverse.
F=pd.get_dummies(D[['market_id','cw']],drop_first=False,dtype=float).to_numpy();A=np.column_stack([D.x,F]);Y=D.y.to_numpy();w=st['w']
Aw=A*np.sqrt(w[:,None]);yw=Y*np.sqrt(w);B=np.linalg.lstsq(Aw,yw,rcond=None)[0];rank=np.linalg.matrix_rank(Aw);bread=np.linalg.pinv(Aw.T@Aw);err=Y-A@B
score=np.array([(A[D.country==c]*(w[D.country==c]*err[D.country==c])[:,None]).sum(axis=0) for c in sorted(D.country.unique())]);V=bread@(score.T@score)@bread*24/23*(N-1)/(N-rank)
assert abs(B[0]-st['b'][0])<1e-9 and abs(V[0,0]-st['V'][0,0])<1e-9
assert st['K']==rank
# Spline linear tails and exact dimension.
k=np.array([0,.1,.3,.8]);Z=spline(np.array([-.3,-.2,-.1,1,1.1,1.2]),k)
assert Z.shape==(6,3) and np.allclose(Z[0]-2*Z[1]+Z[2],0,atol=1e-10) and np.allclose(Z[3]-2*Z[4]+Z[5],0,atol=1e-10)
d=pd.read_csv(P/'cache/analytical_interviews.csv',dtype={'firm':'string'})
assert d.country.nunique()==119
assert d.loc[d.tax_contact.ne(1),'tax_request'].isna().all();assert d.loc[d.electric_contact.ne(1),'electric_request'].isna().all()
assert d.share.dropna().between(0,100).all() and (d.sales.dropna()>0).all() and (d.employment.dropna()>0).all()
assert d.loc[(d.country=='Philippines')&(d.year==2009),'fiscal'].isna().all()
ids=d[d.firm.notna()];assert not ids.duplicated(['country','firm','year']).any()
# Verify fixed random halves across observations of the same identified firm.
assert ids.groupby(['country','firm']).half.nunique().max()==1
assert ((d.fiscal<=2026)|d.fiscal.isna()).all()
g=pd.read_csv(P/'cache/adjacent_growth_pairs.csv');assert (g.fiscal_1>g.year_0).all() and (g.market_0==g.market_1).all() and g.h.between(1,15).all()
schedules={c:sorted(z.year.unique()) for c,z in d.groupby('country')}
assert all(schedules[c][schedules[c].index(y)+1]==end for c,y,end in zip(g.country,g.year_0,g.year_1))
assert np.allclose(g.growth,(g.log_rpw_1-g.log_rpw_0)/g.h)
levels=pd.read_csv(P/'cache/dispersion_levels.csv');assert levels.exposure_n.ge(10).all() and levels.outcome_n.ge(20).all()
# Independently reconstruct a cross-fit cell and its opposite-half exposure.
r0=levels.iloc[len(levels)//2];cell=d[(d.market==r0.market)&(d.year==r0.year)]
y=cell[(cell.half==r0.half)&cell.log_rpw.notna()].log_rpw;e=cell[cell.half==1-r0.half].tax_request.dropna()
assert len(y)==r0.outcome_n and len(e)==r0.exposure_n and abs(np.std(y)-r0.sd)<1e-10 and abs(e.mean()-r0.bribe)<1e-10
# Independently reconstruct one actual coefficient/SE via scalar residualization.
z=np.load(P/'cache/model_share_market.npz');x=z['X'][:,0];yy=z['Y'];w=z['w'];b=x@(w*yy)/(x@(w*x));res=yy-x*b;score=np.bincount(z['ids'],weights=w*x*res);G=int(z['G']);K=int(z['K']);n=len(x);v=sum(score**2)/(x@(w*x))**2*G/(G-1)*(n-1)/(n-K)
assert abs(b-z['b'][0])<1e-10 and abs(v-z['V'][0,0])<1e-10
expected=(P/'design.sha256').read_text( encoding='utf-8').split()[0];assert hashlib.sha256((P/'design.json').read_bytes()).hexdigest()==expected
out=dict(fixture_only_numerical_checks=['Two-way absorbed coefficient and full-rank country CR1 covariance match independent dense dummy estimator','Restricted cubic spline has linear tails'],actual_data_checks=['119 selected sources, one per economy','Noncontact never coded as no request','Payment/scale value ranges','Unique identified firm/year keys','Fixed firm halves','No imputed fiscal dates; Philippine 2009 excluded','Future fiscal outcome timing and same-market adjacent pairs','Independently reconstructed cross-fit cell','Actual payment-share coefficient and SE independently reproduced'],frozen_exploratory_design_hash_matches=True)
(P/'results/validation.json').write_text(json.dumps(out,indent=2)+'\n', encoding='utf-8');print(json.dumps(out,indent=2))
