"""Fixed-design differential growth analysis with independent local exposures."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,hashlib
import numpy as np
import pandas as pd
from scipy import stats
P=Path(__file__).resolve().parent;R=P/'results';R.mkdir(exist_ok=True)

def demean(A,c,w):
 sw=np.bincount(c,weights=w);mean=np.column_stack([np.bincount(c,weights=w*A[:,j])/sw for j in range(A.shape[1])]);return A-mean[c]

def fit(d,outcome='g_surplus',quadratic=False,equal_country=False,cov=True,support=True):
 dd=d.dropna(subset=[outcome,'Z','db','db2','log_age0']).copy();dd=dd[dd.weight.gt(0)];dd=dd[dd.groupby('market').market.transform('size').ge(2)].copy()
 if not len(dd):return dict(status='no sample',N=0),None
 p=2 if quadratic else 1;Z=dd.Z.to_numpy();cols=[Z*dd.db.to_numpy()]+([Z*dd.db2.to_numpy()] if quadratic else []);names=['Z_dB']+(['Z_dB2'] if quadratic else [])
 trends=pd.get_dummies(dd.csperiod,dtype=float).to_numpy()*Z[:,None];X=np.column_stack(cols+[dd.log_age0.to_numpy(),trends]);Y=dd[outcome].to_numpy();w=dd.weight.to_numpy(float)
 if equal_country:w=w/dd.groupby('country').weight.transform('sum').to_numpy()
 codes,markets=pd.factorize(dd.market);G=dd.geo.nunique();N=len(dd);Nfirms=dd.firm.nunique();Xw=demean(X,codes,w);Yw=demean(Y[:,None],codes,w)[:,0];A=np.sqrt(w)[:,None]*Xw;AY=np.sqrt(w)*Yw;rankW=np.linalg.matrix_rank(A);rank=rankW+len(markets);rn=np.linalg.matrix_rank(A[:,p:]);info=dict(status='estimated',N=N,firms=Nfirms,regions=G,markets=len(markets),rank=int(rank),countries=dd.country.nunique())
 if rn+p!=rankW or N-rank<10 or (support and (N<200 or G<20)):
  info['status']='insufficient support or target not identified';return info,None
 pinv=np.linalg.pinv(A);beta=pinv@AY;res=AY-A@beta;V=None
 if cov:
  V=np.zeros((p,p))
  for geo,ix in dd.groupby('geo',sort=False).indices.items():
   score=pinv[:p,ix]@res[ix];V+=np.outer(score,score)
  V*=G/(G-1)*(N-1)/(N-rank)
 return info,dict(data=dd,X=X,Xw=Xw,Y=Y,Yw=Yw,w=w,beta=beta,V=V,p=p,names=names,rank=rank)

panel=pd.read_csv(P/'panel_input.csv');pairs=pd.read_csv(P/'pair_input.csv');cc,lev=pd.factorize(panel.cell);panel['cellid']=cc;lookup={s:i for i,s in enumerate(lev)};pairs['exp0']=2*pairs.cell_0.map(lookup)+(1-pairs.half);pairs['exp1']=2*pairs.cell.map(lookup)+(1-pairs.half);pairs.exp0=pairs.exp0.astype(int);pairs.exp1=pairs.exp1.astype(int);K=len(lev)*2

def measure(block,pp,freq=None,tag='',minimum=10):
 freq=np.ones(len(block)) if freq is None else np.asarray(freq);key=2*block.cellid.to_numpy()+block.half.to_numpy();q=block.tax_req.to_numpy();valid=np.isfinite(q);cnt=np.bincount(key[valid],weights=freq[valid],minlength=K);tot=np.bincount(key[valid],weights=freq[valid]*q[valid],minlength=K);mean=np.divide(tot,cnt,out=np.full(K,np.nan),where=cnt>0)
 a=pp.exp0.to_numpy();b=pp.exp1.to_numpy();out=pp.copy();out['N0']=cnt[a];out['N1']=cnt[b];out['B0']=mean[a];out['B1']=mean[b]
 if 'weight' not in out:out['weight']=1.
 out=out[(out.N0>=minimum)&(out.N1>=minimum)&out.weight.gt(0)].copy();out['db']=(out.B1-out.B0)/out.h;out['db2']=(out.B1**2-out.B0**2)/out.h;out['Bmid']=(out.B0+out.B1)/2
 if tag:out['geo']=out.geo+tag;out['market']=out.market+tag
 return out


def main():
 measured=measure(panel,pairs);measured.to_csv(R/'exposure_matched_pairs.csv',index=False);main_sample=measured[measured.primary_outcome_ok].copy();specs=[('partial_surplus_linear',main_sample,'g_surplus',False,False),('partial_surplus_quadratic',main_sample,'g_surplus',True,False),('sales_same_sample_linear',main_sample,'g_sales',False,False),('sales_all_sectors_linear',measured,'g_sales',False,False),('partial_surplus_equal_country_linear',main_sample,'g_surplus',False,True)]
 survey=main_sample.copy();survey['g_surplus']=survey.g_surplus*survey.h/survey.h_survey;survey['db']=(survey.B1-survey.B0)/survey.h_survey;survey['db2']=(survey.B1**2-survey.B0**2)/survey.h_survey
 specs += [('partial_surplus_survey_gap_linear',survey,'g_surplus',False,False),('sales_later_intervals_linear',measured[measured.initial_wave<measured.year_0],'g_sales',False,False),('partial_surplus_min_tax5_linear',measure(panel,pairs,minimum=5).query('primary_outcome_ok'),'g_surplus',False,False)]
 models=[];coeff=[];slope=[];primary=None;quad=None
 for name,dd,y,q,equal in specs:
  info,ans=fit(dd,y,q,equal);info['model']=name;models.append(info)
  if ans:
   G=info['regions'];crit=stats.t.ppf(.975,G-1)
   for j,term in enumerate(ans['names']):
    b=ans['beta'][j];se=np.sqrt(ans['V'][j,j]);coeff.append(dict(model=name,term=term,estimate=b,se=se,lo=b-crit*se,hi=b+crit*se,p=2*stats.t.sf(abs(b/se),G-1)))
   np.savez_compressed(R/(name+'.npz'),beta=ans['beta'],V=ans['V'])
   if name=='partial_surplus_linear':primary=ans;ans['data'].to_csv(R/'primary_sample.csv',index=False)
   if name=='partial_surplus_quadratic':
    quad=ans;grid=ans['data'][['market','Bmid']].drop_duplicates().Bmid.quantile([.1,.9]).to_numpy()
    for label,bmid in zip(['lower','upper'],grid):
     L=np.array([1,2*bmid]);b=L@ans['beta'][:2];se=np.sqrt(L@ans['V']@L);slope.append(dict(endpoint=label,Bmid=bmid,estimate=b,se=se,lo=b-crit*se,hi=b+crit*se))
  print(name,info, [r for r in coeff if r['model']==name],flush=True)
 pd.DataFrame(models).to_csv(R/'model_support.csv',index=False);pd.DataFrame(coeff).to_csv(R/'coefficients.csv',index=False);pd.DataFrame(slope).to_csv(R/'quadratic_rank_gap_slopes.csv',index=False)
 if primary is None:raise RuntimeError('Primary sample failed stated support rules; retain audit and do not claim fitted mechanism')
 pp=primary['data'];audit=dict(panel_rows=len(panel),observed_consecutive_pairs_before_same_market_date_filters=int(panel.groupby('firm').size().sub(1).clip(lower=0).sum()),eligible_pre_exposure_pairs=len(pairs),exposure_matched_pairs=len(measured),primary_pairs=len(pp),primary_firms=pp.firm.nunique(),primary_regions=pp.geo.nunique(),primary_markets=pp.market.nunique(),primary_country_counts=pp.country.value_counts().to_dict(),median_fiscal_gap=float(pp.h.median()),min_fiscal_gap=float(pp.h.min()),max_fiscal_gap=float(pp.h.max()),india_share=float(pp.country.eq('India').mean()),primary_rank_min=float(pp.R0.min()),primary_rank_max=float(pp.R0.max()),source_region_mover_firms=int(panel.groupby('firm').geo.nunique().gt(1).sum()))
 (R/'sample_audit.json').write_text(json.dumps(audit,indent=2), encoding='utf-8');pp.groupby(['country','year_0','year']).agg(pairs=('firm','size'),firms=('firm','nunique'),regions=('geo','nunique'),median_fiscal_gap=('h','median'),median_start_B=('B0','median'),median_end_B=('B1','median')).reset_index().to_csv(R/'interval_support.csv',index=False)
 # Independent full-dummy OLS and clustered covariance on the actual primary sample.
 X=primary['X'];Y=primary['Y'];D=pd.get_dummies(pp.market,dtype=float).to_numpy();full=np.column_stack([X,D]);pinv=np.linalg.pinv(full);bf=pinv@Y;rr=Y-full@bf;vr=0.
 for geo,ix in pp.groupby('geo',sort=False).indices.items():vr+=(pinv[0,ix]@rr[ix])**2
 rank=np.linalg.matrix_rank(full);G=pp.geo.nunique();vr*=G/(G-1)*(len(pp)-1)/(len(pp)-rank);checks={'full_dummy_beta_error':float(abs(bf[0]-primary['beta'][0])),'full_dummy_cov_error':float(abs(vr-primary['V'][0,0])),'full_rank':int(rank),'absorbed_rank':int(primary['rank'])};assert checks['full_dummy_beta_error']<1e-8 and checks['full_dummy_cov_error']<1e-8 and rank==primary['rank'];(R/'validation.json').write_text(json.dumps(checks,indent=2), encoding='utf-8')
 # Pre-compute region blocks. Bootstrap preserves whole firm histories within each block.
 blocks={}
 for geo,block in panel.groupby('geo',sort=False):
  block=block.reset_index(drop=True);ids,levels=pd.factorize(block.firm);sub=pairs[pairs.geo.eq(geo)].copy();mapping={a:i for i,a in enumerate(levels)};sub['fid']=sub.firm.map(mapping);assert sub.fid.notna().all();blocks[geo]=(block,ids,levels,sub)
 groups={c:z.geo.unique() for c,z in panel.groupby('country')};rng=np.random.default_rng(20261105);draws=[]
 for draw in range(499):
  parts=[];copy=0
  for country,geos in groups.items():
   for geo in rng.choice(geos,len(geos),replace=True):
    block,ids,levels,sub=blocks[geo];freq=rng.multinomial(len(levels),np.full(len(levels),1/len(levels)));ss=sub.copy();ss['weight']=freq[ss.fid.astype(int).to_numpy()];out=measure(block,ss,freq[ids],tag=f'|copy{copy}');copy+=1
    if len(out):parts.append(out[out.primary_outcome_ok])
  data=pd.concat(parts,ignore_index=True);record={'draw':draw+1}
  for label,q in [('linear',False),('quadratic',True)]:
   info,ans=fit(data,quadratic=q,cov=False,support=False);record[label+'_theta1']=ans['beta'][0] if ans else np.nan;record[label+'_N']=info['N']
   if q:record['quadratic_theta2']=ans['beta'][1] if ans else np.nan
  draws.append(record)
  if (draw+1)%50==0:print('Bootstrap',draw+1,flush=True)
 boot=pd.DataFrame(draws);boot.to_csv(R/'bootstrap_draws.csv',index=False);bs={'requested':499,'seed':20261105,'linear_successful':int(boot.linear_theta1.notna().sum()),'quadratic_successful':int(boot.quadratic_theta1.notna().sum()),'linear_95':boot.linear_theta1.quantile([.025,.975]).tolist(),'quadratic_theta1_95':boot.quadratic_theta1.quantile([.025,.975]).tolist(),'quadratic_theta2_95':boot.quadratic_theta2.quantile([.025,.975]).tolist()}
 if quad is not None:
  bs['quadratic_slopes']=[]
  for row in slope:
   ss=boot.quadratic_theta1+2*row['Bmid']*boot.quadratic_theta2;bs['quadratic_slopes'].append({'endpoint':row['endpoint'],'Bmid':row['Bmid'],'percentile_95':ss.quantile([.025,.975]).tolist()})
 (R/'bootstrap_summary.json').write_text(json.dumps(bs,indent=2), encoding='utf-8');print(bs)

if __name__=='__main__':main()
