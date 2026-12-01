NORMALIZED WGI SCORE RERUN — 5 NOVEMBER 2026

REQUESTED CHANGE
D = 1 - WGI absolute Control of Corruption score / 100.
The denominator is 100, the published scale maximum, not a sample-specific
maximum. D is on [0,1]; higher D means weaker corruption control and more
corruption. D is an empirical proxy, not the model's structural intensity c.

WHAT WAS HELD FIXED
All official-PIP Ginis, source exclusions, year matching, sample selection,
comparable-spell rules, weighting, controls, clustering, knots' percentile
rules, endpoints' percentile rules and bootstrap settings are unchanged.
The three sample files have exactly the same records as before. Only the
corruption measure and the values of its sample quantiles change. The full
24 models were re-estimated; all twelve quadratic country bootstraps use
499 draws and seed 20261105. No inequality outcomes were recomputed.

IMPORTANT CHECK: THIS SUPPLIED RELEASE IS AN AFFINE RESCALING
Across all 5588 WGI Control of Corruption country-year records:
  score = 48.0426631774 + 20.1715245247 * estimate
  new D = 0.5195733682 + 0.2017152452 * previous D,
where previous D = -WGI statistical estimate. The maximum residual in the
second relationship is 5.06e-10, consistent with rounding.
Therefore normalized-score coefficients and turning-point coordinates differ,
but fitted quadratic/spline shapes and inference are the same to numerical
precision. This is a verified property of the supplied workbook, not an
assumption that all governance scores and releases share such a mapping.
Maximum difference in hump p-values across 24 fitted models: 1.73e-09.
This normalization is NOT an independent robustness check or new identifying
variation, and cannot turn a convex quadratic into a concave one.

FINDINGS
Main consumption FE: quadratic hump p=0.032398; spline p=0.141632.
Comparable-spell consumption FE: quadratic p=0.440180; spline p=0.858623.
The fragile full-sample consumption indication remains unsupported by the
spline and by the comparable-spell sensitivity. Income and between-country
results do not establish a hump. No causal feedback is identified.

The main consumption quadratic peak is now D=0.559797; its
central support is [0.375201, 0.782485]. Its 95% Fieller
set is all real numbers. The restricted-sample consumption root is
0.695611, with Fieller set all real numbers. A point on a
[0,1] proxy scale is not a precisely identified or structural threshold.
Slopes are Gini points per unit of D; a unit spans 100 WGI score points.

COMPARISON (COUNTRY AND YEAR FIXED EFFECTS)
              sample     welfare            spec     model  n_normalized_score  countries_normalized_score  hump_IUT_p_negative_estimate  hump_IUT_p_normalized_score  turning_point_negative_estimate  turning_point_normalized_score turning_fieller_95_normalized_score
official_all_matched      income country_year_FE quadratic                1184                          74                      0.546550                     0.546550                         1.257509                        0.773232                    all real numbers
official_all_matched      income country_year_FE    spline                1184                          74                      0.345470                     0.345470                              NaN                             NaN                                 NaN
official_all_matched consumption country_year_FE quadratic                 791                         122                      0.031280                     0.031280                         0.202970                        0.560516                [-0.333724, 1.12959]
official_all_matched consumption country_year_FE    spline                 791                         122                      0.145017                     0.145017                              NaN                             NaN                                 NaN
 official_nonimputed      income country_year_FE quadratic                1184                          74                      0.546550                     0.546550                         1.257509                        0.773232                    all real numbers
 official_nonimputed      income country_year_FE    spline                1184                          74                      0.345470                     0.345470                              NaN                             NaN                                 NaN
 official_nonimputed consumption country_year_FE quadratic                 785                         121                      0.032398                     0.032398                         0.199407                        0.559797                    all real numbers
 official_nonimputed consumption country_year_FE    spline                 785                         121                      0.141632                     0.141632                              NaN                             NaN                                 NaN
 official_comparable      income country_year_FE quadratic                 959                          67                      0.600485                     0.600485                         3.035164                        1.131812                    all real numbers
 official_comparable      income country_year_FE    spline                 959                          67                      0.531536                     0.531536                              NaN                             NaN                                 NaN
 official_comparable consumption country_year_FE quadratic                 541                          92                      0.440180                     0.440180                         0.872705                        0.695611                    all real numbers
 official_comparable consumption country_year_FE    spline                 541                          92                      0.858623                     0.858623                              NaN                             NaN                                 NaN

SAMPLE AND INFERENCE NOTES
The main sample excludes six PIP distribution_type=imputed records and
retains official micro- and group-source estimates. Main income N=1184,
G=74; consumption N=785, G=121. The one-comparable-spell sample contains
income N=959, G=67; consumption N=541, G=92. The unrestricted same-key
sample includes all 1975 original matched official estimates. Comparability
selection is fixed, uses no outcomes or coefficients and changes both
coverage and precision. See official_pip_results.zip for the original raw
PIP input, source audit and exact spell-selection rules.

Quadratic and restricted cubic spline use the same observations within a
sample. Knots remain at 5/35/65/95 percentiles and endpoint tests at 5/95.
All observations are used to fit; no annual interpolation, population
weights or covariates. Country CR1 with finite-sample rank correction;
t/F reference distributions use G-1 degrees of freedom. Hump p-values are
intersection-union directional tests, not omnibus nonlinearity tests.
Fieller sets, convex bootstrap draws and extrapolated roots are retained.
No multiple-testing adjustment or causal interpretation is added.

REPRODUCIBILITY
inputs/ contains all three prior official-PIP analysis panels, with WGI
scores and previous corruption measures, plus the previous combined summary.
Run rerun_score.py, then make_report.py, with requirements.txt installed.
Preserve the frozen results or use a fresh output folder for a rerun.
normalization_check.json documents the full-workbook affine check. The
updated paper uses normalized-score units in definitions, tables, support,
coefficients and turning points. No PDF was generated.
