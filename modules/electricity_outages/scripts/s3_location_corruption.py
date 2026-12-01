"""Location-level corruption, electricity service and the small-firm loss gradient.

Manuscript results (v17/v18 numbering):
  Table S5 (Panels A and B, with the Holm-adjusted p-values in its note) and Section S3.2
  The one-sentence summary of these results in Section 3.4

Corruption is measured by location (country x location a3ax x wave) from respondents in the
other broad sector of the same location, so each measure is constant within a regression cell
and never includes the establishment's own cell; at least five such respondents are required.
Measures (standardized across establishments in the analysis sample):
  corr_elec  share of electrical-connection applicants (c3 = 1) asked for an informal payment (c5)
  corr_pay   mean informal payment share of sales (j7a)
  corr_obst  mean rating of corruption as an obstacle (j30f, 0-4)
Panel A: outcome on corruption and log employment with country x sector x wave effects.
Panel B: outage losses on log employment and corruption x log employment with the paper's cells,
which absorb the corruption main effect.

Outputs (results/):
  s3_location_corruption_models.csv     all coefficients (Panels A and B)
  s3_location_corruption_holm.csv       Panel B interactions with unadjusted and Holm-adjusted p-values
  s3_location_corruption_measures.csv   distribution of the unstandardized measures
  s3_design.json

Run: python s3_location_corruption.py [--raw PATH]
"""
import numpy as np
import pandas as pd

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

MIN_OTHERS = 5
MEASURES = ['corr_elec', 'corr_pay', 'corr_obst']


def add_measures(d):
    d['loc'] = d['economy'] + '|' + d['a3ax'].astype(str) + '|' + d['wave'].astype(int).astype(str)
    d['cw_sector'] = d['economy'] + '|' + d['sector_MS'].astype(str) + '|' + d['wave'].astype(int).astype(str)
    c3, c5 = C.clean(d['c3']), C.clean(d['c5'])
    d['elec_bribe'] = np.where(c3 == 1, np.where(c5 == 1, 1., np.where(c5 == 2, 0., np.nan)), np.nan)
    d['pay_share'] = C.clean(d['j7a'], 0, 100)
    d['obstacle'] = C.clean(d['j30f'], 0, 4)

    def other_cell_mean(col):
        x = d[col]
        loc_s = x.groupby(d['loc']).transform('sum')
        loc_n = x.notna().groupby(d['loc']).transform('sum')
        cell_s = x.groupby(d['region_cell']).transform('sum')
        cell_n = x.notna().groupby(d['region_cell']).transform('sum')
        others = loc_n - cell_n
        return ((loc_s - cell_s) / others).where(others >= MIN_OTHERS)

    for name, col in [('corr_elec', 'elec_bribe'), ('corr_pay', 'pay_share'), ('corr_obst', 'obstacle')]:
        raw = other_cell_mean(col)
        d[name + '_raw'] = raw
        d[name] = (raw - raw.mean()) / raw.std()
        d[name + '_x_logemp'] = d[name] * d['log_employment']
    return d


def main():
    raw = C.raw_path()
    d = add_measures(C.build_sample(C.load_subset(raw), 'harmonized'))
    rows = []
    for m in MEASURES:
        for y in ['outage_any', 'outages_month', 'phi_pp', 'loss_all']:
            r, _ = C.run_fit(d, y, [m, 'log_employment'], ['cw_sector'], f'A:{y}~{m}', dict(panel='A', measure=m))
            rows.extend(r)
        for y in ['loss_all', 'loss_if_outage']:
            r, _ = C.run_fit(d, y, ['log_employment', m + '_x_logemp'], ['region_cell'], f'B:{y}~{m}x',
                             dict(panel='B', measure=m))
            rows.extend(r)
    out = pd.DataFrame(rows)
    C.save(out, 's3_location_corruption_models.csv')

    inter = out[(out.panel == 'B') & out.term.str.endswith('_x_logemp')].copy()
    inter['holm_primary_family'] = np.nan
    prim = inter.outcome == 'loss_if_outage'          # primary family: losses among establishments with outages
    inter.loc[prim, 'holm_primary_family'] = C.holm(inter.loc[prim, 'p'])
    inter['holm_all_six'] = C.holm(inter['p'])
    gl = out[(out.panel == 'B') & (out.term == 'log_employment')][['model', 'estimate']].rename(
        columns={'estimate': 'log_employment_gradient'})
    inter = inter.merge(gl, on='model', how='left')
    inter['steepening_share'] = inter['estimate'] / inter['log_employment_gradient']
    C.save(inter[['measure', 'outcome', 'estimate', 'se', 'p', 'holm_primary_family', 'holm_all_six',
                  'log_employment_gradient', 'steepening_share', 'n', 'countries']], 's3_location_corruption_holm.csv')

    desc = pd.DataFrame({m: d[m + '_raw'].describe() for m in MEASURES}).T.reset_index().rename(columns={'index': 'measure'})
    C.save(desc, 's3_location_corruption_measures.csv')
    C.write_design('s3_design.json', source=C.RAW_NAME, sample='harmonized surveys',
                   measure_level='country x location (a3ax) x wave, other broad sector only, >= 5 respondents',
                   panel_A_effects='country x broad sector x wave', panel_B_effects='country x location x sector x wave',
                   holm='primary family = three interactions for losses among establishments with outages; '
                        'secondary = all six interactions')
    with pd.option_context('display.width', 220, 'display.max_columns', 20):
        print(out[['panel', 'model', 'term', 'estimate', 'se', 'p', 'n', 'countries']].round(4).to_string())
        print(inter[['measure', 'outcome', 'estimate', 'p', 'holm_primary_family', 'holm_all_six', 'steepening_share']].round(4).to_string())


if __name__ == '__main__':
    main()
