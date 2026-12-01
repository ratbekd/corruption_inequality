"""Check the electricity results against the reference results and the manuscript.

Two checks:
  1. Every numeric cell in each results/*.csv file matches reference_results/ (relative
     tolerance 1e-6), so a rerun reproduces the stored output.
  2. Headline values printed in the manuscript (v20 numbering) match the results to the
     precision printed.

Run after s1-s4: python verify.py
Exit code 0 when every check passes, 1 otherwise.
"""
import json
import sys

import numpy as np
import pandas as pd

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

REF = C.MODULE / 'reference_results'
FAILS = []


def check(label, got, want, dec):
    ok = abs(round(float(got), dec) - want) <= 0.5 * 10 ** (-dec) + 1e-12
    print(('PASS ' if ok else 'FAIL ') + f'{label}: {float(got):.{dec + 2}f} (manuscript {want})')
    if not ok:
        FAILS.append(label)


def compare_to_reference():
    for ref in sorted(REF.glob('*.csv')):
        new = C.RESULTS / ref.name
        if not new.exists():
            FAILS.append('missing ' + ref.name); print('FAIL missing', ref.name); continue
        a, b = pd.read_csv(new), pd.read_csv(ref)
        if a.shape != b.shape or list(a.columns) != list(b.columns):
            FAILS.append('shape ' + ref.name); print('FAIL shape', ref.name); continue
        num = b.select_dtypes('number').columns
        bad = [c for c in num if not np.allclose(a[c], b[c], rtol=1e-6, atol=1e-9, equal_nan=True)]
        oth = [c for c in b.columns if c not in num and not a[c].fillna('').astype(str).equals(b[c].fillna('').astype(str))]
        if bad or oth:
            FAILS.append('values ' + ref.name); print('FAIL values', ref.name, bad + oth)
        else:
            print('PASS reference', ref.name)


def pick(df, **kw):
    for k, v in kw.items():
        df = df[df[k] == v]
    if len(df) != 1:
        raise SystemExit(f'expected one row for {kw}, found {len(df)}')
    return df.iloc[0]


def manuscript():
    g = pd.read_csv(C.RESULTS / 's1_outage_gradients.csv')
    h = lambda m: pick(g, model=m, sample='harmonized', term='log_employment')
    a = lambda m: pick(g, model=m, sample='all', term='log_employment')
    # Table 3 and Table S3 (per doubling of employment, harmonized sample)
    check('T3 generator per doubling', h('generator_ownership').doubling, 6.5, 1)
    check('T3 losses if outage per doubling', h('loss_if_outage').doubling, -0.26, 2)
    check('S3 losses if outage, coefficient', h('loss_if_outage').estimate, -0.377, 3)
    check('S3 losses if outage, SE', h('loss_if_outage').se, 0.070, 3)
    check('S3 losses if outage, N', h('loss_if_outage').n, 55468, 0)
    check('S3 losses if outage, countries', h('loss_if_outage').countries, 117, 0)
    check('S3 + frequency', h('loss_if_outage_frequency').estimate, -0.401, 3)
    check('S3 + frequency and generator', h('loss_if_outage_frequency_generator').estimate, -0.422, 3)
    check('S3 all surveys losses if outage', a('loss_if_outage').estimate, -0.265, 3)
    loo = pd.read_csv(C.RESULTS / 's1_leave_one_out.csv')
    check('S3 leave-one-out minimum', loo.estimate.min(), -0.402, 3)
    check('S3 leave-one-out maximum', loo.estimate.max(), -0.356, 3)

    # Table S4, Section 3.3 exposure paragraph, Table 4
    m = pd.read_csv(C.RESULTS / 's2_supply_lost_models.csv')
    t = lambda mod, term='log_employment': pick(m, model=mod, term=term)
    check('S4 loss | log lambda', t('loss_log_lambda').estimate, -0.390, 3)
    check('S4 lambda_ops sample, no control', t('loss_on_lambda_ops_sample').estimate, -0.654, 3)
    check('S4 lambda_ops sample, control', t('loss_log_lambda_ops').estimate, -0.480, 3)
    ds = pd.read_csv(C.RESULTS / 's2_supply_lost_descriptives.csv')
    al = pick(ds, group='all')
    check('S3.1 mean lambda', al.mean_lambda, 0.052, 3)
    check('S3.1 median lambda', al.median_lambda, 0.008, 3)
    check('S3.1 p90 lambda', al.p90_lambda, 0.12, 2)
    check('S3.1 loss-to-lambda ratio', al.loss_to_lambda, 1.12, 2)
    cv = pd.read_csv(C.RESULTS / 's2_reliance_conversions.csv')
    c = lambda name: pick(cv, conversion=name)
    check('T4 lambda = 1', c('lambda set to one').reliance_pp, 0.607, 3)
    check('T4 lambda = 1 ratio', c('lambda set to one').ratio_to_payer_contrast, 0.75, 2)
    check('T4 interaction', c('loss per unit of supply lost varies by size').reliance_pp, 1.41, 2)
    check('T4 interaction CI low', c('loss per unit of supply lost varies by size').ci_low, -0.7, 1)
    check('T4 interaction CI high', c('loss per unit of supply lost varies by size').ci_high, 3.5, 1)
    check('T4 measured lambda', c('measured common lambda').reliance_pp, 11.7, 1)
    check('T4 measured lambda ratio', c('measured common lambda').ratio_to_payer_contrast, 14.5, 1)
    check('S1 all-establishment ratio', c('lambda set to one, all establishments').ratio_to_all_contrast, 1.46, 2)
    js = json.loads((C.RESULTS / 's2_contrasts.json').read_text())
    check('payer contrast d_s', js['payment_contrast_payers_pp'], 0.81, 2)
    check('all-establishment contrast d_s', js['payment_contrast_all_pp'], 0.13, 2)

    # Table S5 and Section S3.2
    lc = pd.read_csv(C.RESULTS / 's3_location_corruption_holm.csv')
    o = lambda meas, y='loss_if_outage': pick(lc, measure=meas, outcome=y)
    check('S5 obstacle x size, losses if outage', o('corr_obst').estimate, -0.152, 3)
    check('S5 obstacle x size, SE', o('corr_obst').se, 0.058, 3)
    check('S5 obstacle Holm p (3 measures)', o('corr_obst').holm_primary_family, 0.031, 3)
    check('S5 payment x size', o('corr_pay').estimate, -0.121, 3)
    check('S5 electricity x size', o('corr_elec').estimate, -0.045, 3)
    check('S5 obstacle x size, all losses', o('corr_obst', 'loss_all').estimate, -0.108, 3)
    check('S5 gradient, electricity model', o('corr_elec').log_employment_gradient, -0.418, 3)
    check('S5 gradient, payment model', o('corr_pay').log_employment_gradient, -0.375, 3)
    check('S5 gradient, obstacle model', o('corr_obst').log_employment_gradient, -0.359, 3)

    # Table 5, Table S6, Section 3.4
    t5 = pd.read_csv(C.RESULTS / 's4_table5.csv')
    want = {'corr_wgi': (3.08, 2.92, 3.22, 0.39), 'corr_elec': (4.10, 4.04, 3.01, 0.25),
            'corr_pay': (2.10, 1.83, 3.24, 0.47), 'corr_obst': (2.86, 2.52, 2.53, -0.38)}
    cols = ['between_no_control', 'between_log_gdp', 'between_log_gdp_all_surveys', 'within_log_gdp']
    for meas, vals in want.items():
        row = pick(t5, measure=meas)
        for col, v in zip(cols, vals):
            check(f'T5 {meas} {col}', row[col], v, 2)
    check('T5 largest p (between, log GDP)', t5.between_log_gdp_p.max(), 0.009, 3)
    hs = pd.read_csv(C.RESULTS / 's4_holm_supply_lost.csv')
    check('T5 largest Holm p', hs.holm.max(), 0.011, 3)
    nm = pd.read_csv(C.RESULTS / 's4_national_models.csv')
    w = pick(nm, sample='harmonized', design='between', control='log_gdp', measure='corr_wgi', outcome='phi_pp')
    check('T5 establishments', w.n, 61732, 0)
    check('T5 countries', w.countries, 113, 0)
    check('T5 country-waves', w.country_waves, 248, 0)
    check('T5 mean', w.weighted_mean, 5.4, 1)
    check('T5 all-surveys countries',
          pick(nm, sample='all', design='between', control='log_gdp', measure='corr_wgi', outcome='phi_pp').countries, 145, 0)
    check('T5 multi-wave countries',
          pick(nm, sample='harmonized', design='within', control='log_gdp', measure='corr_wgi', outcome='phi_pp').countries_multiwave, 91, 0)
    sd = pd.read_csv(C.RESULTS / 's4_national_measures.csv')
    for meas, b, wv in [('corr_wgi', 0.81, 0.14), ('corr_obst', 0.79, 0.38), ('corr_pay', 2.45, 1.88), ('corr_elec', 0.14, 0.07)]:
        r = pick(sd, sample='harmonized', measure=meas)
        check(f'S3.3 between SD {meas}', r.sd_between, b, 2)
        check(f'S3.3 within SD {meas}', r.sd_within, wv, 2)
    # Economies whose (harmonized) name differs from the WGI list and that get a manual ISO code.
    codes = pd.read_csv(C.RESULTS / 's4_country_codes.csv')
    wgi_names = set(pd.read_csv(C.WGI_CSV).country_name)
    crosswalk = pd.read_csv(C.INPUTS / 'iso_manual_matches.csv')
    manual = set(crosswalk.economy) - wgi_names
    check('S3.3 economies with manual ISO codes', len(set(codes.economy) & manual), 14, 0)


def main():
    if REF.exists():
        compare_to_reference()
    else:
        print('No reference_results folder; skipping the comparison with stored output.')
    manuscript()
    print(f'\n{len(FAILS)} failed check(s)' if FAILS else '\nAll checks passed.')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
