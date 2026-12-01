# Payment hurdle, trimming and payment-fraction scripts

These scripts reproduce the payment estimates added in the later revisions of the manuscript ("Corruption and inequality", v13 onward). Table numbers below refer to v17 and its supplement. They use the estimator in the parent folder (`../estimators.py`) and read `../cache/analytical_interviews.csv`.

| Script | Manuscript results | Output |
|---|---|---|
| `reproduce.py` | Table 1 and Table S7 (payment gradients), Section 3.1 moments | `reproduce_results.json` |
| `payment_fraction_reliance.py` | Table 2 and Table S9 (payment-fraction mappings); generator ownership by size in Section 3.3 (178,046 interviews, 116 countries) | `payment_fraction_reliance_results.json` |
| `hurdle_bounds.py` | Hurdle decomposition in Section 3.1 and Table S8 Panel A, including the 199-draw country bootstrap (intensity share 57–132%); response-route models (Table S8 Panel B); country-specific trimming ranges with 499 draws (Table S8 Panel C) | `hurdle_bounds_results.json` |
| `lee_pooled.py` | Pooled trimming range with 499 draws (Table S8 Panel C) | `lee_pooled_results.json` |

## Run

From the package root:

```sh
python reproduce_all.py --only hurdle_moments payment_fraction hurdle_bootstrap lee_pooled
```

Or run each script from this folder, passing the parent folder as the only argument:

```sh
python reproduce.py                 ..
python payment_fraction_reliance.py ..
python hurdle_bounds.py             ..   # about 10 minutes
python lee_pooled.py                ..
```

`hurdle_bounds.py`, `lee_pooled.py` and `payment_fraction_reliance.py` import `load()` and `coef()` from `reproduce.py`, so keep the four scripts together. Seeds are fixed in each script, and the saved JSON files are the outputs of a fresh run on the bundled cache.

## Limitation

Harmonization sets "don't know", refusal and zero currency answers to missing, so nonresponse cannot be split into those categories. That split would need the raw panel files, which are not in this package.

The outage and electricity-supply analyses (Sections 3.3–3.4, Tables 3–5 and S3–S6) are in `modules/electricity_outages/`. They use the World Bank Enterprise Surveys standardized cross-country file, which users must download from the World Bank; that module's README explains how. Table 4 reads the payment contrasts from this folder's `reproduce_results.json`.
