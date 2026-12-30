# Datasets that a random number generator can reproduce

Some public datasets about patients or study participants have columns that match, row for row, what a random number
generator gives from a common seed. This repo rebuilds the ones below and keeps checking more.

Found with Claude Code. The two datasets below were also checked with
[rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) from the Metascience
Observatory, which is the broader tool for this.

A match shows how numbers can be made, not who made them or why.

## Results

This section is written by `build_readme.py` from what the runs found.

<!-- results -->

### Development, Validation and Reliability of Sleep Disability Questionnaire in Individuals with Chronic Low Back Pain: A Data Set

[10.17632/567km2drbn.1](https://doi.org/10.17632/567km2drbn.1): 5 of 41 columns match on all 149 rows, from NumPy RandomState seed 42. Run `python repro_sleep.py`.

Columns: age\_years, sex, height\_cm, weight\_kg, bmi\_kg\_m2.

### A Multi-Hospital Clinical Dataset for Lung Cancer Mortality and Survival Analysis in Dhaka, Bangladesh

[10.17632/wzzxjs8gww.1](https://doi.org/10.17632/wzzxjs8gww.1): 14 of 17 columns match on all 1,782 rows, from NumPy RandomState seed 42. Run `python repro_lung.py`.

Columns: age, gender, hospital, cancer\_stage, family\_history, smoking\_status, bmi, cholesterol\_level, hypertension, asthma, cirrhosis, other\_cancer, treatment\_type, survived.

A PLOS One paper analyzes the file as real patient records. ([source](https://doi.org/10.1371/journal.pone.0359406))

### From the scan

2,501 datasets and 396,887 columns checked as of 2026-12-30; 263 of the datasets could not be checked in full. Besides any above, datasets with a hit waiting for review: 12 (listed in hits.csv).

<!-- /results -->

## Run

    pip install -r requirements.txt
    python repro_lung.py
    python repro_sleep.py
    python scan.py --site zenodo --datasets 10
    python followup.py --site mendeley
    python build_readme.py
    python -m unittest

Each repro script downloads its dataset and rebuilds it. You can also pass the path to a copy you already have.

`lung_cancer_data.ipynb` works out the lung cancer draws from the file itself, with charts. Download the CSV from the
dataset page into this folder first, then `pip install jupyter matplotlib` and run all cells.

## The scan

`scan.py` lists datasets in [Mendeley Data](https://data.mendeley.com), [Zenodo](https://zenodo.org) and
[Figshare](https://figshare.com) whose description mentions patients, participants, students, surveys or the like, newest first, and works back through older
ones. It reads CSV, text, Excel, SPSS, Stata, SAS and R files, and zips of those. It writes `checked.csv` and `hits.csv`.

A hit is a lead that nobody has reviewed, not proof. It needs at least 40 rows, 98% of them equal to the generator's
output after rounding, and enough distinct values that luck is not a workable explanation. High correlation alone
doesn't count. This page names a dataset from the scan only after someone replaces `unreviewed` in the `review` column
of `hits.csv` with what they found (`not a match` keeps it off).

After each scan, `followup.py` looks closer at the datasets with new hits and writes `followups.csv`: which other columns
follow the same generator without matching exactly, whether other seeds do the same (they should not), whether rows are
copies of other rows, what the dataset page says about how the data were made, and which papers use the dataset. Those
are leads too. A person still has to read the page and the paper and fill in `review`.

It tries common seeds in NumPy and Python's `random`, so no hit doesn't mean a dataset is real. It sends one request at
a time to each site, and stops with an error if a site refuses.
