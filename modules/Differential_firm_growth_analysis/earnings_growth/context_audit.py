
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
import pandas as pd
from analyse import panel,pairs,measure,fit,P,R
x=pd.read_csv(R/'primary_sample.csv');wgi=pd.read_csv(P.parent/'official_pip/reference_inputs/wgi_cc_2026.csv');wgi['D']=1-wgi.wgi_control_score/100;lookup=wgi.set_index(['country_code','year']).D.to_dict();codes={'India':'IND','Kenya':'KEN','Nepal':'NPL','Philippines':'PHL'}
ctx=x.groupby(['country','year_0','year']).size().rename('primary_pairs').reset_index();ctx['D_start']=[lookup.get((codes[c],int(y)),np.nan) for c,y in zip(ctx.country,ctx.year_0)];ctx['D_end']=[lookup.get((codes[c],int(y)),np.nan) for c,y in zip(ctx.country,ctx.year)];ctx['change_D']=ctx.D_end-ctx.D_start;ctx.to_csv(R/'national_WGI_context.csv',index=False)
# Design-only concentration of residualized target information; not a corrected df formula.
rows=[];regionrows=[]
d=measure(panel,pairs).query('primary_outcome_ok')
for equal,label in [(False,'primary'),(True,'equal_country')]:
 info,a=fit(d,equal_country=equal);X=a['Xw'];sw=np.sqrt(a['w']);A=sw[:,None]*X;target=A[:,0]-A[:,1:]@np.linalg.lstsq(A[:,1:],A[:,0],rcond=None)[0];values=target**2;dd=a['data'];total=values.sum()
 z=pd.DataFrame({'country':dd.country.to_numpy(),'geo':dd.geo.to_numpy(),'information':values})
 for c,g in z.groupby('country'):rows.append(dict(model=label,country=c,information_share=g.information.sum()/total))
 for geo,g in z.groupby('geo'):regionrows.append(dict(model=label,geo=geo,information_share=g.information.sum()/total))
pd.DataFrame(rows).to_csv(R/'country_information_shares.csv',index=False);rr=pd.DataFrame(regionrows);rr.to_csv(R/'region_information_shares.csv',index=False)
summary={label:float(1/(g.information_share**2).sum()) for label,g in rr.groupby('model')};(R/'information_concentration.json').write_text(json.dumps({'inverse_Herfindahl_information_clusters':summary,'note':'Descriptive design concentration index, not an inferential effective degrees-of-freedom correction'},indent=2), encoding='utf-8')
print(ctx.to_string(index=False));print(pd.DataFrame(rows).to_string(index=False));print(summary)
