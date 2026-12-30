# Datasets that a random number generator can reproduce

Some public datasets about patients or study participants have columns that match, row for row, what a random number
generator gives from a common seed. This repo rebuilds the ones below and keeps checking more.

Found with Claude Code. The two datasets written up below were also checked with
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

2,639 datasets and 427,121 columns checked as of 2026-12-30; 284 of the datasets could not be checked in full. Besides any above, 6 passed the checks below and are listed here, and 6 had a hit that did not (every hit is in hits.csv). The code made this list; nobody has read these datasets.

| Dataset | Matching columns | Rows | Generator |
| --- | --- | --- | --- |
| [Effect of Acute Isometric Handgrip Exercise on Working Memory Performance in Young Adults.](https://doi.org/10.17632/fvd5r5w7f8.4) | post\_heart\_rate\_bpm, systolic\_BP\_mmHg, diastolic\_BP\_mmHg | 98 | numpy RandomState normal, seed 42 |
| [Survey Data on AI Access, Training, Perceptions, Usage Intentions, and Critical-Thinking Activities among Vietnamese University Students](https://doi.org/10.17632/kt5md32wd4.1) | Year, FRQ, TRN, POL | 1195 | numpy RandomState uniform weighted choice, seed 1234 |
| [Generative AI Tool Usage, Preferences and Trust Among College Students](https://doi.org/10.17632/n3n4wrjzvm.1) | Age\_Group, Year\_of\_Study, Field\_of\_Study, GenAI\_Usage\_Frequency | 960 | numpy default\_rng uniform weighted choice, seed 42 |
| [Entrepreneurial self-efficacy and innovation capability across experiential, AI-enabled and networked learning in entrepreneurship education](https://doi.org/10.17632/sd8n3t53x9.1) | Gender, Age\_Group, Discipline, AI\_Tool\_Usage | 300 | numpy RandomState uniform weighted choice, seed 123 |
| [Investigating the effect of vertical visual perspective on unethical consumer behavior](https://doi.org/10.6084/m9.figshare.35231917.v1) | risk\_ca, risk\_pu, reality, clarity, imaginability, gender, educa, ai\_exp, human\_likeness, risk\_caught, risk\_punish | 312 | numpy RandomState randint(2 to 5), seed 123; numpy RandomState randint(2 to 6), seed 123; numpy RandomState randint(4 to 7), seed 123; numpy RandomState randint(5 to 7), seed 123; numpy RandomState uniform weighted choice, seed 123; numpy RandomState randint(3 to 6), seed 2024; numpy RandomState randint(2 to 5), seed 2024; numpy RandomState randint(2 to 6), seed 2024; numpy RandomState uniform weighted choice, seed 2024 |
| [Spiritual Leadership, Psychological Safety, AI Anxiety and Employee Adaptive Performance: A Two-Wave Survey Dataset.](https://doi.org/10.6084/m9.figshare.35509990.v1) | AGE, GEN, EDU | 195 | numpy RandomState uniform weighted choice, seed 42 |

<!-- /results -->

## Run

    pip install -r requirements.txt
    python repro_lung.py
    python repro_sleep.py
    python scan.py --site zenodo --datasets 10
    python build_readme.py
    python -m unittest

Each repro script downloads its dataset and rebuilds it. You can also pass the path to a copy you already have.

`lung_cancer_data.ipynb` works out the lung cancer draws from the file itself, with charts. Download the CSV from the
dataset page into this folder first, then `pip install jupyter matplotlib` and run all cells.

## The scan

`scan.py` lists datasets in [Mendeley Data](https://data.mendeley.com), [Zenodo](https://zenodo.org) and
[Figshare](https://figshare.com) whose description mentions patients, participants, students, surveys or the like, newest first, and works back through older
ones. It reads CSV, text, Excel, SPSS, Stata, SAS and R files, and zips of those. It writes `checked.csv` and `hits.csv`.

A hit needs at least 40 rows, 98% of them equal to the generator's output after rounding, and enough distinct values
that luck is not a workable explanation. High correlation alone doesn't count.

Each hit is checked as soon as it is found, and the result goes in the `review` column of `hits.csv`. It passes when
every row of the column matches, at least two columns of the same file do, and neither the title nor the description says
the data is synthetic or simulated. This page names a dataset from the scan only when a hit passed. Those checks are all
code, so a listed dataset is a lead, not proof. Writing `not a match` in the `review` column keeps a hit off.

It tries common seeds in NumPy and Python's `random`, so no hit doesn't mean a dataset is real. It sends one request at
a time to each site, and stops with an error if a site refuses.
