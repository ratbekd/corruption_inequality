"""Outage, loss and generator gradients by establishment size.

Manuscript results (v20 numbering):
  Table 3, rows 1-6 (per doubling of employment, harmonized surveys)
  Table S3, Panels A (harmonized surveys) and B (all surveys from 2009)
  Section S3 "Robustness": leave-one-country-out range of the loss gradient and
  raw size-class means of losses among establishments with outages.

Outputs (results/):
  s1_outage_gradients.csv      all models, both samples (coefficient, SE, CI, per-doubling effect, mean, N)
  s1_leave_one_out.csv         loss gradient (losses if outages) dropping one country at a time
  s1_loss_by_size_class.csv    equal-country-weighted mean losses by size class
  s1_design.json               sample and estimation design

Run: python s1_outage_gradients.py [--raw PATH]
"""
import numpy as np
import pandas as pd

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

SPECS = [
    ('generator_ownership', 'generator_pp', ['log_employment']),
    ('outage_incidence', 'outage_any', ['log_employment']),
    ('outages_per_month', 'outages_month', ['log_employment']),
    ('loss_all', 'loss_all', ['log_employment']),
    ('loss_if_outage', 'loss_if_outage', ['log_employment']),
    ('loss_if_outage_frequency', 'loss_if_outage', ['log_employment', 'log1p_outages']),
    ('loss_if_outage_frequency_generator', 'loss_if_outage', ['log_employment', 'log1p_outages', 'generator']),
    ('self_generation_share', 'gen_share', ['log_employment']),
]


def main():
    raw = C.raw_path()
    sub = C.load_subset(raw)
    rows = []
    samples = {}
    for sample in ['harmonized', 'all']:
        d = C.build_sample(sub, sample)
        samples[sample] = d
        print(sample, 'surveys', d.groupby(['economy', 'wave']).ngroups, 'countries', d.economy.nunique(), flush=True)
        for name, y, x in SPECS:
            r, _ = C.run_fit(d, y, x, ['region_cell'], name, dict(sample=sample))
            rows.extend(r)
    out = pd.DataFrame(rows)
    out = C.per_doubling(out)
    C.save(out, 's1_outage_gradients.csv')

    # Leave one country out: losses among establishments with outages, harmonized surveys.
    d = samples['harmonized']
    loo = []
    for e in sorted(d.economy.unique()):
        r, _ = C.run_fit(d[d.economy != e], 'loss_if_outage', ['log_employment'], ['region_cell'],
                         'loss_if_outage_drop_' + e, dict(dropped=e))
        if r[0]['status'] == 'estimated':
            loo.append(dict(dropped=e, estimate=r[0]['estimate'], se=r[0]['se'], n=r[0]['n']))
    loo = pd.DataFrame(loo).sort_values('estimate')
    C.save(loo, 's1_leave_one_out.csv')
    print('leave-one-out range: %.4f (without %s) to %.4f (without %s)' % (
        loo.estimate.iloc[0], loo.dropped.iloc[0], loo.estimate.iloc[-1], loo.dropped.iloc[-1]))

    # Raw size-class means of losses among establishments with outages (equal country weights).
    s = d.dropna(subset=['loss_if_outage']).copy()
    s['size_class'] = pd.cut(s['l1'], [0, 19, 99, np.inf], labels=['small (<20)', 'medium (20-99)', 'large (100+)'])
    s['w'] = 1 / s.groupby('economy')['economy'].transform('size')
    desc = []
    for lab, g in s.groupby('size_class', observed=True):
        desc.append(dict(size_class=lab, mean_loss=np.average(g.loss_if_outage, weights=g.w),
                         n=len(g), countries=g.economy.nunique()))
    C.save(pd.DataFrame(desc), 's1_loss_by_size_class.csv')

    C.write_design('s1_design.json', source=C.RAW_NAME, waves='2009 onward',
                   samples={'harmonized': 'surveys matched to inputs/paper_economy_waves.csv',
                            'all': 'all surveys from 2009'},
                   cells='country x location (a3ax) x broad sector (sector_MS) x wave')
    with pd.option_context('display.width', 200, 'display.max_columns', 20):
        print(out[out.term == 'log_employment'][['sample', 'model', 'estimate', 'se', 'doubling',
                                                  'weighted_mean', 'n', 'countries']].round(4).to_string())


if __name__ == '__main__':
    main()
