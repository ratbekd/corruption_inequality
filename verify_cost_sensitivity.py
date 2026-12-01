"""Independent algebra and feasible-grid checks of the processing-cost sensitivity."""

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
import numpy as np
import sympy as sp

P=Path(__file__).resolve().parent
c=sp.symbols('c',real=True)
yp,yr,fp,fr,omega=sp.symbols('yp yr fp fr omega',positive=True)
a=sp.Function('a')(c); t=sp.Function('t')(c)
xp=yp*a-omega*fp*t; xr=yr*a-omega*fr*t
H=(xr-xp)/(xr+xp)
claimed=2*omega*(yr*fp-yp*fr)*(a*sp.diff(t,c)-t*sp.diff(a,c))/(xr+xp)**2
assert sp.simplify(sp.diff(H,c)-claimed)==0
Q=sp.Function('Q')(c);v,eta,Q0=sp.symbols('v eta Q0',positive=True)
b=1-(1-omega)*c
aa=1+v*Q*b; psi=Q0*(Q/Q0)**eta
gamma=1+v*Q+eta*c*sp.diff(Q,c)/Q+(eta-1)*c*v*sp.diff(Q,c)*b
assert sp.simplify(sp.diff(c*psi/aa,c)-psi*gamma/aa**2)==0
# Same primitive values across eta; the small processing coefficient satisfies
# participation even when processing costs do not decline with quality.
grid=np.linspace(0,1,10001);q=4*np.exp(-3*grid);om=.5
aa=1+q*(1-(1-om)*grid);ap=q*(-3*(1-(1-om)*grid)-(1-om))
rows=[]
for et in [0.,.5,1.]:
    ps=4*(q/4)**et;tt=grid*ps;tp=ps*(1-3*et*grid)
    f=.02;ys=np.array([.7,1.3])
    participation=ys[:,None]*q-f*ps
    x=ys[:,None]*aa-om*f*tt
    dx=ys[:,None]*ap-om*f*tp
    h=(x[1]-x[0])/(x[1]+x[0])
    hp=2*om*f*(ys[1]-ys[0])*(aa*tp-tt*ap)/(x.sum(axis=0)**2)
    assert np.all(participation>0) and np.all(x>0) and np.all(dx<0)
    assert np.all(x[1]>x[0])
    np.testing.assert_allclose(np.gradient(h,grid)[1:-1],hp[1:-1],rtol=2e-5,atol=1e-9)
    if et==0: assert np.all(hp>0)
    if et==1: assert hp[0]>0 and hp[-1]<0
    rows.append(dict(eta=et,min_participation_margin=float(participation.min()),
        all_earnings_derivatives_negative=True,H_at_zero=float(h[0]),H_at_one=float(h[-1]),
        maximum_H=float(h.max()),grid_argmax=float(grid[h.argmax()])))
result=dict(symbolic_gap_derivative_verified=True,symbolic_eta_derivative_verified=True,
    grid_points=len(grid),interpretation='Conditional earnings schedules, not equilibrium simulations.',
    parameters=dict(yP=.7,yR=1.3,v=1,Q0=4,delta=3,omega=.5,fP=.02,fR=.02),
    checks=rows)
(P/'results/cost_sensitivity_validation.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8')
print(json.dumps(result,indent=2))
