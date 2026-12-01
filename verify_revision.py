"""Checks for the new Lorenz result and capped monitoring best responses."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import sys,json
import numpy as np
from scipy.optimize import brentq
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P/'sources'))
from model_core import Parameters,population,menu

def monitoring_best_response(Q,y,n,base,weight,g,R):
 a=R*Q/2;kappa=1/g
 cap=max(0.,a-base)
 def utility(e):
  c=min(1.,a/(base+e))
  return np.log(y*(1+Q)-Q*n*c)-kappa*e*e/(2*weight)
 def derivative(e):
  chi=base+e;x=y*(1+Q)-Q*n*a/chi
  return Q*n*a/(chi*chi*x)-kappa*e/weight
 if derivative(cap)<=0:uncapped=cap
 else:
  upper=max(1.,cap+1.)
  while derivative(upper)>0:upper*=2
  uncapped=brentq(derivative,cap,upper,xtol=1e-14)
 candidates=[0.,uncapped];values=[utility(e) for e in candidates]
 return candidates[int(np.argmax(values))],max(values),utility,candidates

def stage(I,chi0,g):
 y=np.array([.7,1.3]);n=.5*y+.3;weights=np.sqrt([1-I,1+I]);R=.2
 def obj(c):
  Q=4*np.exp(-3*c);x=y*(1+Q)-Q*n*c;M=np.sum(weights*Q*n/x)
  chi=(chi0+np.sqrt(chi0**2+4*g*c*M))/2
  return 2*c*chi-R*Q
 if obj(1)<0:return None
 c=brentq(obj,0,1,xtol=1e-14);Q=4*np.exp(-3*c);x=y*(1+Q)-Q*n*c
 M=np.sum(weights*Q*n/x);chi=(chi0+np.sqrt(chi0**2+4*g*c*M))/2
 e=weights*g*Q*n/x*c/chi
 errors=[]
 for j in range(2):
  b,ub,u,cs=monitoring_best_response(Q,y[j],n[j],chi0+e[1-j],weights[j],g,R)
  errors.append(max(0.,ub-u(e[j])))
 return dict(c=c,e=e.tolist(),maximum_unilateral_utility_gain=max(errors),chi=chi)
results=[]
for name,ch,g in [('strong',.2,1.),('weak',.005,.01)]:
 def gap(I):
  z=stage(I,ch,g);c=z['c'];Q=4*np.exp(-3*c);a=1+Q*(1-.5*c);H=.3*a/(a-.3*c*Q)
  return H-I
 I=brentq(gap,.3,.45);eq=stage(I,ch,g);eq.update(case=name,I=I)
 # The invariant earnings-gap interval, not an arbitrary whole-domain assertion.
 from scipy.special import lambertw
 peak=(1+lambertw(4/np.e).real)/3;Q=4*np.exp(-3*peak);a=1+Q*(1-.5*peak);Hmax=.3*a/(a-.3*peak*Q)
 vals=[stage(t,ch,g) for t in np.linspace(.3,Hmax,501)]
 assert all(z is not None for z in vals)
 eq['invariant_gap_interval']=[.3,float(Hmax)]
 eq['checked_gap_points']=len(vals);eq['maximum_grid_deviation_gain']=max(z['maximum_unilateral_utility_gain'] for z in vals)
 assert eq['maximum_grid_deviation_gain']<1e-10
 display=[stage(t,ch,g) for t in np.linspace(.2,.45,501)]
 eq['displayed_phase_range']=[.2,.45];eq['maximum_phase_range_deviation_gain']=max(z['maximum_unilateral_utility_gain'] for z in display)
 assert eq['maximum_phase_range_deviation_gain']<1e-10
 results.append(eq)
# Lorenz dominance at every weighted breakpoint for monotone relative gains.
rng=np.random.default_rng(20261111);passed=0
for j in range(1000):
 x=np.sort(rng.lognormal(1,1,8));p=rng.dirichlet(np.ones(8));r=np.sort(rng.uniform(0,.7,8))[::-1]
 # Restrict gain magnitude until initial ranks are preserved.
 while np.any(np.diff(x*(1+r))<0):r*=.5
 xp=x*(1+r);old=np.cumsum(p*x)/(p@x);new=np.cumsum(p*xp)/(p@xp)
 assert np.all(new>=old-1e-12);passed+=1
par=Parameters(fee=.05,processing=1,psi=.96,liquidity=1,delta=0)
lo=population([1,1],[0,0],A=[5,10],eta=.1);hi=population([1,1],[1,0],A=[5,10],eta=.1)
a=menu(lo,par,0,.5);b=menu(hi,par,0,.5)
def gini(x):return float(np.abs(x[:,None]-x[None,:]).sum()/(2*len(x)*x.sum()))
assert np.all(b['earnings']>=a['earnings']) and gini(b['earnings'])<gini(a['earnings'])
rejected=stage(.95,.005,.01)
assert rejected['maximum_unilateral_utility_gain']>1e-6
out=dict(rejected_interior_candidate_at_gap_095=rejected,monitoring_illustrations=results,lorenz_cases_passed=passed,targeted_support_example=dict(earnings_before=a['earnings'].tolist(),earnings_after=b['earnings'].tolist(),gini_before=gini(a['earnings']),gini_after=gini(b['earnings'])),scope='Numerical checks supplement proofs; grids are not uniqueness or global stability theorems. No empirical regression rerun.')
(P/'results/revision_theory_checks.json').write_text(json.dumps(out,indent=2), encoding='utf-8');print(json.dumps(out,indent=2))
