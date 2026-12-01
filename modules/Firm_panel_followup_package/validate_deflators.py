"""Numerical invariance check; artificial common deflators are not price data."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
import analyse_panel as a
import numpy as np,json
m=a.exposure(a.panel,a.pairs);info,b=a.growth(m)
d=m.copy();codes={c:i+1 for i,c in enumerate(sorted(d.country.unique()))};j=d.country.map(codes).to_numpy()
p0=.01*j*(d.fiscal_year_0.to_numpy()-2000)**2;p1=.01*j*(d.fiscal_year.to_numpy()-2000)**2
d['g_rpw']=d.g_rpw-(p1-p0)/d.h;d['log_rpw_0']=d.log_rpw_0-p0
_,dd=a.growth(d);err=abs(dd['beta'][0]-b['beta'][0]);assert err<1e-8
x=a.dispersion_cells(m);d=m.copy();d['log_rpw_0']=d.log_rpw_0-p0;d['log_rpw']=d.log_rpw-p1;y=a.dispersion_cells(d);sd=np.max(np.abs(x[['g_sd','g_iqr']].to_numpy()-y[['g_sd','g_iqr']].to_numpy()));assert sd<1e-10
(a.R/'deflator_invariance.json').write_text(json.dumps(dict(growth_coefficient_error=float(err),balanced_dispersion_error=float(sd),note='Artificial common country/fiscal-year log deflators verify absorption only; actual firm real-growth levels are not measured.'),indent=2), encoding='utf-8')
print('Common-deflator invariance checks passed.')
