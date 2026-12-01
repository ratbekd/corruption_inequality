"""Descriptive hump tests with CR1 country-clustered inference. No data fetching."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def basis(x, model, knots):
    x = np.asarray(x, dtype=float)
    if model == 'quadratic': return np.column_stack([x, x*x])
    # Restricted cubic spline: linear tails, four knots, three coefficients.
    a, b = knots[-2:]
    def term(k):
        return (np.maximum(x-k, 0)**3 - np.maximum(x-a, 0)**3*(b-k)/(b-a)
                + np.maximum(x-b, 0)**3*(a-k)/(b-a)) / (b-knots[0])**2
    return np.column_stack([x] + [term(k) for k in knots[:-2]])

def design(d, model, knots, fe):
    z = basis(d.corruption, model, knots)
    if not fe: return np.column_stack([np.ones(len(d)), z])
    dummy = pd.get_dummies(d[['country_code','year']].astype(str), drop_first=True, dtype=float)
    return np.column_stack([np.ones(len(d)), z, dummy.to_numpy()])

def fit(d, model, knots, fe, covariance=True):
    # Frisch-Waugh-Lovell: absorb country intercepts and retain year indicators.
    # This is algebraically equivalent to the full country/year dummy regression.
    Z = basis(d.corruption, model, knots)
    k = Z.shape[1]
    y = d.gini_100.to_numpy(float)
    groups = d.country_code.to_numpy()
    ids = np.unique(groups)
    if fe:
        Y = pd.get_dummies(d.year.astype(str), drop_first=True, dtype=float).to_numpy()
        full = pd.DataFrame(np.column_stack([y, Z, Y]))
        means = full.groupby(pd.Series(groups)).transform('mean').to_numpy()
        residualized = full.to_numpy()-means
        y = residualized[:, 0]
        X = residualized[:, 1:]
        shape_start = 0
        nuisance = X[:, k:]
        rank = np.linalg.matrix_rank(X) + len(ids)
    else:
        X = np.column_stack([np.ones(len(d)), Z])
        shape_start = 1
        nuisance = X[:, :1]
        rank = np.linalg.matrix_rank(X)
    shape_X = X[:, shape_start:shape_start+k]
    if nuisance.shape[1]:
        residual_basis = shape_X - nuisance @ np.linalg.lstsq(nuisance, shape_X, rcond=None)[0]
    else:
        residual_basis = shape_X
    if np.linalg.matrix_rank(residual_basis) < k:
        raise ValueError('Corruption terms not identified.')
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    if len(ids)<3 or len(d)<=rank:
        raise ValueError('Insufficient clusters or residual degrees of freedom.')
    shape_slice = slice(shape_start, shape_start+k)
    if not covariance:
        return beta[shape_slice]
    e = y-X@beta
    scores = pd.DataFrame(X*e[:,None]).groupby(pd.Series(groups)).sum().to_numpy()
    bread = np.linalg.pinv(X.T@X)
    V = bread@(scores.T@scores)@bread * len(ids)/(len(ids)-1)*(len(d)-1)/(len(d)-rank)
    return beta[shape_slice], V[shape_slice,shape_slice], len(ids)-1, len(d), rank

def fieller(b, V, critical):
    # Confidence set for c solving b1+2*c*b2=0, by inversion of its t test.
    A = 4*(b[1]**2-critical**2*V[1,1])
    B = 4*(b[0]*b[1]-critical**2*V[0,1])
    C = b[0]**2-critical**2*V[0,0]
    if abs(A) < 1e-14:
        if abs(B) < 1e-14: return 'all real numbers' if C <= 0 else 'empty'
        r=-C/B; return f'(-inf, {r:.6g}]' if B>0 else f'[{r:.6g}, inf)'
    disc=B*B-4*A*C
    if disc<0: return 'all real numbers' if A<0 else 'empty'
    roots=sorted([(-B-np.sqrt(disc))/(2*A),(-B+np.sqrt(disc))/(2*A)])
    l,r=roots
    return f'[{l:.6g}, {r:.6g}]' if A>0 else f'(-inf, {l:.6g}] union [{r:.6g}, inf)'

def run(panel, out, B=499, seed=20261104, measures=('corruption',)):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    src=pd.read_csv(panel)
    required={'country_code','year','welfare_type','gini_100'} | set(measures)
    if not required.issubset(src): raise ValueError('Missing columns: '+str(required-set(src)))
    src['welfare_type']=src.welfare_type.str.lower()
    if not src.welfare_type.isin(['income','consumption']).all(): raise ValueError('Unknown welfare type.')
    if src.duplicated(['country_code','year','welfare_type']).any(): raise ValueError('Duplicate survey keys.')
    rng=np.random.default_rng(seed); results=[]; coefs=[]; curves=[]; boot=[]; errors=[]
    for measure in measures:
      for welfare in ['income','consumption']:
        a=src[src.welfare_type.eq(welfare)].copy()
        a['corruption']=pd.to_numeric(a[measure],errors='raise')
        a=a.replace([np.inf,-np.inf],np.nan).dropna(subset=['country_code','year','gini_100','corruption'])
        if not a.gini_100.between(0,100).all(): raise ValueError('Gini must be in [0,100].')
        for fe in [False,True]:
          # Between-country regression: one equally weighted country mean per country.
          d=a.copy() if fe else a.groupby('country_code',as_index=False)[['gini_100','corruption']].mean()
          spec='country_year_FE' if fe else 'between_country_means'
          if len(d)<15 or d.country_code.nunique()<10:
              errors.append(dict(measure=measure,welfare=welfare,spec=spec,error='Fewer than 15 observations or 10 countries')); continue
          lo,hi=d.corruption.quantile([.05,.95]); knots=d.corruption.quantile([.05,.35,.65,.95]).to_numpy()
          if len(np.unique(knots))<4:
              errors.append(dict(measure=measure,welfare=welfare,spec=spec,error='Repeated spline knots'));continue
          for model in ['quadratic','spline']:
            tag=dict(measure=measure,welfare=welfare,spec=spec,model=model)
            try: b,V,df,n,rank=fit(d,model,knots,fe)
            except ValueError as e: errors.append(dict(**tag,error=str(e)));continue
            crit=stats.t.ppf(.975,df); se=np.sqrt(np.maximum(np.diag(V),0))
            for j in range(len(b)):
                coefs.append(dict(**tag,term=f'b{j+1}',estimate=b[j],se=se[j],
                    ci_low=b[j]-crit*se[j],ci_high=b[j]+crit*se[j],p=2*stats.t.sf(abs(b[j]/se[j]),df)))
            row=dict(**tag,n=n,countries=d.country_code.nunique(),rank=rank,cluster_df=df,
                     support_low=lo,support_high=hi,knots=json.dumps(knots.tolist()))
            # Joint test of all nonlinear terms; separate from a comparison of nonnested models.
            q=b[1:]; W=float(q@np.linalg.pinv(V[1:,1:])@q)/len(q)
            row['nonlinearity_F']=W;row['nonlinearity_p']=stats.f.sf(W,len(q),df)
            for end,x in [('low',lo),('high',hi)]:
                h=1e-5*max(1,hi-lo)
                z=((basis([x+h],model,knots)-basis([x-h],model,knots))/(2*h))[0]
                slope=float(z@b);sse=float(np.sqrt(max(z@V@z,0)))
                row[f'slope_{end}']=slope;row[f'slope_{end}_se']=sse
                row[f'slope_{end}_ci_low']=slope-crit*sse;row[f'slope_{end}_ci_high']=slope+crit*sse
                row[f'countries_{end}_tail']=d.loc[d.corruption.le(lo) if end=='low' else d.corruption.ge(hi),'country_code'].nunique()
            # Intersection-union test: increasing at low end AND decreasing at high end.
            row['hump_IUT_p']=max(stats.t.sf(row['slope_low']/row['slope_low_se'],df),
                                      stats.t.cdf(row['slope_high']/row['slope_high_se'],df))
            grid=np.linspace(lo,hi,101); ref=basis([(lo+hi)/2],model,knots)[0]
            z=basis(grid,model,knots)-ref
            values=z@b; ses=np.sqrt(np.maximum(np.einsum('ij,jk,ik->i',z,V,z),0))
            for x,y,s in zip(grid,values,ses):curves.append(dict(**tag,corruption=x,relative_gini=y,ci_low=y-crit*s,ci_high=y+crit*s))
            if model=='quadratic':
                turn=-b[0]/(2*b[1]) if b[1]!=0 else np.nan
                row.update(turning_point=turn,concave=bool(b[1]<0),turn_in_support=bool(lo<turn<hi),
                    turning_fieller_95=fieller(b,V,crit),
                    observations_below=int((d.corruption<turn).sum()),observations_above=int((d.corruption>turn).sum()),
                    countries_below=d.loc[d.corruption<turn,'country_code'].nunique(),
                    countries_above=d.loc[d.corruption>turn,'country_code'].nunique())
                ids=d.country_code.unique();valid=0;concave=0
                for draw in range(B):
                    parts=[]
                    for j,g in enumerate(rng.choice(ids,len(ids),replace=True)):
                        part=d[d.country_code.eq(g)].copy();part['country_code']=f'draw_{j}';parts.append(part)
                    try: bb=fit(pd.concat(parts,ignore_index=True),model,knots,fe,False)
                    except ValueError: continue
                    valid+=1;concave+=int(bb[1]<0)
                    bt=-bb[0]/(2*bb[1]) if bb[1]!=0 else np.nan
                    boot.append(dict(**tag,draw=draw,b1=bb[0],b2=bb[1],turning_point=bt,concave=bool(bb[1]<0)))
                row['bootstrap_valid']=valid;row['bootstrap_concave_fraction']=concave/valid if valid else np.nan
            results.append(row)
          sel=[r for r in curves if all(r[k]==v for k,v in dict(measure=measure,welfare=welfare,spec=spec).items())]
          if sel:
            fig,ax=plt.subplots(figsize=(7,4))
            for model in ['quadratic','spline']:
                c=pd.DataFrame([r for r in sel if r['model']==model])
                if len(c):
                    ax.plot(c.corruption,c.relative_gini,label=model)
                    ax.fill_between(c.corruption,c.ci_low,c.ci_high,alpha=.15)
            ax.set(xlabel=measure+' (higher = more corruption)',ylabel='Official PIP Gini difference from reference',title=welfare+' / '+spec)
            ax.legend();fig.tight_layout();fig.savefig(out/f'{measure}_{welfare}_{spec}.png',dpi=160);plt.close(fig)
    for name,data in [('summary',results),('coefficients',coefs),('curves',curves),('bootstrap',boot),('skipped',errors)]:
        pd.DataFrame(data).to_csv(out/(name+'.csv'),index=False)
    (out/'settings.json').write_text(json.dumps(dict(seed=seed,bootstrap_draws=B,input=str(Path(panel).resolve()),
        measures=list(measures),support_quantiles=[.05,.95],spline_knot_quantiles=[.05,.35,.65,.95],
        confidence='pointwise CR1 t with country clusters; Fieller for quadratic turning point',
        controls='Country and year indicators in FE; none in between-country means.',
        interpretation='Descriptive associations; no causal identification or structural peak calibration.'),indent=2), encoding='utf-8')
    if not results: raise ValueError('No estimable specifications. Inspect skipped.csv.')
    print(pd.DataFrame(results).to_string(index=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panel');p.add_argument('--out',default='hump_results')
    p.add_argument('--bootstrap',type=int,default=499);p.add_argument('--seed',type=int,default=20261104)
    p.add_argument('--measures',nargs='+',default=['corruption'])
    a=p.parse_args();run(a.panel,a.out,a.bootstrap,a.seed,a.measures)
