"""Reconstruct both samples from the included Stata source extract and verify means."""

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

ROOT=Path(__file__).resolve().parents[1]
source=pd.read_stata(ROOT/'data/wbes_share_source.dta',convert_categoricals=False)
reference=pd.read_stata(ROOT/'data/wbes_share_analysis.dta',convert_categoricals=False)
expected=json.loads((ROOT/'mean_positive_share_results.json').read_text( encoding='utf-8'))
source=source.loc[source.valid_market.eq(1)].copy()
source=source.replace([np.inf,-np.inf],np.nan)
source=source.dropna(subset=['share','log_employment','year'])
source=source.loc[source.country.ne('') & source.market.ne('')].copy()
source['cell']=source.market+'|'+source.year.astype(int).astype(str)
output=[]
for name,positive_only in [('share_market',False),('positive_share_market',True)]:
    d=source.loc[source.share.gt(0)].copy() if positive_only else source.copy()
    for iteration in range(30):
        n=len(d)
        d=d.loc[d.groupby('cell').cell.transform('size').ge(5)]
        d=d.loc[d.groupby('country').country.transform('size').ge(30)]
        if len(d)==n:break
    else:raise RuntimeError('Support filtering did not converge')
    w=len(d)/d.country.nunique()/d.groupby('country').country.transform('size')
    positive=d.share.gt(0)
    ref=reference.loc[reference.positive_regression_included.eq(1)] if positive_only else reference
    assert d.cache_row.to_list()==ref.cache_row.to_list()
    np.testing.assert_allclose(w,ref['positive_regression_weight' if positive_only else 'primary_weight'],rtol=1e-13)
    result=dict(model=name,n=len(d),countries=d.country.nunique(),positive_n=int(positive.sum()),
        weighted_mean_share_pct=float(np.average(d.share,weights=w)),
        weighted_zero_fraction=float(np.average(d.share.eq(0),weights=w)),
        weighted_mean_positive_share_pct=float(np.average(d.loc[positive,'share'],weights=w.loc[positive])),
        unweighted_mean_positive_share_pct=float(d.loc[positive,'share'].mean()))
    for k,v in result.items():
        if k!='model':assert np.isclose(v,expected[name][k],rtol=1e-12,atol=1e-12),(k,v,expected[name][k])
    output.append(result)
out=ROOT/'results';out.mkdir(exist_ok=True)
pd.DataFrame(output).to_csv(out/'python_means.csv',index=False,float_format='%.15g')
(out/'python_validation.json').write_text(json.dumps(dict(
    source_rows=195047,source_format='Stata .dta',
    exact_analysis_rows_and_weights_verified=True,
    results_match_saved_expectations=True,results=output),indent=2)+'\n', encoding='utf-8')
for r in output:
    print(f"{r['model']}: N={r['n']:,}; positive N={r['positive_n']:,}; mean positive share={r['weighted_mean_positive_share_pct']:.12f}%")
print('PASS: both samples, weights and means reproduced from the included source DTA.')
