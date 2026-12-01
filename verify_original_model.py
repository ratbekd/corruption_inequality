"""Numerical checks of the restored two-type analytical model; no calibration."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import numpy as np,json
from scipy.special import lambertw
P=Path(__file__).resolve().parent;rng=np.random.default_rng(20261111)
errors=[];peaks=0
for j in range(1000):
 mu=rng.uniform(.2,5);I=rng.uniform(.02,.7);v=rng.uniform(.1,3);Q0=rng.uniform(.2,8);delta=rng.uniform(.1,9);w=rng.uniform(.1,.9)
 y=mu*np.array([1-I,1+I]);f=rng.uniform(.01,.98)*v*y[0];c=rng.uniform(.01,.99)
 def objects(t):
  Q=Q0*np.exp(-delta*t);a=1+v*Q*(1-(1-w)*t);z=t*Q;phi=w*f/mu
  B=t*Q*((1-w)*v*y+w*f);Y=y*(1+v*Q);x=Y-B;H=I*a/(a-phi*z)
  return Q,a,phi,B,Y,x,H
 Q,a,phi,B,Y,x,H=objects(c)
 assert x.min()>0 and B[1]>B[0] and B[0]/Y[0]>B[1]/Y[1]
 assert H>I and H<1 and np.all(x<objects(0)[5])
 analytic=-Q*(v*y*(delta*(1-(1-w)*c)+1-w)-w*f*(delta*c-1))
 assert np.all(analytic<0)
 eps=1e-6;numeric=(objects(c+eps)[5]-objects(c-eps)[5])/(2*eps)
 assert np.max(np.abs(numeric-analytic)/(1+np.abs(analytic)))<1e-7
 hp=I*phi*Q*(1+v*Q-delta*c)/(a-phi*c*Q)**2
 nhp=(objects(c+eps)[6]-objects(c-eps)[6])/(2*eps)
 assert abs(hp-nhp)<1e-7;errors.append(abs(hp-nhp))
 peak=(1+lambertw(v*Q0/np.e).real)/delta
 assert (peak<1)==(delta>1+lambertw(v*Q0/np.e).real)
 if 0<peak<1:
  peaks+=1
  assert abs((objects(peak+eps)[6]-objects(peak-eps)[6])/(2*eps))<1e-7
result=dict(parameter_cases=1000,interior_peak_cases=peaks,all_participation_regressivity_earnings_loss_and_hump_checks_pass=True,max_gap_derivative_error=max(errors),scope='Illustrative equation checks, not empirical validation, calibration or a global monitoring-equilibrium theorem.')
(P/'results/original_model_validation.json').write_text(json.dumps(result,indent=2), encoding='utf-8');print(json.dumps(result,indent=2))
