# Datasets that a random number generator can reproduce

Some public datasets described as collected from people can be rebuilt, value for value, with a common random number
generator. This repo holds the code to check that yourself.

A match shows how the numbers can be made. It does not show who made them or why, and there can be innocent
explanations, such as replacing values to protect privacy. Nothing here is a claim of fraud or about what any author
knew. None of the dataset authors, paper authors or hospitals has been asked.

## Run

    pip install -r requirements.txt
    python repro_lung.py
    python repro_sleep.py

Each script downloads the dataset, checks it is the same file that was examined, rebuilds the columns and shows the same
code with other seeds for comparison. If the download fails, get the file from the dataset page and pass its path.

## Lung cancer records

[10.17632/wzzxjs8gww.1](https://doi.org/10.17632/wzzxjs8gww.1), described as records of 1,782 patients from four
hospitals in Dhaka.

- 14 of 17 columns, including age, cancer stage, treatment and survival, rebuild for all 1,782 rows from NumPy seed 42.
- The two date columns could not be reproduced.
- The description says the records were collected and anonymized, and "designed to reflect real-world hospital-based
  data collection practices". It does not say they are synthetic.
- A [PLOS One paper](https://doi.org/10.1371/journal.pone.0359406) (October 2026) analyzes the file as real patient
  records. Its authors say they used the public file.

## Sleep disability questionnaire

[10.17632/567km2drbn.1](https://doi.org/10.17632/567km2drbn.1), described as collected from patients with low back pain.

- In the 149-row file, age, sex, height, weight and BMI rebuild for every row from NumPy seed 42.
- The questionnaire answers were not shown to be generated.
- The description does not say these columns are generated. It says "de-identified", so privacy replacement is possible.
- No results paper using the file was found.

## Other work

Screens of published papers for the same thing:
[rngdetect](https://github.com/The-Metascience-Observatory/metascience-observatory-rng-detector) from the Metascience
Observatory, and [Blacklight](https://blacklight.science/posts/papers-report-rng-data/). Neither dataset
above was found in Blacklight's published list or on the Metascience findings page (checked December 29, 2026).
