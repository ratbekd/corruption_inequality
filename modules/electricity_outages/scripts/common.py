"""Shared code for the electricity analyses (power outages, losses, supply lost, corruption).

All four analysis scripts import this module. It
  * locates the external input (the World Bank Enterprise Surveys standardized
    cross-country file), which is not shipped with the package;
  * reads the needed columns once and caches them in ../work/;
  * builds the establishment sample exactly as in the manuscript;
  * imports the paper's estimator from expanded_analysis/firm_panel_expansion/estimators.py.

The external input is looked up in this order:
  1. --raw PATH on the command line;
  2. the environment variable WBES_STANDARDIZED_DTA;
  3. ../input/WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta
     (relative to this folder).
If it is not found, scripts exit with code 3 (EXIT_MISSING_INPUT), which the master
runner reports as "skipped: external input missing".
"""
# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')

import hashlib
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

MODULE = Path(__file__).resolve().parents[1]           # modules/electricity_outages
ROOT = MODULE.parents[1]                                # package root
RESULTS = MODULE / 'results'
WORK = MODULE / 'work'
INPUTS = MODULE / 'inputs'
EST_DIR = ROOT / 'expanded_analysis' / 'firm_panel_expansion'
PAYMENT_RESULTS = EST_DIR / 'hurdle_bootstrap' / 'reproduce_results.json'
PIP_CSV = ROOT / 'modules' / 'official_pip_results' / 'official_pip' / 'inputs' / 'pip.csv'
WGI_CSV = ROOT / 'modules' / 'official_pip_results' / 'official_pip' / 'reference_inputs' / 'wgi_cc_2026.csv'
SURVEY_LIST = INPUTS / 'paper_economy_waves.csv'

RAW_NAME = 'WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta'
RAW_SHA256 = 'd3f67cb3dae1885881ebda1491488234b268bd2c8de032e7e95bde8185d2d0ac'
RAW_BYTES = 1908951970
EXIT_MISSING_INPUT = 3

# Columns read from the standardized file (see README for definitions).
COLUMNS = ['idstd', 'country', 'sector_MS', 'a3ax', 'c3', 'c5', 'c6', 'c7', 'c8', 'c9a',
           'c10', 'c11', 'd2', 'f2', 'j7a', 'j30f', 'l1']

# Economy names in the standardized file that differ from the harmonized payment sample.
NAME_MAP = {'BurkinaFaso': 'Burkina Faso', "CÃ´te d'Ivoire": 'Côte d’Ivoire',
            "Côte d'Ivoire": 'Côte d’Ivoire', 'DRC': 'Democratic Republic of the Congo',
            'ElSalvador': 'El Salvador', 'Russia': 'Russian Federation', 'SouthAfrica': 'South Africa',
            'Turkiye': 'Türkiye', 'West Bank And Gaza': 'West Bank and Gaza',
            "Cote d'Ivoire": 'Côte d’Ivoire', 'Southafrica': 'South Africa'}
# "Cote d'Ivoire" and "Southafrica" are the spellings in the 11 November 2026 release used in the
# manuscript; the other entries also cover the 26 October 2026 release.

sys.path.insert(0, str(EST_DIR))
from estimators import fit  # noqa: E402  (the paper's estimator)


def raw_path(argv=None):
    """Return the path of the standardized file, or exit with EXIT_MISSING_INPUT."""
    argv = sys.argv[1:] if argv is None else argv
    candidates = []
    if '--raw' in argv:
        candidates.append(Path(argv[argv.index('--raw') + 1]))
    if os.environ.get('WBES_STANDARDIZED_DTA'):
        candidates.append(Path(os.environ['WBES_STANDARDIZED_DTA']))
    candidates.append(MODULE / 'input' / RAW_NAME)
    for c in candidates:
        if c.is_file():
            return c
    print('External input missing: ' + RAW_NAME + '\n'
          'Looked in: ' + ', '.join(str(c) for c in candidates) + '\n'
          'Download it from the World Bank Enterprise Surveys data portal (see '
          'modules/electricity_outages/README.md) and place it in modules/electricity_outages/input/, '
          'or set WBES_STANDARDIZED_DTA, or pass --raw PATH.', flush=True)
    sys.exit(EXIT_MISSING_INPUT)


def sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(chunk), b''):
            h.update(block)
    return h.hexdigest()


def load_subset(raw):
    """Read COLUMNS from the standardized file, caching them in ../work/.

    The cache is reused only if the source file's size and modification time and the
    pandas version are unchanged. The file's SHA-256 is checked against the documented
    version once per cache build; a mismatch is reported but does not stop the run."""
    WORK.mkdir(exist_ok=True)
    st = raw.stat()
    key = dict(path=str(raw.resolve()), size=st.st_size, mtime_ns=st.st_mtime_ns,
               pandas=pd.__version__, columns=COLUMNS)
    cache, meta = WORK / 'standardized_subset.pkl', WORK / 'standardized_subset.json'
    if cache.is_file() and meta.is_file():
        try:
            if json.loads(meta.read_text(encoding='utf-8'))['key'] == key:
                with open(cache, 'rb') as f:
                    return pickle.load(f)
        except Exception:
            pass
    print('Reading ' + raw.name + ' (about a minute) ...', flush=True)
    digest = sha256(raw)
    if digest != RAW_SHA256:
        print('WARNING: ' + raw.name + ' has SHA-256 ' + digest + ', not the documented ' + RAW_SHA256 +
              '. Results may differ from the manuscript.', flush=True)
    d = pd.read_stata(raw, columns=COLUMNS, convert_categoricals=False)
    with open(cache, 'wb') as f:
        pickle.dump(d, f, protocol=pickle.HIGHEST_PROTOCOL)
    meta.write_text(json.dumps(dict(key=key, sha256=digest, rows=len(d)), indent=1), encoding='utf-8')
    return d


def clean(s, lo=None, hi=None):
    """Numeric conversion; negative survey codes (don't know, refusal, n.a.) become missing."""
    s = pd.to_numeric(s, errors='coerce')
    s = s.where(s >= 0)
    if lo is not None:
        s = s.where(s >= lo)
    if hi is not None:
        s = s.where(s <= hi)
    return s


def build_sample(raw_df, sample='harmonized'):
    """Establishment sample used in Sections 3.3-3.4 and Supplementary Section S3.

    sample='harmonized': surveys from 2009 matched by economy and wave to the 289 surveys of
    the harmonized payment sample (inputs/paper_economy_waves.csv); 283 match in the
    11 November 2026 release.
    sample='all': all surveys from 2009."""
    d = raw_df.copy()
    m = d['country'].astype(str).str.extract(r'^(.*?)(\d{4})$')
    d['economy'] = m[0].str.strip()
    d['wave'] = pd.to_numeric(m[1], errors='coerce')
    d = d[d['wave'] >= 2009].copy()
    d['economy'] = d['economy'].replace(NAME_MAP)
    if sample == 'harmonized':
        keep = pd.read_csv(SURVEY_LIST)
        d = d.merge(keep.assign(_keep=1), on=['economy', 'wave'], how='inner').drop(columns='_keep')
    elif sample != 'all':
        raise ValueError(sample)

    d['l1'] = clean(d['l1'])
    d = d[d['l1'] > 0]
    d['log_employment'] = np.log(d['l1'])
    d['d2'] = clean(d['d2'])
    d['log_sales'] = np.log(d['d2'].where(d['d2'] > 0))
    c6 = clean(d['c6'])
    c10 = clean(d['c10'])
    d['outage_any'] = np.where(c6 == 1, 100., np.where(c6 == 2, 0., np.nan))
    d['generator_pp'] = np.where(c10 == 1, 100., np.where(c10 == 2, 0., np.nan))
    d['outages_month'] = clean(d['c7']).where(c6 == 1)
    d['log1p_outages'] = np.log1p(d['outages_month'])
    # Share of supply lost (lambda in the manuscript; phi in earlier drafts): outages per
    # month x hours per outage (c8) / 730 hours, capped at one. Under random timing this is also
    # the share of operating time lost. lambda_ops assumes every outage falls in operating hours
    # (f2, hours per week).
    d['outage_hours'] = clean(d['c8']).where(c6 == 1)
    d['phi'] = (d['outages_month'] * d['outage_hours'] / 730.0).clip(upper=1.0)
    f2 = clean(d['f2']).where(lambda x: x > 0)
    d['phi_ops'] = (d['outages_month'] * d['outage_hours'] / (f2 * 52.0 / 12.0)).clip(upper=1.0)
    d['log_phi'] = np.log(d['phi'].where(d['phi'] > 0))
    d['log_phi_ops'] = np.log(d['phi_ops'].where(d['phi_ops'] > 0))
    d['phi_pp'] = 100 * d['phi']
    d['phi_x_logemp'] = d['phi'] * d['log_employment']
    loss = clean(d['c9a'], 0, 100)
    d['loss_if_outage'] = loss.where(c6 == 1)
    d['loss_all'] = np.where(c6 == 2, 0., d['loss_if_outage'])
    d['gen_share'] = clean(d['c11'], 0, 100).where(c10 == 1)
    d['generator'] = (c10 == 1).astype(float).where(c10.isin([1, 2]))
    d['region_cell'] = (d['economy'] + '|' + d['a3ax'].astype(str) + '|' + d['sector_MS'].astype(str)
                        + '|' + d['wave'].astype(int).astype(str))
    d['country'] = d['economy']   # fit() weights and clusters by 'country'
    return d


def run_fit(d, y, x, fe, name, extra_cols=None):
    """Fit one model; return a list of coefficient rows (one per regressor)."""
    res, ex = fit(d, y, x, fe, name)
    base = dict(model=name, outcome=y, regressors='+'.join(x), fixed_effects='+'.join(fe))
    if extra_cols:
        base.update(extra_cols)
    if res['status'] != 'estimated':
        return [dict(base, status=res['status'], n=res.get('n'), countries=res.get('countries'))], None
    dd, w = ex['data'], ex['w']
    rows = []
    for k, cf in enumerate(res['coefficients']):
        rows.append(dict(base, term=x[k], estimate=cf['estimate'], se=cf['se'], ci_low=cf['ci_low'],
                         ci_high=cf['ci_high'], p=cf['p'], n=res['n'], countries=res['countries'],
                         weighted_mean=float(np.average(dd[y], weights=w)), status='estimated'))
    return rows, ex


def per_doubling(df):
    """Add effects per doubling of employment (coefficient on log employment x ln 2)."""
    ln2 = np.log(2)
    df['doubling'] = df['estimate'] * ln2
    df['doubling_low'] = df['ci_low'] * ln2
    df['doubling_high'] = df['ci_high'] * ln2
    return df


def holm(pvalues):
    """Holm-adjusted p-values, in the input order."""
    p = np.asarray(pvalues, float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def payment_contrasts():
    """10-versus-50-employee payment-share contrasts (pp of sales) from the payment analysis.

    Uses the coefficients on log employment saved by
    expanded_analysis/firm_panel_expansion/hurdle_bootstrap/reproduce.py:
    all valid shares (share_market) and positive shares (positive_share_market)."""
    j = json.loads(PAYMENT_RESULTS.read_text(encoding='utf-8'))
    b_all, b_pos = j['share_market']['b'], j['positive_share_market']['b']
    return dict(b_all=b_all, b_payers=b_pos, d_all=-b_all * np.log(5), d_payers=-b_pos * np.log(5))


def save(df, name):
    RESULTS.mkdir(exist_ok=True)
    df.to_csv(RESULTS / name, index=False)
    print('wrote results/' + name, flush=True)


def write_design(name, **info):
    RESULTS.mkdir(exist_ok=True)
    info.setdefault('estimator', 'expanded_analysis/firm_panel_expansion/estimators.py (fit)')
    info.setdefault('weights', 'equal total weight per country within each estimation sample')
    info.setdefault('inference', 'country-clustered CR1, t(G-1); intervals require >= 20 countries')
    (RESULTS / name).write_text(json.dumps(info, indent=1), encoding='utf-8')
