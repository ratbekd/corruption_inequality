"""Lee bounds with a common (equal-country-weighted) trimming proportion.

The country-specific bounds in hurdle_bounds.py trim each country by its own response gap,
which sampling noise inflates. This version trims every country by the pooled gap.
Usage: python lee_pooled.py <firm_panel_expansion dir>
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(sys.argv[1])))
from reproduce import load

SEED, B = 20261127, 499

def country_stats(d):
    out = {}
    for c, g in d.groupby('country'):
        s = {k: g[g.large == k].share for k in (0, 1)}
        if min(s[0].notna().sum(), s[1].notna().sum()) < 30: continue
        out[c] = dict(q0=s[0].notna().mean(), q1=s[1].notna().mean(),
                      x0=np.sort(s[0].dropna().to_numpy()), x1=np.sort(s[1].dropna().to_numpy()))
    return out

def bounds(stats, keys):
    q0 = np.mean([stats[k]['q0'] for k in keys]); q1 = np.mean([stats[k]['q1'] for k in keys])
    hi = 0 if q0 >= q1 else 1; trim = 1 - min(q0, q1) / max(q0, q1)
    obs, lo, up = [], [], []
    for k in keys:
        x0, x1 = stats[k]['x0'], stats[k]['x1']
        x = x1 if hi else x0; n = len(x); m = int(np.floor(trim * n))
        low_mean, high_mean = x[:n - m].mean(), x[m:].mean()
        obs.append(x1.mean() - x0.mean())
        if hi: lo.append(low_mean - x0.mean()); up.append(high_mean - x0.mean())
        else:  lo.append(x1.mean() - high_mean); up.append(x1.mean() - low_mean)
    return dict(trim=trim, q_small=q0, q_large=q1, observed=np.mean(obs), lower=np.mean(lo), upper=np.mean(up))

if __name__ == '__main__':
    d = load(); d = d[d.log_employment.notna()].copy(); d['large'] = (d['rank'] > 0).astype(int)
    st = country_stats(d); keys = np.array(sorted(st))
    res = bounds(st, keys); res['countries'] = len(keys)
    rng = np.random.default_rng(SEED)
    draws = np.array([[v for v in bounds(st, rng.choice(keys, len(keys))).values()] for _ in range(B)])
    names = list(res)[:6]
    res['ci'] = dict(observed=np.percentile(draws[:, names.index('observed')], [2.5, 97.5]).tolist(),
                     lower_2p5=float(np.percentile(draws[:, names.index('lower')], 2.5)),
                     upper_97p5=float(np.percentile(draws[:, names.index('upper')], 97.5)))
    Path('lee_pooled_results.json').write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))
