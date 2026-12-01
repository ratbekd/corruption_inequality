"""Reproduce the payment-scaling estimates (v17 Table 1, Table S7, Section 3.1 moments)."""
import sys, time, json
from pathlib import Path
import numpy as np, pandas as pd
MOD = Path(sys.argv[1])          # .../expanded_analysis/firm_panel_expansion
sys.path.insert(0, str(MOD))
from estimators import fit

def load():
    d = pd.read_csv(MOD/'cache/analytical_interviews.csv', dtype={'firm': 'string'})
    d = d[d.valid_market].copy()
    d['cell'] = d.market + '|' + d.year.astype(int).astype(str)
    d['country_wave'] = d.country + '|' + d.year.astype(int).astype(str)
    d['firm_key'] = d.country + '|' + d.firm.fillna('')
    return d

def coef(m, term='log_employment'):
    c = next(x for x in m['coefficients'] if x['term'] == term)
    return c

if __name__ == '__main__':
    d = load()
    out = {}
    specs = [('share_market', d, 'share', ['cell'], 5),
             ('native_amount_market', d, 'log_amount', ['cell'], 5),
             ('positive_share_market', d[d.share > 0], 'share', ['cell'], 5),
             ('share_within_firm', d[d.firm.notna()], 'share', ['firm_key', 'country_wave'], 2)]
    for name, data, y, fe, mc in specs:
        t0 = time.time()
        m, st = fit(data, y, ['log_employment'], fe, name, min_cell=mc)
        c = coef(m)
        out[name] = dict(n=m['n'], countries=m['countries'], b=c['estimate'], se=c['se'], lo=c['ci_low'], hi=c['ci_high'])
        if name == 'share_market':
            s = st['data']; w = st['w']
            out['moments'] = dict(mean_share=float(np.average(s.share, weights=w)),
                                  zero_weight=float(w[s.share.to_numpy() == 0].sum() / w.sum()),
                                  zero_count_share=float((s.share == 0).mean()),
                                  positives=int((s.share > 0).sum()),
                                  mean_positive=float(np.average(s.share[s.share > 0], weights=w[s.share.to_numpy() > 0])))
        if name == 'positive_share_market':
            out['moments_pos'] = dict(mean=float(np.average(st['data'].share, weights=st['w'])))
        print(name, round(time.time() - t0, 1), 's', out[name], flush=True)
    print(json.dumps(out, indent=1))
    Path('reproduce_results.json').write_text(json.dumps(out, indent=1))
