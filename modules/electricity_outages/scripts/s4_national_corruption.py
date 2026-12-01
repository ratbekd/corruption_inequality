"""National corruption and electricity supply, with and without an income control.

Manuscript results (v17/v18 numbering):
  Table 5 and Section 3.4 (share of supply lost; per standard deviation of corruption)
  Table S6 and Section S3.3 (all outcomes, both samples, between and within countries)

Design. Each establishment's outage outcome is regressed on its country's corruption in the
survey year, log employment and broad-sector indicators. Between-country models have survey-year
effects; within-country models add country effects. Each model is estimated without and with log
GDP per capita on the same establishments (those with GDP data).

Corruption measures (signed so that higher means more corruption):
  corr_wgi   minus the WGI Control of Corruption estimate for the survey year
  corr_obst  country-wave mean rating of corruption as an obstacle (j30f, 0-4)
  corr_pay   country-wave mean informal payment share of sales (j7a)
  corr_elec  country-wave share of electrical-connection applicants asked for a payment (c5),
             where at least ten applicants answered
Country codes: exact WGI country names, plus inputs/iso_manual_matches.csv (26 names: 7 renamed
to the payment-sample spelling in common.NAME_MAP, 19 with manual ISO codes).
Income: log GDP per capita from pip.csv (reporting_gdp, national rows), interpolated log-linearly
within each country between PIP survey years and held at the nearest value up to three years
outside them.
Scaling: estimates are reported per between-country SD (between models) or per within-country
SD (within models) of the measure across country-waves; within-country SDs use countries with
two or more waves.

Inputs from the package: modules/official_pip_results/official_pip/inputs/pip.csv and
modules/official_pip_results/official_pip/reference_inputs/wgi_cc_2026.csv.

Outputs (results/):
  s4_national_models.csv      all models (sample x design x control x measure x outcome), raw and per-SD
  s4_national_measures.csv    between- and within-country SDs and coverage of each measure
  s4_table5.csv               Table 5 entries (share of supply lost)
  s4_holm_supply_lost.csv     Holm adjustment across the four measures (between, log GDP, harmonized)
  s4_country_codes.csv        economy-to-ISO mapping actually used, with GDP coverage by country-wave
  s4_design.json

Run: python s4_national_corruption.py [--raw PATH]
"""
import numpy as np
import pandas as pd

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

MEASURES = ['corr_wgi', 'corr_obst', 'corr_pay', 'corr_elec']
OUTCOMES = [('outage_any', 'Experienced outages (pp)'), ('outages_month', 'Outages per month, if any'),
            ('phi_pp', 'Share of supply lost (pp), if outages'), ('loss_all', 'Outage losses, % of sales, all'),
            ('loss_if_outage', 'Outage losses, % of sales, if outages')]
MIN_ELEC_APPLICANTS = 10


def gdp_table():
    pip = pd.read_csv(C.PIP_CSV, usecols=['country_code', 'reporting_year', 'reporting_level', 'reporting_gdp'])
    pip = pip[(pip.reporting_level == 'national') & (pip.reporting_gdp > 0)]
    pip = pip.groupby(['country_code', pip.reporting_year.round().astype(int)]).reporting_gdp.mean().reset_index()
    rows = []
    for iso, g in pip.groupby('country_code'):
        yrs = g.reporting_year.to_numpy()
        lg = np.log(g.reporting_gdp.to_numpy())
        for yr in range(2006, 2026):
            if yrs.min() <= yr <= yrs.max():
                rows.append((iso, yr, float(np.interp(yr, yrs, lg))))
            elif min(abs(yr - yrs.min()), abs(yr - yrs.max())) <= 3:
                rows.append((iso, yr, float(lg[0] if yr < yrs.min() else lg[-1])))
    return pd.DataFrame(rows, columns=['iso', 'wave', 'log_gdp'])


def iso_map():
    w = pd.read_csv(C.WGI_CSV)
    name2iso = dict(zip(w.country_name, w.country_code))
    manual = pd.read_csv(C.INPUTS / 'iso_manual_matches.csv', encoding='utf-8')
    name2iso.update(dict(zip(manual.economy, manual.iso3)))
    wgi = w[['country_code', 'year', 'wgi_control_estimate']].rename(columns={'country_code': 'iso', 'year': 'wave'})
    return name2iso, wgi


def prepare(sub, sample, name2iso, wgi, gdp):
    d = C.build_sample(sub, sample)
    d['iso'] = d['economy'].map(name2iso)
    unmatched = sorted(d.loc[d.iso.isna(), 'economy'].unique())
    if unmatched:
        raise SystemExit('Economies without ISO codes: ' + ', '.join(unmatched))
    d['wave'] = d['wave'].astype(int)
    d = d.merge(wgi, on=['iso', 'wave'], how='left').merge(gdp, on=['iso', 'wave'], how='left')
    d['corr_wgi'] = -d['wgi_control_estimate']
    cw = d['economy'] + '|' + d['wave'].astype(str)
    d['corr_obst'] = C.clean(d['j30f'], 0, 4).groupby(cw).transform('mean')
    d['corr_pay'] = C.clean(d['j7a'], 0, 100).groupby(cw).transform('mean')
    c3, c5 = C.clean(d['c3']), C.clean(d['c5'])
    eb = pd.Series(np.where(c3 == 1, np.where(c5 == 1, 1., np.where(c5 == 2, 0., np.nan)), np.nan), index=d.index)
    d['corr_elec'] = eb.groupby(cw).transform('mean').where(eb.notna().groupby(cw).transform('sum') >= MIN_ELEC_APPLICANTS)
    sec = pd.get_dummies(d['sector_MS'].astype(str), prefix='sec', drop_first=True, dtype=float)
    d = pd.concat([d, sec], axis=1)
    return d, list(sec.columns)


def measure_sds(d, sample):
    cwd = d.groupby(['economy', 'wave'])[MEASURES].first().reset_index()
    rows = []
    for m in MEASURES:
        x = cwd.dropna(subset=[m])
        x = x[x.groupby('economy').wave.transform('nunique') >= 2]
        rows.append(dict(sample=sample, measure=m, country_waves_with_measure=int(cwd[m].notna().sum()),
                         countries_multiwave=x.economy.nunique(), country_waves_multiwave=len(x),
                         sd_between=cwd[m].std(),
                         sd_within=(x[m] - x.groupby('economy')[m].transform('mean')).std()))
    return rows


def main():
    raw = C.raw_path()
    sub = C.load_subset(raw)
    name2iso, wgi = iso_map()
    gdp = gdp_table()
    rows, sds, codes = [], [], []
    for sample in ['harmonized', 'all']:
        d, secs = prepare(sub, sample, name2iso, wgi, gdp)
        sds.extend(measure_sds(d, sample))
        cwg = d.groupby(['economy', 'iso', 'wave']).log_gdp.first().reset_index()
        cwg['sample'] = sample
        codes.append(cwg)
        dsub = d.dropna(subset=['log_gdp'])      # same establishments with and without the control
        for m in MEASURES:
            for y, lab in OUTCOMES:
                for design, fe in [('within', ['economy', 'wave']), ('between', ['wave'])]:
                    for ctrl in ['none', 'log_gdp']:
                        xs = [m, 'log_employment'] + secs + (['log_gdp'] if ctrl == 'log_gdp' else [])
                        r, ex = C.run_fit(dsub, y, xs, fe, f'{y}~{m}',
                                          dict(sample=sample, design=design, control=ctrl, measure=m, label=lab))
                        r0 = r[0]
                        if ex is not None:
                            dd = ex['data']
                            r0['countries_multiwave'] = int((dd.groupby('country').wave.nunique() >= 2).sum())
                            r0['country_waves'] = int(dd.groupby(['country', 'wave']).ngroups)
                        rows.append(r0)          # coefficient on the corruption measure only
        print(sample, 'done', flush=True)
    r = pd.DataFrame(rows)
    s = pd.DataFrame(sds)
    r = r.merge(s[['sample', 'measure', 'sd_between', 'sd_within']], on=['sample', 'measure'], how='left')
    r['sd_used'] = np.where(r.design == 'between', r.sd_between, r.sd_within)
    for c in ['estimate', 'se', 'ci_low', 'ci_high']:
        r[c + '_per_sd'] = r[c] * r['sd_used']
    C.save(r, 's4_national_models.csv')
    C.save(s, 's4_national_measures.csv')
    C.save(pd.concat(codes), 's4_country_codes.csv')

    # Table 5: share of supply lost, per SD.
    t5 = []
    sel = r[r.outcome == 'phi_pp']
    for m in ['corr_wgi', 'corr_elec', 'corr_pay', 'corr_obst']:
        row = dict(measure=m)
        for col, (sample, design, ctrl) in {'between_no_control': ('harmonized', 'between', 'none'),
                                            'between_log_gdp': ('harmonized', 'between', 'log_gdp'),
                                            'between_log_gdp_all_surveys': ('all', 'between', 'log_gdp'),
                                            'within_log_gdp': ('harmonized', 'within', 'log_gdp')}.items():
            x = sel[(sel['sample'] == sample) & (sel.design == design) & (sel.control == ctrl) & (sel.measure == m)].iloc[0]
            row[col] = x.estimate_per_sd
            row[col + '_se'] = x.se_per_sd
            row[col + '_p'] = x.p
        t5.append(row)
    C.save(pd.DataFrame(t5), 's4_table5.csv')

    h = sel[(sel['sample'] == 'harmonized') & (sel.design == 'between') & (sel.control == 'log_gdp')][
        ['measure', 'estimate_per_sd', 'p', 'n', 'countries', 'country_waves', 'weighted_mean']].copy()
    h['holm'] = C.holm(h['p'])
    C.save(h, 's4_holm_supply_lost.csv')

    C.write_design('s4_design.json', source=C.RAW_NAME,
                   other_inputs=[str(C.PIP_CSV.relative_to(C.ROOT)), str(C.WGI_CSV.relative_to(C.ROOT)),
                                 'modules/electricity_outages/inputs/iso_manual_matches.csv'],
                   between_effects='survey year', within_effects='country and survey year',
                   controls='log employment, broad-sector indicators; optionally log GDP per capita',
                   gdp='PIP reporting_gdp, national rows; log-linear interpolation within country; '
                       'nearest value up to 3 years outside PIP years',
                   scaling='per between-country SD (between) or within-country SD (within) across country-waves',
                   elec_min_applicants=MIN_ELEC_APPLICANTS)
    with pd.option_context('display.width', 220, 'display.max_columns', 20):
        print(pd.DataFrame(t5).round(3).to_string())
        print(h.round(4).to_string())
        print(s.round(3).to_string())


if __name__ == '__main__':
    main()
