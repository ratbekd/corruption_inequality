"""Hold all official-PIP samples fixed; change corruption to 1-WGI score/100."""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import json,hashlib,shutil
import pandas as pd,numpy as np
from analyse_hump import run

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OUT=HERE/'results'
OUT.mkdir(exist_ok=True)
samples=['official_all_matched','official_nonimputed','official_comparable']
summaries=[];sources=[]
for sample in samples:
    source=HERE/'inputs'/(sample+'_panel.csv')
    if not source.exists():source=ROOT/'official_pip/results'/(sample+'_panel.csv')
    d=pd.read_csv(source)
    assert d.wgi_control_score.notna().all() and d.wgi_control_score.between(0,100).all()
    assert np.allclose(d.corruption,-d.wgi_control_estimate)
    d['corruption_negative_estimate']=d.corruption
    d['corruption']=1-d.wgi_control_score/100
    d['corruption_measure']='1 - WGI absolute Control of Corruption score / 100'
    assert d.corruption.between(0,1).all()
    d.to_csv(OUT/(sample+'_panel.csv'),index=False)
    sources.append(dict(file=source.name,sha256=hashlib.sha256(source.read_bytes()).hexdigest(),n=len(d)))
    print('START',sample,'n=',len(d),flush=True)
    run(OUT/(sample+'_panel.csv'),OUT/sample,B=499,seed=20261105)
    a=pd.read_csv(OUT/sample/'summary.csv');a.insert(0,'sample',sample);summaries.append(a)
new=pd.concat(summaries,ignore_index=True);new.to_csv(OUT/'combined_summary.csv',index=False)
previous=HERE/'inputs/previous_estimate_summary.csv'
if not previous.exists():previous=ROOT/'official_pip/results/combined_summary.csv'
old=pd.read_csv(previous)
keys=['sample','welfare','spec','model']
comp=old.merge(new,on=keys,suffixes=('_negative_estimate','_normalized_score'),validate='one_to_one')
assert comp.n_negative_estimate.eq(comp.n_normalized_score).all()
assert comp.countries_negative_estimate.eq(comp.countries_normalized_score).all()
comp.to_csv(OUT/'estimate_vs_score_comparison.csv',index=False)
(OUT/'provenance.json').write_text(json.dumps(dict(date='2026-11-05',normalization='D=1-WGI absolute CC score/100',
    score_source='WGI 2026, same supplied workbook as earlier official-PIP analysis',
    sample_rule='All three samples unchanged from official-PIP results; only corruption measure and its sample quantiles change.',
    seed=20261105,bootstrap_draws=499,sources=sources,
    note='Scores are not globally fixed affine transformations of statistical estimates across time. This is a genuine re-estimation, not coefficient relabelling.'),indent=2), encoding='utf-8')
print('COMPLETE',flush=True)
