"""Moments for the payment fraction and the sign of the reliance gap.

In the benchmark, B = cQ[(1-omega)v y + omega f] and Y = y(1+vQ), so d ln B / d ln Y = 1 - pi(y).
(1) Amount route: pi = 1 - elasticity of reported amounts with respect to sales.
(2) Share route: pi = -(d share / d ln Y) / mean share (the paper's normalization, with sales as scale).
(3) Reliance: generator ownership by establishment size (percentage points per log point).
Usage: python payment_fraction_reliance.py <firm_panel_expansion dir>
"""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(sys.argv[1])))
from reproduce import load, coef
from estimators import fit

def est(data, y, x, name):
    m, st = fit(data, y, [x], ['cell'], name)
    c = coef(m, x)
    mean = float(np.average(st['data'][y], weights=st['w']))
    return dict(b=c['estimate'], se=c['se'], lo=c['ci_low'], hi=c['ci_high'], n=m['n'], countries=m['countries'], mean_y=mean)

if __name__ == '__main__':
    d = load(); d['log_sales'] = np.log(d.sales)
    r = {}
    r['amount_on_sales'] = est(d, 'log_amount', 'log_sales', 'amount_on_sales')
    r['amount_on_employment'] = est(d, 'log_amount', 'log_employment', 'amount_on_employment')
    both = d[d.log_amount.notna() & d.log_sales.notna()]
    r['sales_on_employment_amount_sample'] = est(both, 'log_sales', 'log_employment', 'sales_on_emp_amount')
    r['share_on_sales'] = est(d, 'share', 'log_sales', 'share_on_sales')
    r['positive_share_on_sales'] = est(d[d.share > 0], 'share', 'log_sales', 'pos_share_on_sales')
    g = d[d.generator.notna()].copy(); g['generator_pp'] = 100 * g.generator
    r['generator_on_employment'] = est(g, 'generator_pp', 'log_employment', 'generator')
    r['pi'] = dict(amount_sales=1 - r['amount_on_sales']['b'],
                   amount_sales_ci_from_se=[1 - r['amount_on_sales']['b'] - 1.96 * r['amount_on_sales']['se'], 1 - r['amount_on_sales']['b'] + 1.96 * r['amount_on_sales']['se']],
                   amount_employment=1 - r['amount_on_employment']['b'] / r['sales_on_employment_amount_sample']['b'],
                   share_all=-r['share_on_sales']['b'] / r['share_on_sales']['mean_y'],
                   share_positive=-r['positive_share_on_sales']['b'] / r['positive_share_on_sales']['mean_y'])
    Path('payment_fraction_reliance_results.json').write_text(json.dumps(r, indent=1, default=float))
    print(json.dumps(r, indent=1, default=float))
