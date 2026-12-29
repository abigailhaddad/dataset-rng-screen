"""Rebuild 14 of the 17 columns in a public lung cancer dataset from a random number generator.

Dataset: https://doi.org/10.17632/wzzxjs8gww.1
File:    Lung Cancer Dataset.csv (downloaded for you)

Needs:   pip install numpy pandas
Run:     python repro_lung.py                       downloads the file, then checks it
         python repro_lung.py path/to/the/file.csv  checks a copy you already have

Only the number of rows is taken from the file. The ranges, category orders and percentages below were found by working
backwards from it. The columns are drawn one after another from a single run of the generator, with nothing skipped.
The same code is then run with other seeds as a check that the match is not chance.
The result is saved in results.json.

Not rebuilt: diagnosis_date and end_treatment_date. Not tested: id (1, 2, 3...) and country (always Bangladesh).
"""
import hashlib
import io
import json
import sys
import urllib.request

import numpy as np
import pandas as pd

from results import save_result

DOI = "10.17632/wzzxjs8gww.1"
SHA256 = "369b62dbb6c45693814af70ab7c2452c5117fca790c938ad4b80ca127cf63927"
SEED, OTHER_SEEDS = 42, [s for s in range(1000) if s != 42]
FILES = "https://data.mendeley.com/public-api/datasets/wzzxjs8gww/files?folder_id=root&version=1"
NAME = "Lung Cancer Dataset.csv"

HOSPITALS = ["National Institute of Cancer Research & Hospital, Dhaka", "Evercare Hospital Dhaka",
             "United Hospital Limited, Dhaka", "Square Hospital Ltd., Dhaka"]
STAGES = ["Stage I", "Stage II", "Stage III", "Stage IV"]
SMOKING = ["Current Smoker", "Former Smoker", "Never Smoked", "Passive Smoker"]
TREATMENTS = ["Surgery", "Chemotherapy", "Radiation", "Combined"]
SURVIVAL_CHANCE = {"Stage I": 0.85, "Stage II": 0.70, "Stage III": 0.45, "Stage IV": 0.20}


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "data-check-script/1.0", "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def download_link():
    links = [f["content_details"]["download_url"] for f in json.loads(fetch(FILES)) if f["filename"] == NAME]
    if len(links) != 1:
        raise SystemExit(f"expected one file named {NAME}, found {len(links)}")
    return links[0]


def read_file():
    """The file's bytes, from the path given or from the dataset page."""
    if len(sys.argv) > 2:
        raise SystemExit("usage: python repro_lung.py [path/to/file.csv]")
    if len(sys.argv) == 2:
        with open(sys.argv[1], "rb") as handle:
            return handle.read()
    return fetch(download_link())


def rebuild(n, seed):
    g = np.random.RandomState(seed)

    def yes(chance):
        return g.choice(["Yes", "No"], n, p=[chance, 1 - chance])

    out = {}
    out["age"] = g.randint(25, 90, n)
    out["gender"] = g.choice(["Male", "Female"], n)
    out["hospital"] = g.choice(HOSPITALS, n)
    out["cancer_stage"] = g.choice(STAGES, n, p=[0.25, 0.30, 0.25, 0.20])
    out["family_history"] = yes(0.35)
    out["smoking_status"] = g.choice(SMOKING, n, p=[0.35, 0.25, 0.30, 0.10])
    out["bmi"] = np.round(g.uniform(16, 35, n), 1)
    out["cholesterol_level"] = g.randint(140, 320, n)
    out["hypertension"] = yes(0.40)
    out["asthma"] = yes(0.25)
    out["cirrhosis"] = yes(0.10)
    out["other_cancer"] = yes(0.15)
    out["treatment_type"] = g.choice(TREATMENTS, n)
    chance = np.array([SURVIVAL_CHANCE[stage] for stage in out["cancer_stage"]])
    out["survived"] = np.where(g.random_sample(n) < chance, "Yes", "No")
    return out


def matches(data, values):
    return {column: int((data[column].to_numpy() == value).sum()) for column, value in values.items()}


def main():
    content = read_file()
    if hashlib.sha256(content).hexdigest() != SHA256:
        raise SystemExit("this is not the file that was checked (different SHA-256)")
    data = pd.read_csv(io.BytesIO(content))
    n = len(data)
    found = matches(data, rebuild(n, SEED))
    others = [matches(data, rebuild(n, seed)) for seed in OTHER_SEEDS]
    print(f"{n} rows. Values that match exactly: seed {SEED}, then the best of {len(OTHER_SEEDS)} other seeds")
    for column, count in found.items():
        print(f"  {column:18s} {count:5d} {max(o[column] for o in others):6d}")
    print("first five rows, file then rebuilt:")
    columns = ["age", "gender", "cancer_stage", "bmi", "cholesterol_level", "treatment_type", "survived"]
    print(data[columns].head().to_string(index=False))
    print(pd.DataFrame(rebuild(n, SEED))[columns].head().to_string(index=False))
    save_result(DOI, "repro_lung.py", "NumPy RandomState", SEED, n, data.shape[1] - 1, found)   # - 1: the row id is not counted


if __name__ == "__main__":
    main()
