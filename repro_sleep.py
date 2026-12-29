"""Rebuild age, sex, height, weight and BMI in a public dataset from a random number generator.

Dataset: https://doi.org/10.17632/567km2drbn.1
File:    LBP-SDQ_Construct_Validity_35items_N149 (downloaded for you)

Needs:   pip install numpy pandas openpyxl
Run:     python repro_sleep.py                        downloads the file, then checks it
         python repro_sleep.py path/to/the/file.xlsx  checks a copy you already have

Nothing in the file is used to make the values; only the number of rows. The means and spreads below were found by
working backwards from the file. The same code is then run with other seeds as a check that the match is not chance.
The result is saved in results.json.
"""
import hashlib
import io
import json
import sys
import urllib.request

import numpy as np
import pandas as pd

from results import save_result

DOI = "10.17632/567km2drbn.1"
SHA256 = "8a0305595a697c47ab7114c81da4bb3426b04935071b6f06211231b5dffe0403"
SEED, OTHER_SEEDS = 42, range(0, 42)
FILES = "https://data.mendeley.com/public-api/datasets/567km2drbn/files?folder_id=root&version=1"
NAME = "LBP-SDQ_Construct_Validity"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "data-check-script/1.0", "Accept": "*/*"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def download_link():
    links = [f["content_details"]["download_url"] for f in json.loads(fetch(FILES))
             if f["filename"].startswith(NAME) and f["filename"].endswith(".xlsx")]
    if len(links) != 1:
        raise SystemExit(f"expected one file named {NAME}*.xlsx, found {len(links)}")
    return links[0]


def read_file():
    """The workbook's bytes, from the path given or from the dataset page."""
    if len(sys.argv) > 2:
        raise SystemExit("usage: python repro_sleep.py [path/to/file.xlsx]")
    if len(sys.argv) == 2:
        with open(sys.argv[1], "rb") as handle:
            return handle.read()
    return fetch(download_link())


def rebuild(n, seed):
    g = np.random.RandomState(seed)
    age = np.clip(np.round(45 + 11.8 * g.standard_normal(n)), 21, 68)
    sex = np.where(g.random_sample(n) > 0.53, "Male", "Female")
    height, weight = [], []
    for s in sex:
        male = s == "Male"
        height.append(round(g.normal(*((170.5, 5.8) if male else (157.2, 5.2))), 1))
        weight.append(round(g.normal(*((73.8, 8.5) if male else (62.4, 7.8))), 1))
    bmi = np.round(np.array(weight) / (np.array(height) / 100) ** 2, 2)
    return {"age_years": age, "sex": sex, "height_cm": np.array(height), "weight_kg": np.array(weight),
            "bmi_kg_m2": bmi}


def matches(data, values):
    return {column: int((data[column].to_numpy() == value).sum()) for column, value in values.items()}


def main():
    content = read_file()
    if hashlib.sha256(content).hexdigest() != SHA256:
        raise SystemExit("this is not the file that was checked (different SHA-256)")
    data = pd.read_excel(io.BytesIO(content), sheet_name="Data")
    n = len(data)
    found = matches(data, rebuild(n, SEED))
    print(f"seed {SEED}:")
    for column, count in found.items():
        print(f"  {column:10s} {count} of {n} match exactly")
    others = [matches(data, rebuild(n, seed)) for seed in OTHER_SEEDS]
    print("best of seeds 0 to 41:")
    for column in found:
        print(f"  {column:10s} {max(o[column] for o in others)} of {n}")
    print("first five rows, file then rebuilt:")
    columns = list(found)
    print(data[columns].head().to_string(index=False))
    print(pd.DataFrame(rebuild(n, SEED))[columns].head().to_string(index=False))
    save_result(DOI, "repro_sleep.py", "NumPy RandomState", SEED, n, data.shape[1], found)


if __name__ == "__main__":
    main()
