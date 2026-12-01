STANDALONE WBES POSITIVE-SHARE REPLICATION

Purpose
Reproduce the exact mean positive reported payment share for the paper's
economic-magnitude paragraph, distinguishing it from the separately filtered
positive-share regression sample. No larger project archive is required.

Contents
data/wbes_share_source.dta and .csv
    195,047 harmonized interview records with the fields needed to reconstruct
    both estimation samples: original row index, country, year, market identifier,
    valid-market flag, employment, log employment and reported payment share.
data/wbes_share_analysis.dta and .csv
    The exact 141,383-row primary sample, its original weights, secondary-sample
    inclusion and secondary weights. Used for independent row/weight verification.
scripts/reproduce.do
    Stata 14+ script reconstructing samples and weights from source DTA and
    calculating means. No user-written Stata packages are needed.
scripts/reproduce.py
    Python script independently reconstructing both samples from source DTA,
    verifying every retained row and weight, and checking all reported means.
mean_positive_share_results.json
    Reference values, source hashes and source archive version.
results/
    Verified Python results. The Stata script writes its log, DTA and CSV here.
suggested_sentence.tex
    Suggested manuscript wording. No manuscript changes are made by the scripts.

Run in Stata
1. Unzip the package.
2. Set Stata's working directory to the extracted WBES_positive_share_replication
   folder (the folder containing data/ and scripts/).
3. Run: do "scripts/reproduce.do"
Alternatively pass that directory as the do-file's first argument, for example:
do "C:/Research/WBES_positive_share_replication/scripts/reproduce.do" "C:/Research/WBES_positive_share_replication"

Run in Python
From the package root:
python -m pip install -r requirements.txt
python scripts/reproduce.py
The script locates its data relative to itself; no absolute paths require editing.

Expected results
Primary sample: 141,383 observations in 116 countries; 15,097 positive responses.
Weighted mean among positive responses: 8.808219878909924% of annual sales.
Weighted overall mean: 1.2027762651729736%.
Weighted zero fraction: 0.8634484286600455.

Secondary positive-share regression sample: 12,927 observations in 68 countries.
Weighted mean: 9.071737201107895% of annual sales.

Sample and weighting rules
Start from valid-market interviews with nonmissing share, log employment,
country, market and year. Repeatedly retain cells with at least five complete
observations and countries with at least 30. The secondary sample restricts to
positive shares before applying those filters. Each resulting estimation sample
gives every country equal total analytical weight. For the primary sample's
positive conditional mean, retain its original weights and normalize over positive
observations only; do not re-equalize the positive subset's country totals.

Provenance and scope
These are targeted extracts of the project's existing HARMONIZED Enterprise
Surveys microdata, converted to Stata format. They are not the original full
country-by-country World Bank DTA releases. The conversion preserves numerical
values exactly. The original harmonization, source survey files and other paper
analyses are outside this focused package. It is standalone for reconstruction
of the payment-share samples and calculation of their descriptive means, not
replication of every result in the paper or raw-data harmonization.

Shares concern establishments 'like this one', not verified own-firm payments.
Weights are analytical, not survey-population weights. Percent means percent of
annual sales; the source variable is on a 0--100 scale.

Validation
Python successfully reconstructs both samples, matches included reference rows
and weights and reproduces the reported values. DTA conversion was round-trip
checked for exact numerical equality. Stata is not installed in the preparation
environment, so the do-file has not been executed here; its assertions check
sample sizes and numerical results when run in Stata.
