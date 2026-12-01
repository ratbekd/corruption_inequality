"""Share of supply lost (lambda, lambda_ops), exposure-controlled loss regressions, and the
conversion of the outage-loss gap into the model's reliance measure.

Manuscript results (v20 numbering):
  Table S4 (all rows) and Section S3.1
  Table 3, rows 7-8 ("+ share of supply lost"; "Supply lost (pp), if outages")
  Section 3.3, "Exposure" paragraph (calendar-time and operating-hours shares; 26% coefficient change)
  Table 4 and the 10-versus-50-employee contrasts in Sections 3.3 and S3

Definitions (see common.build_sample): lambda = outages per month x hours per outage / 730, capped
at one (variable phi); lambda_ops uses operating hours (f2 x 52/12) instead of 730 (variable phi_ops).

Outputs (results/):
  s2_supply_lost_models.csv      Table S4 models and Table 3 rows 7-8 (with per-doubling effects)
  s2_supply_lost_descriptives.csv  lambda mean/median/p90 and loss/lambda ratio, overall and by size class
  s2_reliance_conversions.csv    Table 4 rows, the all-establishment ratio and scenario counts
  s2_contrasts.json              10-versus-50 contrasts and their inputs
  s2_design.json

Run: python s2_supply_lost_and_reliance.py [--raw PATH]
"""
import json

import numpy as np
import pandas as pd

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

LN5 = np.log(5)
# Quality scenarios of Supplementary Table S1: R_Q = |1 - delta c| / (delta c).
SCENARIOS_DELTA_C = [0.03, 0.30, 0.50, 0.90, 2.00]


def wquantile(x, w, q):
    o = np.argsort(x.values)
    cw = np.cumsum(w.values[o]) / w.sum()
    return float(x.values[o][np.searchsorted(cw, q)])


def main():
    raw = C.raw_path()
    d = C.build_sample(C.load_subset(raw), 'harmonized')
    rows = []
    fits = {}

    def add(name, y, x, data=None):
        r, ex = C.run_fit(d if data is None else data, y, x, ['region_cell'], name)
        rows.extend(r)
        fits[name] = {row.get('term'): row for row in r}

    add('loss_if_outage', 'loss_if_outage', ['log_employment'])                    # base, Table 3 row 5
    add('lambda_gradient', 'phi_pp', ['log_employment'])                           # Table S4 row 1; Table 3 row 8
    add('lambda_ops_gradient', 'phi_ops', ['log_employment'])                      # Table S4 row 2
    add('loss_log_lambda', 'loss_if_outage', ['log_employment', 'log_phi'])         # Table S4 rows 3-4; Table 3 row 7
    ops = d[d['log_phi_ops'].notna()]
    add('loss_on_lambda_ops_sample', 'loss_if_outage', ['log_employment'], ops)    # Table S4 row 5
    add('loss_log_lambda_ops', 'loss_if_outage', ['log_employment', 'log_phi_ops'])  # Table S4 rows 6-7
    add('loss_lambda_interaction', 'loss_if_outage', ['phi', 'phi_x_logemp', 'log_employment'])  # Table S4 rows 8-10
    out = C.per_doubling(pd.DataFrame(rows))
    C.save(out, 's2_supply_lost_models.csv')

    # Descriptives among establishments with outages, valid lambda and reported losses (equal country weights).
    s = d.dropna(subset=['phi', 'loss_if_outage']).copy()
    s['w'] = 1 / s.groupby('economy')['economy'].transform('size')
    s['size_class'] = pd.cut(s['l1'], [0, 19, 99, np.inf], labels=['small (<20)', 'medium (20-99)', 'large (100+)'])
    desc = []
    for lab, g in [('all', s)] + list(s.groupby('size_class', observed=True)):
        desc.append(dict(group=str(lab), n=len(g), countries=g.economy.nunique(),
                         mean_lambda=np.average(g.phi, weights=g.w), median_lambda=wquantile(g.phi, g.w, .5),
                         p90_lambda=wquantile(g.phi, g.w, .9),
                         mean_loss=np.average(g.loss_if_outage, weights=g.w),
                         loss_to_lambda=np.average(g.loss_if_outage, weights=g.w) / (100 * np.average(g.phi, weights=g.w))))
    desc = pd.DataFrame(desc)
    C.save(desc, 's2_supply_lost_descriptives.csv')

    # Exposure paragraph: coefficient change with the operating-hours control.
    b_ops0 = fits['loss_on_lambda_ops_sample']['log_employment']['estimate']
    b_ops1 = fits['loss_log_lambda_ops']['log_employment']['estimate']

    # Table 4: illustrative conversions of the 10-versus-50 loss gap (pp of sales).
    pay = C.payment_contrasts()
    b_loss = fits['loss_if_outage']['log_employment']['estimate']
    lam_bar = float(desc.loc[desc.group == 'all', 'mean_lambda'].item())
    inter = fits['loss_lambda_interaction']['phi_x_logemp']
    loss_gap = -b_loss * LN5
    conv = [
        dict(conversion='lambda set to one', reliance_pp=loss_gap, ci_low=None, ci_high=None),
        dict(conversion='loss per unit of supply lost varies by size', reliance_pp=-inter['estimate'] * LN5,
             ci_low=-inter['ci_high'] * LN5, ci_high=-inter['ci_low'] * LN5),
        dict(conversion='measured common lambda', reliance_pp=loss_gap / lam_bar, ci_low=None, ci_high=None),
    ]
    rq = [abs(1 - dc) / dc for dc in SCENARIOS_DELTA_C]
    for c in conv:
        c['ratio_to_payer_contrast'] = c['reliance_pp'] / pay['d_payers']
        c['scenarios_satisfied_of_5'] = int(sum(r < c['ratio_to_payer_contrast'] for r in rq))
    # All-establishment version of the first row (losses including zeros vs all valid payment shares).
    all_loss = [r for r in C.run_fit(d, 'loss_all', ['log_employment'], ['region_cell'], 'loss_all')[0]
                if r.get('term') == 'log_employment'][0]
    conv.append(dict(conversion='lambda set to one, all establishments', reliance_pp=-all_loss['estimate'] * LN5,
                     ci_low=-all_loss['ci_high'] * LN5, ci_high=-all_loss['ci_low'] * LN5,
                     ratio_to_payer_contrast=None,
                     ratio_to_all_contrast=(-all_loss['estimate'] * LN5) / pay['d_all']))
    conv = pd.DataFrame(conv)
    C.save(conv, 's2_reliance_conversions.csv')

    contrasts = dict(
        loss_gap_if_outage_pp=loss_gap,
        loss_gap_if_outage_ci=[-fits['loss_if_outage']['log_employment']['ci_high'] * LN5,
                               -fits['loss_if_outage']['log_employment']['ci_low'] * LN5],
        loss_gap_all_pp=-all_loss['estimate'] * LN5,
        payment_contrast_payers_pp=pay['d_payers'], payment_contrast_all_pp=pay['d_all'],
        payment_coefficients=dict(all_valid=pay['b_all'], positive_shares=pay['b_payers'],
                                  source=str(C.PAYMENT_RESULTS.relative_to(C.ROOT))),
        mean_lambda=lam_bar,
        ops_control_change=dict(without=b_ops0, with_control=b_ops1, per_doubling=[b_ops0 * np.log(2), b_ops1 * np.log(2)],
                                reduction_share=1 - b_ops1 / b_ops0),
        scenario_RQ=dict(zip([str(x) for x in SCENARIOS_DELTA_C], rq)),
    )
    (C.RESULTS / 's2_contrasts.json').write_text(json.dumps(contrasts, indent=1), encoding='utf-8')
    print('wrote results/s2_contrasts.json')
    C.write_design('s2_design.json', source=C.RAW_NAME, sample='harmonized surveys',
                   cells='country x location x broad sector x wave',
                   note='Conversions are illustrative and rely on unverified assumptions; they are not bounds.')
    with pd.option_context('display.width', 200, 'display.max_columns', 20):
        print(out[['model', 'term', 'estimate', 'se', 'ci_low', 'ci_high', 'weighted_mean', 'n', 'countries']].round(4).to_string())
        print(desc.round(4).to_string())
        print(conv.round(3).to_string())
    print(json.dumps(contrasts, indent=1))


if __name__ == '__main__':
    main()
