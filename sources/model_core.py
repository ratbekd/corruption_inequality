"""Finite-type corrupt-service model with Nash bargaining and a redress outside option.
All experiments are illustrations, not fitted empirical estimates.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from dataclasses import dataclass,replace
import numpy as np

@dataclass(frozen=True)
class Parameters:
    alpha:float=.35
    beta:float=.6
    Q0:float=1.
    delta:float=0.
    processing:float=.6
    chi:float=1.
    psi:float=.2
    omega:float=.5  # Producer's Nash bargaining weight.
    fee:float=.01
    delay:float=0.
    liquidity:float=1.
    saving_K:float=.12
    saving_m:float=.0005
    depreciation_K:float=.15
    depreciation_m:float=.2
    rho_A:float=.8
    mean_log_A:float=np.log(4.)

@dataclass
class Population:
    K:np.ndarray
    m:np.ndarray
    A:np.ndarray
    eta:np.ndarray
    L:np.ndarray
    operating_cost:np.ndarray
    mass:np.ndarray
    label:np.ndarray
    def __post_init__(self):
        for name in self.__dataclass_fields__:
            setattr(self,name,np.asarray(getattr(self,name),dtype=str if name=='label' else float))
        n=len(self.K)
        assert all(len(getattr(self,k))==n for k in self.__dataclass_fields__)
        assert np.all(self.K>0) and np.all(self.A>0) and np.all(self.L>0)
        assert np.all(self.m>=0) and np.all(self.eta>0)
        assert np.all(self.mass>0) and np.isclose(self.mass.sum(),1)
    def base(self,p):return self.A*self.K**p.alpha*self.L**p.beta

def population(K,m,A,eta,L=None,cost=None,mass=None,labels=None):
    K=np.array(K,float);n=len(K)
    return Population(K,np.asarray(m),np.broadcast_to(A,(n,)).copy(),np.broadcast_to(eta,(n,)).copy(),np.ones(n) if L is None else L,np.zeros(n) if cost is None else cost,np.full(n,1/n) if mass is None else mass,np.array([str(i) for i in range(n)]) if labels is None else labels)

def quality(c,p):return p.Q0*np.exp(-p.delta*c)

def menu(pop,p,c,ell):
    """One scalar policy ell, aggregate quality indexed by c. No inference from data."""
    Q=quality(c,p);y=pop.base(p);S=y*pop.eta*Q;F=p.processing*Q*ell
    assert np.all(y-pop.operating_cost>0),'Positive baseline operating earnings required on the evaluated support.'
    eligible=p.fee<=p.liquidity*pop.m+1e-13
    appeal=eligible&((S-p.delay)*ell>p.fee+2e-13)
    loss=np.where(appeal,p.fee+p.delay*ell,S*ell)
    J=loss-F+p.psi*ell*appeal
    agreement=(J>2e-13)&(ell>0)
    raw=(1-p.omega)*loss+p.omega*(F-p.psi*ell*appeal)
    B=np.where(agreement,np.clip(raw,0,loss),0.)
    q=np.where(agreement|appeal,1.,1-ell)
    gross=y+S*q
    appeal_cost=np.where((~agreement)&appeal,p.fee+p.delay*ell,0.)
    x=gross-pop.operating_cost-B-appeal_cost
    official=np.where(agreement,B-F,-p.psi*ell*appeal)
    action=np.where(agreement,np.where(B>1e-12,'pay','free_restoration'),np.where(appeal,'contest','accept'))
    if ell==0:action[:]='honest'
    assert np.all(x>0)
    return dict(Q=Q,S=S,loss=loss,surplus=J,eligible=eligible,appeal_outside=appeal,agreement=agreement,raw_payment=raw,payment=B,q=q,revenue=gross,earnings=x,official=official,action=action)

def payoff(pop,p,c,ell):
    return float(pop.mass@menu(pop,p,c,float(ell))['official']-p.chi*ell**2)

def breakpoints(pop,p,c):
    Q=quality(c,p);S=pop.base(p)*pop.eta*Q;F=p.processing*Q
    out=[0.,1.];eligible=p.fee<=p.liquidity*pop.m+1e-13
    for s,e in zip(S,eligible):
        if e and s>p.delay:
            t=p.fee/(s-p.delay)
            if 0<t<1:out.append(t)
    # Surplus and zero-price roots after the outside option switches to appeal.
    for intercept,slope in [(p.fee,p.delay-F+p.psi),((1-p.omega)*p.fee,(1-p.omega)*p.delay+p.omega*(F-p.psi))]:
        if slope!=0:
            t=-intercept/slope
            if 0<t<1:out.append(t)
    return np.unique(out)

def affine_slope(pop,p,c,ell):
    a=menu(pop,p,c,ell);F=p.processing*quality(c,p)
    slope=np.where(a['agreement'],np.where(a['appeal_outside'],np.where(a['raw_payment']>0,(1-p.omega)*(p.delay-F)-p.omega*p.psi,-F),(1-p.omega)*(a['S']-F)),np.where(a['appeal_outside'],-p.psi,0.))
    return float(pop.mass@slope)

def best_response(pop,p,c,tol=1e-10):
    """Enumerate actual boundary values and all valid affine-minus-quadratic maxima."""
    assert p.chi>0 and 0<p.omega<1 and p.fee>=0 and p.delay>=0 and p.psi>0
    points=breakpoints(pop,p,c);cand=list(points)
    for left,right in zip(points[:-1],points[1:]):
        slope=affine_slope(pop,p,c,(left+right)/2)
        opt=slope/(2*p.chi)
        if left<opt<right:cand.append(opt)
    cand=np.unique(cand);values=np.array([payoff(pop,p,c,x) for x in cand]);v=values.max();ix=np.flatnonzero(values>=v-tol)
    return dict(policies=cand[ix],value=float(v),candidates=cand,values=values)

def equilibrium(pop,p,tol=1e-11):
    """Approximate mixed-consistent aggregate stage equilibrium; verify payoff gaps.
    No uniqueness or stationary-distribution result is asserted.
    """
    at0=best_response(pop,p,0.,tol=1e-13)
    if 0. in at0['policies']:
        return dict(c=0.,policies=np.array([0.]),weights=np.ones(1),payoff_gap=0.,consistency_error=0.,iterations=0)
    lo,hi=0.,1.;chosen=None
    for iteration in range(80):
        c=(lo+hi)/2;br=best_response(pop,p,c,tol=2e-11);a,b=br['policies'][0],br['policies'][-1]
        if a-tol<=c<=b+tol:
            if b-a>tol:
                w=np.clip((b-c)/(b-a),0,1);policies=np.array([a,b]);weights=np.array([w,1-w])
            else:policies=np.array([a]);weights=np.array([1.])
            chosen=(c,policies,weights);break
        if a>c:lo=c
        else:hi=c
    if chosen is None:
        c=(lo+hi)/2;br=best_response(pop,p,c,tol=2e-9);a,b=br['policies'][0],br['policies'][-1]
        if not a-1e-8<=c<=b+1e-8:raise RuntimeError('Aggregate consistency not resolved')
        if b-a>tol:
            w=np.clip((b-c)/(b-a),0,1);chosen=(c,np.array([a,b]),np.array([w,1-w]))
        else:chosen=(c,np.array([a]),np.ones(1))
    c,policies,weights=chosen;br=best_response(pop,p,c,tol=1e-12)
    gap=max(br['value']-payoff(pop,p,c,x) for x in policies);meanerr=abs(float(weights@policies)-c)
    if gap>1e-8 or meanerr>1e-8:raise RuntimeError(f'Invalid stage solution {gap=} {meanerr=}')
    return dict(c=float(c),policies=policies,weights=weights,payoff_gap=float(max(0,gap)),consistency_error=float(meanerr),iterations=iteration+1)

def average(pop,p,eq):
    arrays=[]
    for ell,w in zip(eq['policies'],eq['weights']):arrays.append((w,menu(pop,p,eq['c'],ell)))
    keys=['payment','revenue','earnings','q'];out={k:sum(w*a[k] for w,a in arrays) for k in keys}
    for name,key in [('cash_payers','pay'),('contestants','contest'),('excluded','accept'),('free_restoration','free_restoration')]:out[name]=sum(w*float(pop.mass@(a['action']==key)) for w,a in arrays)
    return out

def moment(x,w):
    mu=float(w@x);return mu,float(w@(x-mu)**2)

def gini(x,w):
    return float(np.sum(w[:,None]*w[None,:]*np.abs(x[:,None]-x[None,:]))/(2*(w@x)))

def transition(pop,p,eq):
    """No-exit/no-entry finite simulation, default deterministic productivity kernel.
    All producer mass is retained; mixed official policies branch producer states.
    Positive savings are allocated once across K and m, not twice.
    """
    assert 0<=p.saving_K and 0<=p.saving_m and p.saving_K+p.saving_m<1
    out={name:[] for name in pop.__dataclass_fields__};oldlog=[];newlog=[];parent=[];policy=[]
    for ell,w in zip(eq['policies'],eq['weights']):
        if w<1e-12:continue
        a=menu(pop,p,eq['c'],ell);x=a['earnings'];kn=(1-p.depreciation_K)*pop.K+p.saving_K*x;mn=(1-p.depreciation_m)*pop.m+p.saving_m*x
        an=np.exp(p.mean_log_A+p.rho_A*(np.log(pop.A)-p.mean_log_A))
        vals=dict(K=kn,m=mn,A=an,eta=pop.eta,L=pop.L,operating_cost=pop.operating_cost,mass=pop.mass*w,label=pop.label)
        for name in out:out[name].append(vals[name])
        oldlog.append(np.log(a['revenue']/pop.L));parent.append(np.arange(len(pop.K)));policy.append(np.full(len(pop.K),ell))
    new=Population(**{k:np.concatenate(v) for k,v in out.items()})
    return new,np.concatenate(oldlog),np.concatenate(parent),np.concatenate(policy)
