"""Reproduce Table 4 from archived microdata; compare archive and journal separately."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,numpy as np,pandas as pd
from scipy import stats
P=Path(__file__).resolve().parent;S=P/'data_audit/extracted/jpepublic';R=P/'results';R.mkdir(exist_ok=True)
d=pd.read_stata(S/'jperoaddata.dta',convert_categoricals=False)
arch=pd.read_csv(S/'tableauditmeans.out',sep='\t');records=[]
for outcome in ['lndiffeall4','lndiffeall4mainancil','lndiffeall3mat','lndiffeburuh']:
 j=arch.index[arch.varname.eq(outcome)][0]
 for fe,bcol,pcol in [(None,'diffmeans','pval'),('z7enumcode','diffmeansengfe','pvalengfee'),('auditstratnum','diffmeanskabfe','pvalkabfee')]:
  fields=[outcome,'audit','und','fpm','kecnum']+([] if fe is None else [fe]);dd=d.dropna(subset=fields).copy();N=len(dd);groups=dd.kecnum.to_numpy();G=dd.kecnum.nunique()
  A=np.column_stack([np.ones(N),dd[['audit','und','fpm']].to_numpy(float)]+([] if fe is None else [pd.get_dummies(dd[fe],drop_first=True,dtype=float).to_numpy()]))
  y=dd[outcome].to_numpy(float);rank=np.linalg.matrix_rank(A);inv=np.linalg.pinv(A);b=inv@y;u=y-A@b
  codes,lev=pd.factorize(groups);scores=np.zeros((G,A.shape[1]));np.add.at(scores,codes,(inv*u[None,:]).T)
  V=scores.T@scores*G/(G-1)*(N-1)/(N-rank);se=np.sqrt(V[1,1]);p=2*stats.t.sf(abs(b[1]/se),G-1)
  # Independent normal-equation sandwich as a numerical cross-check.
  bread=np.linalg.pinv(A.T@A);sums=np.array([A[groups==g].T@u[groups==g] for g in lev]);V2=bread@sums.T@sums@bread*G/(G-1)*(N-1)/(N-rank)
  assert np.max(np.abs(V-V2))<1e-9
  legacy_se=se*np.sqrt((N-rank)/(N-4));legacy_p=2*stats.t.sf(abs(b[1]/legacy_se),G-1)
  ab=float(arch.loc[j,bcol]);ase=-float(arch.loc[j+1,bcol]);ap=float(arch.loc[j,pcol]);lo,hi=b[1]+np.array([-1,1])*stats.t.ppf(.975,G-1)*se
  records.append(dict(outcome=outcome,fixed_effects='none' if fe is None else fe,N=N,clusters=G,design_rank=rank,audit_estimate=b[1],se=se,p=p,ci_low=lo,ci_high=hi,archived_estimate=ab,archived_se=ase,archived_p=ap,legacy_areg_se=legacy_se,legacy_areg_p=legacy_p,legacy_se_diff=legacy_se-ase,legacy_p_diff=legacy_p-ap,estimate_diff=b[1]-ab,se_diff=se-ase,p_diff=p-ap))
out=pd.DataFrame(records);assert abs(out.estimate_diff).max()<1e-6 and abs(out.legacy_se_diff).max()<1e-6 and abs(out.legacy_p_diff).max()<1e-6
out.to_csv(R/'table4_reproduction.csv',index=False)
print(out[['outcome','fixed_effects','N','audit_estimate','se','p','estimate_diff','se_diff']].to_string(index=False))
(R/'table4_checks.json').write_text(json.dumps(dict(models=len(out),max_archived_coefficient_error=float(abs(out.estimate_diff).max()),max_legacy_archived_se_error=float(abs(out.legacy_se_diff).max()),max_legacy_archived_p_error=float(abs(out.legacy_p_diff).max()),max_fullrank_archived_se_difference=float(abs(out.se_diff).max()),note='Archive targets and journal benchmarks are distinct. All covariance corrections use full design rank and subdistrict clusters; the legacy archived areg scale excludes absorbed FE in the N-k correction, reported separately for faithful reproduction; full-rank corrections are not passed off as archived inference. No new interaction fitted.'),indent=2), encoding='utf-8')
