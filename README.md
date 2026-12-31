# Datasets that a random number generator can reproduce

Some public datasets about patients or study participants have columns that match, row for row, what a random number
generator gives from a common seed. This repo lists the ones found so far and keeps checking more.

Found with Claude Code. The lung cancer and sleep datasets were also checked with
[rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) from the Metascience
Observatory, which is the broader tool for this.

A match shows how numbers can be made, not who made them or why.

## Results

This section is written by `build_readme.py` from what the runs found.

<!-- results -->

| Dataset | Matching columns | Rows | Generator |
| --- | --- | --- | --- |
| [Development, Validation and Reliability of Sleep Disability Questionnaire in Individuals with Chronic Low Back Pain: A Data Set](https://doi.org/10.17632/567km2drbn.1) | 5 of 41: age\_years, sex, height\_cm, weight\_kg, bmi\_kg\_m2 | 149 | NumPy RandomState, seed 42 |
| [A Multi-Hospital Clinical Dataset for Lung Cancer Mortality and Survival Analysis in Dhaka, Bangladesh](https://doi.org/10.17632/wzzxjs8gww.1) | 14 of 17: age, gender, hospital, cancer\_stage, family\_history, smoking\_status, bmi, cholesterol\_level, hypertension, asthma, cirrhosis, other\_cancer, treatment\_type, survived | 1,782 | NumPy RandomState, seed 42 |
| [Effect of Acute Isometric Handgrip Exercise on Working Memory Performance in Young Adults.](https://doi.org/10.17632/fvd5r5w7f8.4) | post\_heart\_rate\_bpm, systolic\_BP\_mmHg, diastolic\_BP\_mmHg | 98 | numpy RandomState normal, seed 42 |
| [Survey Data on AI Access, Training, Perceptions, Usage Intentions, and Critical-Thinking Activities among Vietnamese University Students](https://doi.org/10.17632/kt5md32wd4.1) | Year, FRQ, TRN, POL | 1,195 | numpy RandomState uniform weighted choice, seed 1234 |
| [Generative AI Tool Usage, Preferences and Trust Among College Students](https://doi.org/10.17632/n3n4wrjzvm.1) | Age\_Group, Year\_of\_Study, Field\_of\_Study, GenAI\_Usage\_Frequency | 960 | numpy default\_rng uniform weighted choice, seed 42 |
| [Entrepreneurial self-efficacy and innovation capability across experiential, AI-enabled and networked learning in entrepreneurship education](https://doi.org/10.17632/sd8n3t53x9.1) | Gender, Age\_Group, Discipline, AI\_Tool\_Usage | 300 | numpy RandomState uniform weighted choice, seed 123 |
| [Investigating the effect of vertical visual perspective on unethical consumer behavior](https://doi.org/10.6084/m9.figshare.35231917.v1) | risk\_ca, risk\_pu, reality, clarity, imaginability, gender, educa, ai\_exp, human\_likeness, risk\_caught, risk\_punish | 312 | numpy RandomState randint; numpy RandomState uniform weighted choice, seed 123 and 2024 |
| [Spiritual Leadership, Psychological Safety, AI Anxiety and Employee Adaptive Performance: A Two-Wave Survey Dataset.](https://doi.org/10.6084/m9.figshare.35509990.v1) | AGE, GEN, EDU | 195 | numpy RandomState uniform weighted choice, seed 42 |
| [Digital financial literacy and financial resilience among gastronomic entrepreneurs in the Chiclayo district, Peru](https://doi.org/10.6084/m9.figshare.33312225.v2) | dataset\_respuestas\_sin\_identificadores.csv: age\_category, dataset\_respuestas\_sin\_identificadores.csv: gender, dataset\_respuestas\_sin\_identificadores.csv: education, dataset\_respuestas\_sin\_identificadores.csv: business\_tenure, dataset\_respuestas\_sin\_identificadores.csv: formality, dataset\_respuestas\_sin\_identificadores.csv: age\_code, dataset\_respuestas\_sin\_identificadores.csv: gender\_code, dataset\_respuestas\_sin\_identificadores.csv: education\_code, dataset\_respuestas\_sin\_identificadores.csv: tenure\_code, dataset\_respuestas\_sin\_identificadores.csv: formality\_code | 179 | numpy RandomState uniform weighted choice, seed 42 |
| [Deep learning-based visual feature recognition for chronic diabetic foot ulcers: source data and analysis code](https://doi.org/10.6084/m9.figshare.34922664.v1) | Camera\_Model, Distance\_cm, BMI, SBP\_mmHg, DBP\_mmHg | 1,129 | numpy default\_rng uniform weighted choice; numpy default\_rng uniform; numpy default\_rng normal, seed 42 |
| [Dataset](https://doi.org/10.6084/m9.figshare.34295775.v1) | Age, Farm\_Size, Cooperative\_Membership, Government\_Programs | 374 | numpy RandomState randint; numpy RandomState uniform; numpy RandomState randint choice of 2, seed 42 |
| [AI evaluative judgement](https://doi.org/10.6084/m9.figshare.33512452.v1) | Q6, Q9 | 1,264 | numpy RandomState uniform weighted choice, seed 42 |
| [Uganda CBC vs Old Curriculum: Student Performance Dataset (2023-2025)](https://doi.org/10.17632/vm8v7f8ygy.1) | district, school\_type, curriculum, class\_level, exam\_year, subject, gender, teaching\_method | 500 | numpy RandomState randint choice of 6; numpy RandomState randint choice of 2; numpy RandomState randint; numpy RandomState randint choice of 7, seed 42 |
| [Instagram Political Engagement Among Indian Gen Z: Survey Dataset (Tier 1 Cities of South India)](https://doi.org/10.17632/x58khyw3tf.1) | City, Gender, Age, Household\_Income, Instagram\_Daily\_Usage | 600 | numpy RandomState uniform weighted choice; numpy RandomState normal, seed 42 |
| [AI EVALUATIVE JUDGEMENT](https://doi.org/10.17632/yrpbchvy5f.1) | Q6, Q9 | 1,264 | numpy RandomState uniform weighted choice, seed 42 |
| [Predictors of Functional Improvement after Transurethral Resection of the Prostate in Men with Detrusor Underactivity and Bladder Outlet Obstruction: A Prospective Cohort Study Dataset](https://doi.org/10.6084/m9.figshare.33399334.v1) | Age years, BMI kg m2, Symptom duration months, Postop Na mmol L, Postop K mmol L | 50 | numpy default\_rng normal, seed 9 |
| [Excel sheet Of TURP in UAB](https://doi.org/10.6084/m9.figshare.33317877.v1) | Age years, BMI kg m2, Symptom duration months, Postop Na mmol L, Postop K mmol L | 50 | numpy default\_rng normal, seed 9 |
| [DATA SET](https://doi.org/10.6084/m9.figshare.33273996.v1) | Sex, Age\_Group, Tenure, Sector, Firm\_Size, Formality | 400 | numpy RandomState uniform weighted choice, seed 42 |
| [Cognitive Assessment Questionnaire Dataset](https://doi.org/10.17632/m2b8563ks5.1) | Distractibility\_Category, False\_Triggering\_Category | 1,399 | numpy RandomState randint choice of 3; numpy RandomState randint choice of 2, seed 42 |
| [Survey Data on Household Waste Segregation Awareness, Practices, and Challenges in Bangladesh](https://doi.org/10.17632/nn97jtx4xd.1) | Q1\_Familiar, Q2\_Currently\_Separate, Q4\_More\_Likely\_If\_Bins, Q5\_Biggest\_Challenge, Q6\_Bins\_Help\_Identify | 80 | numpy RandomState uniform weighted choice, seed 42 |
| [From Emotion to Error: How Physiological Arousal Drives Emergency Decision Failure in Virtual Mining](https://doi.org/10.17632/f5v4b473r3.1) | E, M, SPB\_peace, DPB\_peace, HR\_peace, SC\_peace | 1,000 | numpy RandomState uniform weighted choice; numpy RandomState normal, seed 123 and 42 |

[A Multi-Hospital Clinical Dataset for Lung Cancer Mortality and Survival Analysis in Dhaka, Bangladesh](https://doi.org/10.17632/wzzxjs8gww.1): A PLOS One paper analyzes the file as real patient records. ([source](https://doi.org/10.1371/journal.pone.0359406))

8,375 datasets and 1,473,504 columns scanned as of 2026-12-31; 1,040 of the datasets could not be checked in full. 20 more had a hit that did not pass the checks below (every hit is in hits.csv).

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
every row of the column matches, at least two columns of the same file do, and neither the title, the description nor a
readme or codebook text file says the data is synthetic, simulated, dummy or randomly generated. Columns a study would
randomise on purpose, such as group or order, don't count. This page names a dataset from the scan only when a hit
passed. Those checks are all code. `python scan.py --recheck` downloads every dataset found so far, including the two with their
own scripts, and checks it again.

It tries common seeds in NumPy and Python's `random`, so no hit doesn't mean a dataset is real. It sends one request at
a time to each site, and stops with an error if a site refuses.
