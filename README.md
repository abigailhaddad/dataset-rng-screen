# Datasets that a random number generator can reproduce

Two public datasets described as collected from patients can be rebuilt, value for value, from NumPy seed 42.

Found with Claude Code and checked with
[rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) from the Metascience
Observatory.

## Run

    pip install -r requirements.txt
    python repro_lung.py
    python repro_sleep.py

Each script downloads the dataset and rebuilds it. You can also pass the path to a copy you already have.

## Lung cancer records

[10.17632/wzzxjs8gww.1](https://doi.org/10.17632/wzzxjs8gww.1): 1,782 patients from four hospitals in Dhaka.

14 of 17 columns, including age, cancer stage, treatment and survival, match on every row. The two date columns don't.
A [PLOS One paper](https://doi.org/10.1371/journal.pone.0359406) analyzes the file as real patient records.

## Sleep disability questionnaire

[10.17632/567km2drbn.1](https://doi.org/10.17632/567km2drbn.1): patients with low back pain.

Age, sex, height, weight and BMI match on all 149 rows.

A match shows how numbers can be made, not who made them or why.
