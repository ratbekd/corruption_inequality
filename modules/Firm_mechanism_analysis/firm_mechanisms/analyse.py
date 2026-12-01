"""Fixed-design firm mechanism tests. No significance-based specification changes."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,warnings
import numpy as np
import pandas as pd
from scipy import stats, sparse
from scipy.sparse.linalg import lsmr
P=Path(__file__).resolve().parent;R=P/'results';R.mkdir(exist_ok=True)


def absorb(A,groups,w):
 codes=[pd.factorize(g)[0] for g in groups]
 if len(codes)==1:
  g=codes[0];sw=np.bincount(g,weights=w);means=np.column_stack([np.bincount(g,weights=w*A[:,j])/sw for j in range(A.shape[1])]);return A-means[g],1
 blocks=[sparse.csr_matrix((np.ones(len(g)),(np.arange(len(g)),g)),shape=(len(g),g.max()+1)) for g in codes]
 D=sparse.hstack(blocks,format='csr');Dw=D.multiply(np.sqrt(w)[:,None]).tocsr();out=A.copy();iterations=0
 for j in range(A.shape[1]):
  sol=lsmr(Dw,np.sqrt(w)*A[:,j],atol=1e-14,btol=1e-14,maxiter=100000);out[:,j]-=D@sol[0];iterations=max(iterations,sol[2])
  if sol[1] not in [0,1,2,4,5]:raise RuntimeError(f'Sparse FE projection failed: {sol[1]}')
 return out,iterations

def fe_rank_two(g1,g2):
 a=pd.factorize(g1)[0];b=pd.factorize(g2)[0];na=a.max()+1;nb=b.max()+1;parent=np.arange(na+nb)
 def find(x):
  while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
  return x
 for x,y in zip(a,b+na):
  rx,ry=find(x),find(y)
  if rx!=ry:parent[rx]=ry
 components=len({find(j) for j in range(na+nb)})
 return na+nb-components

def firm_fit(data,y,fe,weighted=False,cluster='firm'):
 d=data.dropna(subset=[y,'log_emp'] if y!='log_rpw' else [y,'tax_req']).copy();initial=len(d)
 # Drop singleton FE categories recursively. No coefficient-driven exclusions.
 while True:
  valid=np.ones(len(d),bool)
  for f in fe:valid &= d.groupby(f)[f].transform('size').ge(2).to_numpy()
  if valid.all():break
  d=d.loc[valid].copy()
 if len(d)==0:return {'status':'no identifying observations','N':0},None
 x='tax_req' if y=='log_rpw' else 'log_emp';w=np.ones(len(d))
 if weighted:
  w=d.wmedian.to_numpy()/d.groupby('cy').wmedian.transform('mean').to_numpy()
 A=d[[y,x]].to_numpy(float);Aw,it=absorb(A,[d[f].to_numpy() for f in fe],w);Y,X=Aw[:,0],Aw[:,1]
 rankfe=d[fe[0]].nunique() if len(fe)==1 else fe_rank_two(d[fe[0]],d[fe[1]])
 denom=np.dot(w*X,X)
 if denom<1e-12:return {'status':'no within-FE regressor variation','N':len(d)},None
 b=np.dot(w*X,Y)/denom;res=Y-X*b;rank=rankfe+1;G=d[cluster].nunique();sc=pd.Series(w*X*res/denom).groupby(d[cluster].to_numpy()).sum().to_numpy();v=np.dot(sc,sc)*G/(G-1)*(len(d)-1)/(len(d)-rank);se=np.sqrt(v);crit=stats.t.ppf(.975,G-1)
 info=dict(status='estimated',N=len(d),initial_complete_N=initial,singleton_rows_dropped=initial-len(d),firms=d.firm.nunique(),clusters=G,cluster=cluster,rank=rank,estimate=b,se=se,lo=b-crit*se,hi=b+crit*se,p=2*stats.t.sf(abs(b/se),G-1),projection_iterations=it,weighted=weighted,regressor=x,within_x_variance=float(np.var(X)),positive_y=int(d[y].gt(0).sum()))
 return info,(d,Y,X,w,res,v)


def qtile(x,w,p):
 idx=np.argsort(x);x=x[idx];w=w[idx];return np.interp(p,np.cumsum(w)/w.sum(),x)


def cell_moments(df,min_tax=10,metric='sd',weighted=False,frequencies=None,tag=''):
 # The split is fixed at firm level, including repeated waves.
 f=np.ones(len(df)) if frequencies is None else np.asarray(frequencies)
 rows=[]
 for key,ix in df.groupby('cell',sort=False).indices.items():
  g=df.iloc[ix];freq=f[ix];base=g.iloc[0]
  for half in [0,1]:
   oy=g.log_rpw.notna().to_numpy()&g.half.eq(half).to_numpy()&(freq>0);ex=g.tax_req.notna().to_numpy()&g.half.ne(half).to_numpy()&(freq>0)
   no=freq[oy].sum();ne=freq[ex].sum()
   if no<20 or ne<min_tax:continue
   weights=g.wmedian.to_numpy() if weighted else np.ones(len(g));wo=weights[oy]*freq[oy];we=weights[ex]*freq[ex]
   yy=g.log_rpw.to_numpy()[oy];xx=g.tax_req.to_numpy()[ex];mean=np.average(yy,weights=wo)
   if metric=='iqr':spread=np.diff(qtile(yy,wo,np.array([.25,.75])))[0]
   else:
    # Unweighted uses usual sample SD. Analytic weights use Kish correction.
    # For bootstrap frequency copies use sum(f*a^2), not sum((f*a)^2).
    correction=wo.sum()-(freq[oy]*weights[oy]**2).sum()/wo.sum()
    spread=np.sqrt(np.sum(wo*(yy-mean)**2)/correction)
   rows.append(dict(country=base.country,year=base.year,geo=str(base.geo)+tag,sector=base.sector,cy=base.cy,cell=str(key)+tag,half=half,N_outcome=no,N_exposed=ne,spread=spread,B=np.average(xx,weights=we),metric=metric,weighted=weighted))
 return pd.DataFrame(rows)


def dispersion_fit(cells,with_cov=True):
 if len(cells)<10:return None
 b=cells.B.to_numpy();X=np.column_stack([b,b*b,pd.get_dummies(cells[['geo','cy','sector']],drop_first=False,dtype=float).to_numpy()]);Y=cells.spread.to_numpy();rank=np.linalg.matrix_rank(X);pinv=np.linalg.pinv(X);beta=pinv@Y;res=Y-X@beta
 if np.linalg.matrix_rank(X[:,2:])+2!=rank:return None
 ans=dict(N=len(cells),unique_cells=cells.cell.nunique(),countries=cells.country.nunique(),clusters=cells.geo.nunique(),rank=rank,beta=beta[:2])
 if with_cov:
  G=cells.geo.nunique();V=np.zeros((2,2))
  for geo,ix in cells.groupby('geo').indices.items():
   v=pinv[:2,ix]@res[ix];V+=np.outer(v,v)
  V*=G/(G-1)*(len(cells)-1)/(len(cells)-rank);ans['V']=V
 return ans


def fieller(beta,V,crit):
 # Root -b1/(2*b2); invert derivative=0 with fixed t critical.
 a=4*(beta[1]**2-crit**2*V[1,1]);bb=4*(beta[0]*beta[1]-crit**2*V[0,1]);c=beta[0]**2-crit**2*V[0,0]
 disc=bb*bb-4*a*c
 if abs(a)<1e-12:
  if abs(bb)<1e-12:return 'all real values' if c<=0 else 'empty set'
  root=-c/bb;return f'(-inf, {root:.6g}]' if bb>0 else f'[{root:.6g}, inf)'
 if disc<0:return 'all real values' if a<0 else 'empty set'
 roots=sorted([(-bb-np.sqrt(disc))/(2*a),(-bb+np.sqrt(disc))/(2*a)])
 return f'[{roots[0]:.6g}, {roots[1]:.6g}]' if a>0 else f'(-inf, {roots[0]:.6g}] union [{roots[1]:.6g}, inf)'


def summarize_disp(name,cells,ans):
 if ans is None:return dict(model=name,status='not identified'),[]
 beta=ans['beta'];V=ans['V'];G=ans['clusters'];crit=stats.t.ppf(.975,G-1);lo,hi=np.quantile(cells.B,[.1,.9]);sl=[]
 for end,x in [('lower',lo),('upper',hi)]:
  L=np.array([1,2*x]);est=L@beta;se=np.sqrt(L@V@L);sl.append(dict(model=name,endpoint=end,B=x,estimate=est,se=se,lo=est-crit*se,hi=est+crit*se,p_positive=stats.t.sf(est/se,G-1),p_negative=stats.t.cdf(est/se,G-1)))
 root=-beta[0]/(2*beta[1]);kind='maximum' if beta[1]<0 else 'minimum'
 r={k:v for k,v in ans.items() if k not in ['beta','V']};r.update(model=name,status='estimated',b1=beta[0],b2=beta[1],se_b1=np.sqrt(V[0,0]),se_b2=np.sqrt(V[1,1]),p_b1=2*stats.t.sf(abs(beta[0]/np.sqrt(V[0,0])),G-1),p_b2=2*stats.t.sf(abs(beta[1]/np.sqrt(V[1,1])),G-1),B10=lo,B90=hi,hump_IUT_p=max(sl[0]['p_positive'],sl[1]['p_negative']),stationary_point=root,kind=kind,within_central_range=bool(lo<root<hi),fieller_95=fieller(beta,V,crit),N_directions_left=int((cells.B<root).sum()),N_directions_right=int((cells.B>root).sum()),unique_cells_left=cells.loc[cells.B<root,'cell'].nunique(),unique_cells_right=cells.loc[cells.B>root,'cell'].nunique())
 return r,sl


def bootstrap(d,B=499,seed=20261105):
 # Region resampling is stratified by country; firm histories are resampled in each region block.
 rng=np.random.default_rng(seed);regions={c:g.geo.unique().tolist() for c,g in d.groupby('country')};blocks={geo:g.reset_index(drop=True) for geo,g in d.groupby('geo')};draws=[]
 for j in range(B):
  pieces=[];ncopy=0
  for country,geos in regions.items():
   for geo in rng.choice(geos,len(geos),replace=True):
    g=blocks[geo];ids,lev=pd.factorize(g.firm);nf=len(lev);freq=rng.multinomial(nf,np.full(nf,1/nf));cells=cell_moments(g,frequencies=freq[ids],tag=f'_copy{ncopy}');ncopy+=1
    if len(cells):pieces.append(cells)
  cs=pd.concat(pieces,ignore_index=True);ans=dispersion_fit(cs,False)
  draws.append(dict(draw=j+1,b1=ans['beta'][0] if ans else np.nan,b2=ans['beta'][1] if ans else np.nan,N=len(cs),clusters=cs.geo.nunique()))
  if (j+1)%50==0:print('Bootstrap',j+1,flush=True)
 return pd.DataFrame(draws)


def main():
 d=pd.read_csv(P/'clean_firm_panel.csv');frows=[];verification={};audit={}
 for name,y,fe,weight,cluster in [
  ('share_cross','share',['cell'],False,'firm'),('share_cross_weighted','share',['cell'],True,'firm'),('share_panel','share',['firm','cell'],False,'firm'),('share_panel_geo_cluster','share',['firm','cell'],False,'geo'),
  ('amount_cross_positive','log_amount',['cell'],False,'firm'),('amount_panel_positive','log_amount',['firm','cell'],False,'firm'),('request_rpw_panel','log_rpw',['firm','cell'],False,'firm')]:
  info,detail=firm_fit(d,y,fe,weight,cluster);info['model']=name;frows.append(info);print(name,info.get('N'),info.get('estimate'),flush=True)
  if name=='share_cross' and detail:
   ds,Y,X,w,res,v=detail
   # Independent first-country, first-wave full dummy validation at a manageable size.
   dd=ds[(ds.country=='Kenya')&(ds.year==2007)].copy();Xfull=np.column_stack([dd.log_emp,pd.get_dummies(dd.cell,dtype=float)]);b=np.linalg.lstsq(Xfull,dd.share,rcond=None)[0];one,_=firm_fit(dd,'share',['cell']);verification['cross_beta_full_dummy_error']=float(abs(b[0]-one['estimate']));assert verification['cross_beta_full_dummy_error']<1e-8
  if name=='share_panel' and detail:
   ds,Y,X,w,res,v=detail
   for f in fe:
    err=pd.DataFrame({'y':Y,'x':X,'g':ds[f].to_numpy()}).groupby('g')[['y','x']].mean().abs().to_numpy().max();verification[f+'_projection_mean_error']=float(err);assert err<1e-8
 pd.DataFrame(frows).to_csv(R/'firm_regressions.csv',index=False)
 drows=[];srows=[]
 for name,min_tax,metric,weight in [('sd_primary',10,'sd',False),('iqr_robustness',10,'iqr',False),('sd_min_tax_5',5,'sd',False),('sd_weighted',10,'sd',True)]:
  cells=cell_moments(d,min_tax,metric,weight);cells.to_csv(R/(name+'_cells.csv'),index=False);ans=dispersion_fit(cells);row,sl=summarize_disp(name,cells,ans);drows.append(row);srows+=sl
  if ans:np.savez(R/(name+'_coefficients.npz'),beta=ans['beta'],V=ans['V'])
  print(name,row,flush=True)
 pd.DataFrame(drows).to_csv(R/'dispersion_models.csv',index=False);pd.DataFrame(srows).to_csv(R/'dispersion_slopes.csv',index=False)
 moves=d.groupby('firm').geo.nunique();audit.update(clean_rows=len(d),firms=d.firm.nunique(),regions=d.geo.nunique(),region_mover_firms=int(moves.gt(1).sum()),region_mover_rows=int(d.firm.isin(moves[moves.gt(1)].index).sum()),panel_repeat_firms=int(d.groupby('firm').year.nunique().ge(2).sum()))
 (R/'sample_audit.json').write_text(json.dumps(audit,indent=2), encoding='utf-8');(R/'validation.json').write_text(json.dumps(verification,indent=2), encoding='utf-8')
 boot=bootstrap(d);boot.to_csv(R/'bootstrap_primary.csv',index=False)
 primary=pd.read_csv(R/'dispersion_models.csv').query("model=='sd_primary'").iloc[0];lo,hi=primary.B10,primary.B90;bb=boot.dropna();summary={'requested_draws':499,'successful_draws':len(bb),'seed':20261105,'slope_lower_95':np.quantile(bb.b1+2*lo*bb.b2,[.025,.975]).tolist(),'slope_upper_95':np.quantile(bb.b1+2*hi*bb.b2,[.025,.975]).tolist(),'b1_95':np.quantile(bb.b1,[.025,.975]).tolist(),'b2_95':np.quantile(bb.b2,[.025,.975]).tolist(),'note':'Percentile intervals from two-stage region/firm bootstrap; endpoints fixed at original central range; noisy curvature means root ratios are not summarized by percentile intervals.'}
 (R/'bootstrap_summary.json').write_text(json.dumps(summary,indent=2), encoding='utf-8');print(summary)

if __name__=='__main__':main()
