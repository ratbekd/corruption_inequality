
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json
import numpy as np,pandas as pd
from scipy.stats import t,f
from estimators import fit,holm,spline,fieller
P=Path(__file__).resolve().parent

def shape(model,state,data,x,kind,knots=None):
 if state is None:return dict(status=model['status'])
 G=state['G'];b=state['b'];V=state['V'];support=np.quantile(data.bribe,[.05,.95]);lo,hi=map(float,support)
 if kind=='quadratic':grad=lambda z:np.array([1,2*z])
 else:
  def grad(z):
   h=1e-6;return ((spline([z+h],knots)-spline([z-h],knots))/(2*h))[0]
 out=dict(model=model['model'],countries=G,n=model['n'],range_low=lo,range_high=hi)
 ps=[]
 for label,z,direction in [('low',lo,1),('high',hi,-1)]:
  v=grad(z);s=float(v@b);se=float(np.sqrt(max(v@V@v,0)));ci=t.ppf(.975,G-1)*se;pv=float(t.sf(direction*s/se,G-1)) if se>0 else np.nan
  out.update({label+'_slope':s,label+'_se':se,label+'_ci_low':s-ci,label+'_ci_high':s+ci,label+'_one_sided_p':pv});ps.append(pv)
 out['hump_IUT_p']=max(ps) if G>=20 else None
 # Wald test of nonlinear terms, conditional on knots for spline.
 R=b[1:];VV=V[1:,1:]
 if np.linalg.matrix_rank(VV)==len(R):out['nonlinear_Wald_p']=float(f.sf((R@np.linalg.solve(VV,R))/len(R),len(R),G-1)) if G>=20 else None
 if kind=='quadratic':
  peak=float(-b[0]/(2*b[1])) if abs(b[1])>1e-14 else None
  out['turning_point']=peak;out['Fieller_95']=fieller(b,V,G)
  out['turning_point_type']='maximum' if b[1]<0 else 'minimum'
  out['turning_point_in_central_support']=bool(peak is not None and lo<peak<hi)
  if peak is not None:
   dd=np.array([-1/(2*b[1]),b[0]/(2*b[1]**2)]);out['turning_point_delta_se']=float(np.sqrt(max(dd@V@dd,0)))
   out['cells_left_of_turning_point']=int((data.bribe<peak).sum());out['cells_right_of_turning_point']=int((data.bribe>peak).sum());out['countries_left_of_turning_point']=int(data.loc[data.bribe<peak,'country'].nunique());out['countries_right_of_turning_point']=int(data.loc[data.bribe>peak,'country'].nunique())
 return out

def analyse():
 d=pd.read_csv(P/'cache/analytical_interviews.csv',dtype={'firm':'string'});d=d[d.valid_market].copy();d['cell']=d.market+'|'+d.year.astype(int).astype(str);d['country_wave']=d.country+'|'+d.year.astype(int).astype(str);d['firm_key']=d.country+'|'+d.firm.fillna('')
 results=[];shapes=[];objects={};used=[]
 def run(data,y,x,fe,name,min_cell=5,min_country=30):
  m,st=fit(data,y,x,fe,name,min_cell,min_country);results.append(m)
  if st is not None:
   objects[name]=st
   for c,n in m['country_counts'].items():used.append(dict(model=name,country=c,n=n))
  print(name,m['status'],m.get('n'),m.get('countries'),flush=True);return m,st
 for outcome,name in [('share','share_market'),('log_amount','native_amount_market')]:run(d,outcome,['log_employment'],['cell'],name)
 run(d[d.share>0],'share',['log_employment'],['cell'],'positive_share_market')
 run(d[d.firm.notna()],'share',['log_employment'],['firm_key','country_wave'],'share_within_firm',min_cell=2)
 g=pd.read_csv(P/'cache/adjacent_growth_pairs.csv',dtype={'firm':'string'});primary=[]
 controls=['rank','log_rpw_0','log_employment_0','log_age']
 for service in ['tax','electric']:
  z=g.copy();z['request']=z[service+'_request_0'];z['request_rank']=z.request*z['rank']
  m,st=run(z,'growth',['request','request_rank',*controls],['pair_market'],'growth_'+service)
  if m['status']=='estimated':
   for term in ['request','request_rank']:
    coef=next(x for x in m['coefficients'] if x['term']==term);primary.append((m['model'],term,coef['p']))
 allfour=[('growth_'+service,term) for service in ['tax','electric'] for term in ['request','request_rank']]
 pv={(model,term):value for model,term,value in primary}
 supplied=[pv.get(key) if pv.get(key) is not None and np.isfinite(pv.get(key)) else 1. for key in allfour]
 adj=holm(supplied);adjust={key:float(value) if pv.get(key) is not None and np.isfinite(pv.get(key)) else None for key,value in zip(allfour,adj)}
 for m in results:
  if m.get('coefficients'):
   for co in m['coefficients']:
    if (m['model'],co['term']) in adjust:co['holm_p_primary_growth']=adjust[(m['model'],co['term'])]
 z=g.copy();z['request']=z.electric_request_0;z['request_rank']=z.request*z['rank'];z['request_no_generator']=z.request*z.no_generator
 run(z,'growth',['request','request_rank','no_generator','request_no_generator',*controls],['pair_market'],'growth_electric_backup_secondary')
 level=pd.read_csv(P/'cache/dispersion_levels.csv');level['bribe2']=level.bribe**2
 for y in ['sd','iqr']:
  # Common model sample determined by the quadratic FE eligibility, then reused for spline.
  m,st=run(level,y,['bribe','bribe2'],['market_half','country_wave'],'dispersion_'+y+'_quadratic',min_cell=2,min_country=10)
  if st is None:continue
  idx=st['data'].index;common=level.loc[idx].copy();knots=np.quantile(common.bribe,[.05,.35,.65,.95])
  shapes.append(shape(m,st,common,['bribe','bribe2'],'quadratic'))
  try:
   Z=spline(common.bribe,knots);xx=[]
   for j in range(Z.shape[1]):name=f'spline{j}';common[name]=Z[:,j];xx.append(name)
   sm,ss=run(common,y,xx,['market_half','country_wave'],'dispersion_'+y+'_spline',min_cell=2,min_country=10);sm['knots']=knots.tolist()
   if ss is not None:
    sh=shape(sm,ss,common,xx,'spline',knots);sh['knots']=knots.tolist();shapes.append(sh)
  except ValueError as e:results.append(dict(model='dispersion_'+y+'_spline',status=str(e),knots=knots.tolist()))
 changes=pd.read_csv(P/'cache/dispersion_changes.csv');changes['bribe2']=changes.bribe**2
 for y in ['delta_sd','delta_iqr']:
  run(changes,y,['bribe','bribe2'],['pair_country'],'cohort_'+y+'_quadratic',min_cell=2,min_country=5)
 flat=[]
 for m in results:
  for co in m.get('coefficients',[]):flat.append(dict(model=m['model'],n=m['n'],countries=m['countries'],outcome=m['outcome'],**co))
 pd.DataFrame(flat).to_csv(P/'results/coefficients.csv',index=False)
 pd.DataFrame(used).to_csv(P/'results/country_model_support.csv',index=False)
 (P/'results/models.json').write_text(json.dumps(results,indent=2,default=lambda v:float(v))+'\n', encoding='utf-8')
 (P/'results/shape_tests.json').write_text(json.dumps(shapes,indent=2)+'\n', encoding='utf-8')
 # Store model matrices for independently reproducible validation, not source private identifiers.
 for name,st in objects.items():
  np.savez_compressed(P/'cache'/f'model_{name}.npz',X=st['X'],Y=st['Y'],w=st['w'],ids=st['ids'],b=st['b'],V=st['V'],K=st['K'],G=st['G'])
if __name__=='__main__':analyse()
