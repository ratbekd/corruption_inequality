# Electricity outages, supply lost and corruption

This module reproduces every electricity result in the paper (version 20 and its supplement,
not included in this repository):
Tables 3, 4 and 5, Supplementary Tables S3 to S6, Sections 3.3 and 3.4, and Supplementary
Sections S3, S3.1, S3.2 and S3.3.

The code is complete. One input file cannot be shipped, because the World Bank's terms do not
allow redistribution. Users download it free of charge, as described below.

## The external input

| Item | Value |
|---|---|
| File used by the code | `WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta` (Stata 14+ format) |
| Size | 1,908,951,970 bytes |
| SHA-256 | `d3f67cb3dae1885881ebda1491488234b268bd2c8de032e7e95bde8185d2d0ac` |
| Dataset | World Bank Enterprise Surveys, standardized cross-country data, 2006–2025 (release of 11 November 2026) |
| Where | Enterprise Surveys data portal, <https://www.enterprisesurveys.org/en/survey-datasets>, "Standardized data" (cross-country, all countries) |
| Access | Free; requires a registered Enterprise Surveys account (register at <https://login.enterprisesurveys.org>) and acceptance of the data-use terms |

The version used in the paper came in this ZIP archive:

| Archive | Bytes | SHA-256 |
|---|---|---|
| `Standardized-Surveys-Database-Global-Methodology.zip` | 153,228,630 | `8cbaf9009bad6ead5f8c10a2e4a87ee34695aa777c7cb9be37701bd6a964da37` |
| Contents: `WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta` and `Notes on Standardized Dataset.pdf` | | |

Browsers may rename a repeated download, and the archive may arrive inside another ZIP; the
archive names do not matter. Unzip the archive and give the code the `.dta` file in one of three ways, checked in this order:

1. `python scripts/run_all.py --raw /path/to/WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta`
2. set the environment variable `WBES_STANDARDIZED_DTA` to the file's path;
3. copy the file into `modules/electricity_outages/input/`.

The code checks the file's SHA-256. The World Bank updates the standardized file from time to
time. If the portal now serves a later version, the code warns and still runs, but estimates will
differ slightly from the manuscript and `verify.py` will report the differences. The World Bank
can supply earlier versions on request.

Manuscript versions up to v19 used the earlier 26 October 2026 release
(`New_Comprehensive_October_26_2026.dta`, 1,502,372,693 bytes, SHA-256
`1d777aae8c382030773a57d53cdded3615eb71fec89580b6e965d2b1baf87b88`). Version 20 uses the
11 November 2026 release above. The later release spells some economy names differently (for
example `Southafrica` and `Cote d'Ivoire`) and dates a few surveys differently, so six of the 289
harmonized economy–waves have no match in it (Albania, Croatia and Nigeria 2009, Armenia 2019,
and Poland and the Slovak Republic 2024). The name map and ISO crosswalk cover both releases, so
the code runs on either; `verify.py` checks the v20 numbers.

The code reads 17 variables: `idstd country sector_MS a3ax c3 c5 c6 c7 c8 c9a c10 c11 d2 f2 j7a
j30f l1`. On first use it stores this subset in `work/` (about 50 MB), so later runs are fast.

## How to run

From the package root, as part of the full replication:

```
python reproduce_all.py --wbes-standardized /path/to/WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta
```

Without the file, `reproduce_all.py` reports the electricity step as skipped and runs the rest.

Or run this module alone:

```
cd modules/electricity_outages/scripts
python run_all.py --raw /path/to/WBES-Combined-Standardized-Surveys-Database-Global-Methodology_November_11_2026.dta
```

`run_all.py` runs `s1` to `s4` and then `verify.py`. Each script also runs on its own. The whole
module takes about 4–5 minutes on one core, including the first read of the large file. It
uses the package's estimator (`expanded_analysis/firm_panel_expansion/estimators.py`) and two
inputs that the package already ships:
`modules/official_pip_results/official_pip/inputs/pip.csv` (Poverty and Inequality Platform, for
GDP per capita) and `modules/official_pip_results/official_pip/reference_inputs/wgi_cc_2026.csv`
(Worldwide Governance Indicators). The payment contrasts in Table 4 are read from
`expanded_analysis/firm_panel_expansion/hurdle_bootstrap/reproduce_results.json`, which the
package's `hurdle_moments` step writes.

Tested with Python 3.12 and 3.13, pandas 2.2.3 and 3.0, numpy 2.3 and scipy 1.17.

## Scripts and the results they reproduce

The manuscript writes the share of supply lost as λ. The code calls it `phi` (and `phi_ops` for
λ^ops, `phi_pp` for 100λ).

| Script | Reproduces | Main output in `results/` |
|---|---|---|
| `make_survey_list.py` | The list of 289 economy–waves in the payment analysis, used to define the harmonized sample (283 surveys in 119 countries match the standardized file) | `inputs/paper_economy_waves.csv` (shipped) |
| `s1_outage_gradients.py` | Table 3; Table S3; the leave-one-country-out range in Section S3; generator ownership in Section 3.3 | `s1_outage_gradients.csv`, `s1_leave_one_out.csv`, `s1_loss_by_size_class.csv` |
| `s2_supply_lost_and_reliance.py` | Table S4 and Section S3.1 (λ and λ^ops, their distribution, the loss-to-λ ratio, the size interaction); the exposure paragraph in Section 3.3; Table 4 and the 10-versus-50-employee contrasts; the scenario counts in Table S1 | `s2_supply_lost_models.csv`, `s2_supply_lost_descriptives.csv`, `s2_reliance_conversions.csv`, `s2_contrasts.json` |
| `s3_location_corruption.py` | Table S5 and Section S3.2, including the Holm-adjusted p-values; the summary in Section 3.4 | `s3_location_corruption_models.csv`, `s3_location_corruption_holm.csv` |
| `s4_national_corruption.py` | Table 5 and Section 3.4; Table S6 and Section S3.3 (country–wave corruption measures, ISO matching, PIP GDP interpolation, between- and within-country models with and without log GDP, per-SD scaling, Holm adjustment) | `s4_table5.csv`, `s4_national_models.csv`, `s4_national_measures.csv`, `s4_holm_supply_lost.csv`, `s4_country_codes.csv` |
| `verify.py` | Compares every output with `reference_results/` and checks 84 values printed in the manuscript | exit code 0 when all pass |
| `common.py` | Shared code: input location and checks, sample construction, estimation wrapper, Holm adjustment | |

Each script also writes a `*_design.json` file that records its sample, effects and inference.

## Sample construction (all scripts)

- Surveys: waves from 2009. The harmonized sample keeps the economy–waves used in the payment
  analysis (`inputs/paper_economy_waves.csv`); the all-surveys sample keeps every survey.
- Economy names in the standardized file are mapped to the payment-sample spelling with
  `common.NAME_MAP` (six names in the 11 November 2026 release, such as `Southafrica` and `DRC`;
  the map also keeps the spellings of the earlier 26 October 2026 release).
- Cells: country × location (`a3ax`) × broad sector (`sector_MS`) × wave, with at least five
  establishments per cell and 30 per country.
- Weights and inference: equal total weight per country; country-clustered CR1 standard errors with
  t(G−1) critical values; confidence intervals only with at least 20 countries.
- Outage variables: `c6` (any outage), `c7` (outages per month), `c8` (hours per outage), `c10`
  (generator), `c11` (share of electricity from a generator), `c9a` (losses as a % of sales).
  λ = min{1, c7 × c8 / 730}; λ^ops = min{1, c7 × c8 / (4.33 × f2)}.

## National corruption measures (`s4`)

- Corruption is signed so that higher means more corruption: minus the WGI Control of Corruption
  estimate for the survey year; country–wave means of `j30f` (obstacle rating, 0–4) and `j7a`
  (informal payment share); and the country–wave share of electrical-connection applicants
  (`c3` = 1) asked for a payment (`c5`), where at least ten applicants answered.
- ISO codes: exact matches to WGI country names, plus `inputs/iso_manual_matches.csv`, which gives
  manual ISO codes for economy names that differ from the WGI list (14 of them occur in the
  11 November 2026 release; the file also keeps entries for spellings of the earlier release).
  The script stops if any economy is left unmatched.
- GDP per capita: `reporting_gdp` from the national rows of `pip.csv`, interpolated log-linearly
  within each country between PIP survey years and held at the nearest value up to three years
  outside them. Models with and without the control use the same establishments.

## Notes

- In `s3`, each location measure uses respondents in the other broad sector of the same location
  only, so the measure never includes the establishment's own cell. An earlier version that only
  excluded the establishment itself was discarded, as Section S3.2 discloses.
- `verify.py` checks rounded manuscript values. A failure after a change to the input file shows
  which reported numbers would change.
