OFFICIAL PIP GINI UPDATE — 5 NOVEMBER 2026

The attached pip.csv supplies official PIP Ginis and survey metadata. It
replaces the 100-bin approximation as the primary outcome. The same WGI
2026 statistical estimate, negated so higher values mean more corruption,
is used. No country or year matching is interpolated.

INPUT AUDIT
2,479 national observations, 171 countries, 1963-2025. All rows are marked
is_interpolated=False and estimation_type=survey. distribution_type labels
are micro (2,316), group (157), imputed (6). 'Official PIP' therefore does
NOT mean that every estimate comes from complete source microdata.
Gini is on [0,1] in the file and is multiplied by 100 for analysis. Country,
reporting year, welfare type, survey acronym, fractional survey year,
survey_comparability and comparable_spell are retained.

The main download query requested version 20260922_2021_01_02_PROD.
The CSV contains PPP conversion factors but not an embedded release ID;
the requested version and actual input hash are recorded separately.
Version identity is not inferred from the maximum year or poverty line.

SAMPLES (ALL RULES APPLIED WITHOUT CONSULTING TEST RESULTS)
1. official_all_matched: all non-interpolated survey estimates from 1996,
   matched by PIP reporting_year to WGI year. Same keys as the former
   1,975-observation approximation sample, for an outcome-only comparison.
2. official_nonimputed (primary): additionally exclude the six records
   labelled distribution_type=imputed. Group-based official PIP estimates
   remain; their availability is reported in coverage.csv. Main sample:
   income 1,184 observations / 74 countries; consumption 785 / 121.
3. official_comparable: nonimputed, choose one comparable spell per country
   and welfare type with at least two matched observations. Select the
   spell with most observations, breaking ties by latest last year, then
   latest first year, then highest comparability code. This rule uses no
   Gini/corruption magnitudes, regression estimates or p-values. Sample:
   income 959 / 67 countries; consumption 541 / 92. Other observations
   are excluded, not averaged across methodology breaks. Selection is
   fixed before resampling. Country-year effects do not by themselves
   eliminate survey breaks in the unrestricted sample.

Comparability codes are country-specific spell identifiers, not quality
scores; code zero is valid. A PIP comparable spell is not proof of exact
Gini comparability or comparability across countries. The restricted sample
also changes country composition, years and support, so it is a sensitivity
analysis rather than a causal test of survey-method changes.

TIMING
Annual matching uses the supplied reporting_year, not floor(survey_year).
Tanzania has reporting_year 2018 and survey_year 2017.92; its supplied
reporting year is retained. Fractional survey dates are not fabricated
into extra annual observations. There are 129 unmatched records after
1995, as in the earlier analysis. See unmatched.csv.

ESTIMATION
Separate income/consumption; between-country means and country/year FE;
quadratic and four-knot restricted cubic spline. Support endpoints 5th/95th
percentiles; spline knots 5th/35th/65th/95th. Same observations across shape
models within a sample; no covariates or population weights. Country CR1
inference with G/(G-1)*(N-1)/(N-rank) correction and G-1 reference degrees
of freedom; no multiple-testing adjustment. Hump IUT p-value is the larger
of one-sided tests for lower slope>0 and upper slope<0. Pointwise 95%
intervals use two-sided critical values and can include zero even if the
directional hump test rejects at 5%.

Quadratic stationary points use -b1/(2*b2). Fieller sets retain unbounded
or disconnected uncertainty. Whole-country bootstraps use 499 draws and
seed 20261105; retain convex curves and out-of-support roots. Fixed sample
selection and endpoints are conditional choices; the bootstrap does not
model selection of the best spell or survey measurement uncertainty.

Country FE are absorbed using Frisch-Waugh-Lovell, with year indicators
retained explicitly. This estimator was verified against the prior full
dummy estimator on all eight shape/specification/welfare combinations:
coefficients within 1e-8, clustered covariance within 1e-7, same ranks and
degrees of freedom. See validation.txt for additional checks.

CONSUMPTION FIXED-EFFECTS RESULTS
Primary nonimputed sample: quadratic hump p=0.032398; spline
p=0.141632. Quadratic root=0.199407; Fieller set
all real numbers. Central range [-0.715722, 1.303379].
Comparable-spell sample: quadratic hump p=0.440180; spline
p=0.858623. Root=0.872705; Fieller set
all real numbers. Central range [-0.772431, 1.232535].
Interpret these together with income/between-country specifications below;
a single p-value does not establish robust evidence or causality.

COUNTRY/YEAR FIXED-EFFECTS RESULTS
              sample     welfare     model    n  countries  slope_low  slope_low_ci_low  slope_low_ci_high  slope_high  slope_high_ci_low  slope_high_ci_high  hump_IUT_p  turning_point  turning_fieller_95
official_all_matched      income quadratic 1184         74   2.440661         -1.696685           6.578007    0.282184          -4.509948            5.074316    0.546550       1.257509    all real numbers
official_all_matched      income    spline 1184         74   0.848819         -3.070303           4.767941   -1.132672          -6.788048            4.522705    0.345470            NaN                 NaN
official_all_matched consumption quadratic  791        122   3.536828         -0.188363           7.262019   -4.299481          -8.712630            0.113668    0.031280       0.202970 [-4.23021, 3.02414]
official_all_matched consumption    spline  791        122   3.793673          0.200346           7.387000   -2.789661          -7.986672            2.407350    0.145017            NaN                 NaN
 official_nonimputed      income quadratic 1184         74   2.440661         -1.696685           6.578007    0.282184          -4.509948            5.074316    0.546550       1.257509    all real numbers
 official_nonimputed      income    spline 1184         74   0.848819         -3.070303           4.767941   -1.132672          -6.788048            4.522705    0.345470            NaN                 NaN
 official_nonimputed consumption quadratic  785        121   3.554062         -0.221464           7.329589   -4.287469          -8.721292            0.146354    0.032398       0.199407    all real numbers
 official_nonimputed consumption    spline  785        121   3.763267          0.175998           7.350536   -2.838375          -8.052273            2.375523    0.141632            NaN                 NaN
 official_comparable      income quadratic  959         67   1.643575         -2.603121           5.890271    0.701821          -4.779604            6.183245    0.600485       3.035164    all real numbers
 official_comparable      income    spline  959         67  -0.154181         -4.029549           3.721186   -1.204195          -8.007867            5.599476    0.531536            NaN                 NaN
 official_comparable consumption quadratic  541         92   0.901467         -1.552195           3.355129   -0.197172          -2.792029            2.397686    0.440180       0.872705    all real numbers
 official_comparable consumption    spline  541         92   2.375875         -0.459173           5.210924    2.207981          -1.850966            6.266929    0.858623            NaN                 NaN

COVERAGE
              sample     welfare  observations  countries  first_year  last_year  micro  group  imputed
official_all_matched consumption           791        122        1996       2025    752     33        6
official_all_matched      income          1184         74        1996       2025   1178      6        0
 official_nonimputed consumption           785        121        1996       2025    752     33        0
 official_nonimputed      income          1184         74        1996       2025   1178      6        0
 official_comparable consumption           541         92        1996       2025    527     14        0
 official_comparable      income           959         67        1996       2025    957      2        0

OFFICIAL VERSUS FORMER GROUPED GINIS (SAME KEYS)
                 count      mean    median       min       max
grouped_variant                                               
A_unsuffixed      1975  0.020590  0.017506 -0.079128  0.116163
B_suffix1         1975  0.020355  0.017453 -0.167326  0.115980
Differences are not uniformly positive. Do not interpret the comparison
as pure within-bin inequality loss under an identical underlying vintage:
the former bin exports lack release identifiers, and differences can also
reflect source versions or estimation methods. Old results remain frozen
separately in country_hump_results.zip; no approximate outcomes are pooled
with official outcomes in these regressions.

LIMITS
These are descriptive shape tests, not estimates of the bargaining or
monitoring mechanisms. Survey weights underpin source statistics, but
country regressions are unweighted. Clustering does not propagate all
source-Gini uncertainty, corruption-proxy uncertainty or measurement error.
Official grouped-source estimates are retained; no micro-only sensitivity
or additional controls have been added. No bribery-incidence regression or
enforcement event study is included. No structural c-intensity is calibrated
from the WGI scale. Compare each sample on its own reported support.

REPRODUCIBILITY
inputs/pip.csv and reference_inputs/ contain the data needed to rerun:
the original PIP response, the WGI Control of Corruption slice and prior
grouped panels for exact-key comparisons. The build prefers those bundled
paths and otherwise falls back to the session's original input locations.
The original full WGI workbook is not duplicated; its input hash is frozen
in the original provenance.json. Install requirements.txt and run
build_official.py, then make_report.py. Preserve this frozen results folder
and use fresh results subdirectories for reruns. Raw input hashes, selection
rules, excluded imputed records, selected spells, panels, 24 model fits,
coefficients, slopes, bootstrap draws and figures are saved. update_paper.py
records the manuscript integration used in this session; it requires the
earlier manuscript and is not needed to reproduce statistical results.
No PDF was generated.
