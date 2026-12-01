"""Hurdle decomposition and nonresponse diagnostics for the Enterprise Survey payment-share gradient.

Uses the package's absorbed estimator (estimators.fit): cell fixed effects, equal country
weights, country-clustered CR1 inference. Usage: python hurdle_bounds.py <firm_panel_expansion dir>
"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
MOD = Path(sys.argv[1]); sys.path.insert(0, str(MOD))
from estimators import fit
from reproduce import load, coef

SEED, B = 20261125, 499
B_HURDLE = 199

def slope(data, y, fe=('cell',)):
    m, st = fit(data, y, ['log_employment'], list(fe), y)
    return m, st

def hurdle(d):
    base = d[d.share.notna()].copy()
    base['any'] = (base.share > 0).astype(float) * 100          # percentage points
    m_inc, st_inc = slope(base, 'any')
    pos = d[d.share > 0].copy()
    m_pos, st_pos = slope(pos, 'share')
    m_all, st_all = slope(base, 'share')
    w = st_all['w']; s = st_all['data'].share.to_numpy()
    p = w[s > 0].sum() / w.sum(); mu = np.average(s[s > 0], weights=w[s > 0])
    bi, bp, ba = coef(m_inc)['estimate'], coef(m_pos)['estimate'], coef(m_all)['estimate']
    return dict(incidence=dict(b=bi, se=coef(m_inc)['se'], lo=coef(m_inc)['ci_low'], hi=coef(m_inc)['ci_high'], n=m_inc['n'], countries=m_inc['countries']),
                intensity=dict(b=bp, se=coef(m_pos)['se'], lo=coef(m_pos)['ci_low'], hi=coef(m_pos)['ci_high'], n=m_pos['n'], countries=m_pos['countries']),
                total=dict(b=ba, n=m_all['n']), p_positive=p, mean_positive=mu,
                incidence_part=mu * bi / 100, intensity_part=p * bp, sum_parts=mu * bi / 100 + p * bp)

def lee_country(g):
    """Lee (2009) bounds on E[share|large]-E[share|small] within one country."""
    out = {}
    grp = {k: g[g.large == k] for k in (0, 1)}
    q = {k: grp[k].share.notna().mean() for k in (0, 1)}
    obs = {k: grp[k].share.dropna().to_numpy() for k in (0, 1)}
    if min(len(obs[0]), len(obs[1])) < 30: return None
    diff = obs[1].mean() - obs[0].mean()
    hi_k = 1 if q[1] >= q[0] else 0                 # group with higher response rate is trimmed
    trim = 1 - q[1 - hi_k] / q[hi_k]
    x = np.sort(obs[hi_k]); n = len(x); k = int(np.floor(trim * n))
    lower_mean, upper_mean = x[:n - k].mean(), x[k:].mean()
    other = obs[1 - hi_k].mean()
    if hi_k == 1: lb, ub = lower_mean - other, upper_mean - other
    else:         lb, ub = other - upper_mean, other - lower_mean
    return dict(q_small=q[0], q_large=q[1], trim=trim, observed=diff, lower=lb, upper=ub)

def lee(d):
    rows = {c: lee_country(g) for c, g in d.groupby('country')}
    rows = {c: r for c, r in rows.items() if r is not None}
    df = pd.DataFrame(rows).T.astype(float)
    return df, df[['observed', 'lower', 'upper', 'trim', 'q_small', 'q_large']].mean()

if __name__ == '__main__':
    d = load()
    d = d[d.log_employment.notna()].copy()
    d['large'] = (d['rank'] > 0).astype(int)
    res = {}
    # 1. Hurdle decomposition
    res['hurdle'] = hurdle(d)
    print(json.dumps(res['hurdle'], indent=1), flush=True)
    # 2. Response-route and item nonresponse gradients (pp per log point of employment)
    r = d.copy()
    r['share_reported'] = r.share.notna().astype(float) * 100
    r['amount_reported'] = r.amount.notna().astype(float) * 100
    r['neither'] = (r.share.isna() & r.amount.isna()).astype(float) * 100
    res['response'] = {}
    for y in ['share_reported', 'amount_reported', 'neither']:
        m, st = slope(r, y)
        c = coef(m)
        res['response'][y] = dict(mean=float(np.average(st['data'][y], weights=st['w'])), b=c['estimate'], se=c['se'], lo=c['ci_low'], hi=c['ci_high'], n=m['n'], countries=m['countries'])
    print(json.dumps(res['response'], indent=1), flush=True)
    # 3. Lee bounds, larger (above within-cell median employment) vs smaller establishments
    df, avg = lee(d)
    res['lee'] = dict(countries=len(df), **{k: float(v) for k, v in avg.items()})
    rng = np.random.default_rng(SEED); cs = df.index.to_numpy(); draws = []
    for _ in range(B):
        s = rng.choice(cs, len(cs)); draws.append(df.loc[s, ['observed', 'lower', 'upper']].mean().to_numpy())
    draws = np.array(draws)
    res['lee']['ci'] = dict(observed=np.percentile(draws[:, 0], [2.5, 97.5]).tolist(),
                            lower_2p5=float(np.percentile(draws[:, 1], 2.5)), upper_97p5=float(np.percentile(draws[:, 2], 97.5)),
                            lower_95_one_sided=float(np.percentile(draws[:, 1], 5)), upper_95_one_sided=float(np.percentile(draws[:, 2], 95)))
    res['lee']['countries_large_responds_more'] = int((df.q_large > df.q_small).sum())
    print(json.dumps(res['lee'], indent=1))
    # 4. Bootstrap for the hurdle components (country resampling, B draws)
    rng = np.random.default_rng(SEED + 1); countries = d.country.unique(); comps = []
    idx = {c: np.flatnonzero(d.country.to_numpy() == c) for c in countries}
    for b in range(B_HURDLE):
        pick = rng.choice(countries, len(countries))
        parts = []
        for j, c in enumerate(pick):
            g = d.iloc[idx[c]].copy(); g['country'] = f'{c}#{j}'; g['cell'] = g['cell'] + f'#{j}'; parts.append(g)
        db = pd.concat(parts, ignore_index=True)
        try:
            h = hurdle(db); comps.append([h['incidence_part'], h['intensity_part'], h['total']['b']])
        except Exception as e:
            continue
        if b % 50 == 0: print('boot', b, flush=True)
    comps = np.array(comps)
    res['hurdle']['bootstrap'] = dict(draws=len(comps),
        incidence_part=np.percentile(comps[:, 0], [2.5, 97.5]).tolist(),
        intensity_part=np.percentile(comps[:, 1], [2.5, 97.5]).tolist(),
        share_of_total_incidence=np.percentile(comps[:, 0] / (comps[:, 0] + comps[:, 1]), [2.5, 50, 97.5]).tolist())
    Path('hurdle_bounds_results.json').write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res['hurdle']['bootstrap'], indent=1))
