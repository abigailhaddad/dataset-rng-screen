"""Look closer at every dataset in hits.csv, without a person: the first questions a reviewer would ask.

For each dataset not yet in followups.csv, this downloads its tables again and writes one row:
  exact        columns the scan matched
  follow       other columns that follow the same generator and seed far more closely than luck allows, though not to
               the last digit (sums, ratios, values cut off at a limit, answers built from several draws)
  other_seeds  the same test with other seeds. Should be 0; anything else means the test is not to be trusted here
  copied_rows  rows equal to an earlier row in every column that is not an ID, if there are far more than luck gives
  copied_run   the longest stretch of rows that repeats in the same order
  page_says    words on the dataset page about how the data were made or altered
  papers       papers the page links to, and papers in Europe PMC that mention the dataset

These are leads for a person, not findings. It does not write to the review column of hits.csv.

Run:  python followup.py --site mendeley
"""
import argparse
import csv
import json
import re
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timezone
from functools import lru_cache
from http.client import HTTPException

import numpy as np
import pandas as pd
from scipy.special import ndtri
from scipy.stats import rankdata

import scan
from detector import CONTINUOUS, INTEGER, MIN_ROWS, continuous_stream, integer_stream
from tables import read_tables

FIELDS = ["doi", "title", "date", "generators", "columns", "exact", "follow", "other_seeds", "copied_rows",
          "copied_run", "page_says", "papers", "status"]
EUROPE_PMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
LUCK = 7                 # standard deviations. By luck, 1 in 400 billion at one place; about 100,000 are tried per column
OTHER_SEEDS = (3, 5, 11)
STREAM = 30000
MAX_LABELS = 8
MIN_COPIED = 3
COPIES_OVER_LUCK = 3     # the luck estimate is already far too high, because it asks for only one column to agree
MAX_PAIRS = 200_000
MAX_NAMES = 60
ABOUT_THE_DATA = re.compile(r"[^.]*\b(?:synthetic|simulat|random(?:ly)? generat|computer.generated|artificial(?:ly)? "
                            r"(?:data|generat|creat)|dummy|placeholder|imput|anonymi|de.?identif|pseudonym)[^.]*", re.I)
DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>,;)]+")


# ---- columns that follow the generator ----

@lru_cache(maxsize=64)
def normal_draws(kind, seed, shifted):
    """A generator's output turned into standard normal draws.

    shifted: normals drawn after an odd number of uniforms, which pairs the generator's output differently.
    """
    if not shifted:
        draws = continuous_stream(kind, seed)[:STREAM]
        return np.clip(ndtri(draws), -8, 8) if "uniform" in kind else draws
    if kind == "numpy RandomState normal":
        g = np.random.RandomState(seed)
        g.random_sample()
        return g.standard_normal(STREAM)
    raise ValueError(kind)


def streams(family, seed):
    kinds = [kind for kind in CONTINUOUS if kind.startswith(family) and "exponential" not in kind]
    found = [normal_draws(kind, seed, False) for kind in kinds]
    return found + ([normal_draws("numpy RandomState normal", seed, True)] if family == "numpy RandomState" else [])


def scores(column):
    """The column as one or more sets of scores with mean 0 and length 1: ranks, or one yes/no set per category."""
    numbers = pd.to_numeric(column, errors="coerce")
    if numbers.notna().sum() >= 0.95 * column.notna().sum():
        sets = [rankdata(numbers.fillna(numbers.median()))]
    else:
        labels = column.astype(str).str.strip()
        if labels.nunique() > MAX_LABELS:
            return []
        sets = [(labels == label).to_numpy(float) for label in labels.unique()]
    centered = [s - s.mean() for s in sets]
    return [s / np.linalg.norm(s) for s in centered if np.linalg.norm(s) > 0]


def largest_score(stream, weights, stride):
    """Sum of weights times draws, at the starting point where it is largest. By luck it is a standard normal value."""
    spread = np.zeros((len(weights) - 1) * stride + 1)
    spread[::stride] = weights
    if len(spread) > len(stream):
        return 0.0
    size = len(stream) + len(spread) - 1
    products = np.fft.irfft(np.fft.rfft(stream, size) * np.fft.rfft(spread[::-1], size), size)
    return float(np.abs(products[len(spread) - 1:len(stream)]).max())


def integer_streams(column, family, seed):
    """Whole numbers drawn between the column's own lowest and highest value, as scores."""
    numbers = pd.to_numeric(column, errors="coerce")
    if numbers.isna().any() or (numbers % 1 != 0).any() or not 1 <= np.ptp(numbers) < 2_000_000:
        return []
    found = []
    for kind in INTEGER:
        if kind.startswith(family):
            draws = integer_stream(kind, seed, int(numbers.min()), int(numbers.max()))[:STREAM].astype(float)
            found.append((draws - draws.mean()) / draws.std())
    return found


def follows(column, family, seed, strides):
    if column.notna().sum() < MIN_ROWS or pd.api.types.is_datetime64_any_dtype(column):
        return False
    if column.is_monotonic_increasing or column.is_monotonic_decreasing:   # row numbers and sorted columns
        return False
    sets = scores(column)
    return bool(sets) and any(largest_score(stream, weights, stride) > LUCK
                              for stream in streams(family, seed) + integer_streams(column, family, seed)
                              for weights in sets for stride in strides)


def generator_of(hit):
    """(family, seed, stride) of a row of hits.csv."""
    family, seed = re.match(r"(numpy RandomState|numpy default_rng|python random) .*seed (\d+)$", hit["generator"]).groups()
    stride = re.search(r"stride (\d+)", hit["detail"])
    return family, int(seed), int(stride[1]) if stride else 1


# ---- copied rows ----

def copied_rows(table):
    """(rows equal to an earlier row, longest stretch repeated in order), or (0, 0) if luck could explain them.

    Luck is judged by the column that tells rows apart best: how often do two different rows agree on it?
    """
    n = len(table)
    keep = [i for i in range(table.shape[1]) if 1 < table.iloc[:, i].nunique() < n]
    if n < MIN_ROWS or not keep:
        return 0, 0
    codes = np.column_stack([pd.factorize(table.iloc[:, i].astype(str))[0] for i in keep])
    distinct, result, sizes = np.unique(codes, axis=0, return_inverse=True, return_counts=True)
    result, copies = result.ravel(), n - len(distinct)
    pairs = int((sizes * (sizes - 1) // 2).sum())
    if copies < MIN_COPIED or len(distinct) < 2:
        return 0, 0
    possible = len(distinct) * (len(distinct) - 1) / 2
    agree = min((np.unique(distinct[:, j], return_counts=True)[1] for j in range(len(keep))),
                key=lambda counts: (counts * (counts - 1)).sum())
    chance = ((agree * (agree - 1) / 2).sum() + 1) / (possible + 1)
    if pairs < COPIES_OVER_LUCK * chance * n * (n - 1) / 2:
        return 0, 0
    return copies, longest_run(result) if pairs <= MAX_PAIRS else 0


def longest_run(result):
    rows, best, lengths = defaultdict(list), 0, {}
    for j, value in enumerate(result):
        for i in rows[value]:
            lengths[i, j] = lengths.get((i - 1, j - 1), 0) + 1
            best = max(best, lengths[i, j])
        rows[value].append(j)
    return best


# ---- the dataset page and papers ----

def page(doi):
    return json.loads(scan.fetch(f"{scan.DATACITE}/{doi}", scan.MAX_LIST_BYTES))["data"]


def page_says(dataset):
    text = re.sub(r"<[^>]+>", " ", f"{dataset.title}. {dataset.description}")
    return " / ".join(dict.fromkeys(" ".join(found.split())[:150] for found in ABOUT_THE_DATA.findall(text)))


def europe_pmc(query):
    parameters = urllib.parse.urlencode({"query": query, "format": "json", "resultType": "core", "pageSize": 5})
    return json.loads(scan.fetch(f"{EUROPE_PMC}?{parameters}", scan.MAX_LIST_BYTES))["resultList"]["result"]


def describe(paper):
    notices = [c["type"] for c in (paper.get("commentCorrectionList") or {}).get("commentCorrection", [])
               if re.search("retract|concern|erratum|correct", c.get("type", ""), re.I)]
    where = f"https://doi.org/{paper['doi']}" if paper.get("doi") else f"Europe PMC {paper['id']}"
    return where + (f" ({', '.join(sorted(set(notices)))})" if notices else "")


def papers(dataset, record):
    """Papers the page names, then papers whose text or data links mention the dataset."""
    own = dataset.doi.rpartition(".")[0] if scan.SITES["zenodo"].prefix not in dataset.doi else dataset.doi
    linked = {r["relatedIdentifier"].lower().removeprefix("https://doi.org/")
              for r in record["attributes"]["relatedIdentifiers"] if r["relatedIdentifierType"] in ("DOI", "URL")
              and "Version" not in r["relationType"]}
    linked |= {found.rstrip(".").lower() for found in DOI.findall(dataset.description)}
    linked = sorted(d for d in linked if d.startswith("10.") and not d.startswith((own, *(s.prefix for s in SITES))))
    found = {doi: f"https://doi.org/{doi}" for doi in linked}
    for doi in linked[:5]:
        found.update({doi: describe(paper) for paper in europe_pmc(f'DOI:"{doi}"')[:1]})
    for paper in europe_pmc(f'"{own}"'):
        found.setdefault((paper.get("doi") or paper["id"]).lower(), describe(paper))
    return "; ".join(found.values())


# ---- one dataset ----

SITES = scan.SITES.values()


def look_at_file(name, content, hits):
    """What the tables of one file show. hits: the rows of hits.csv for this file."""
    result = {"columns": 0, "exact": [], "follow": [], "other_seeds": 0, "copied": (0, 0)}
    found = {hit["column"] for hit in hits}
    generators = defaultdict(lambda: {1})
    for hit in hits:
        family, seed, stride = generator_of(hit)
        generators[family, seed].add(stride)
    for sheet, table in read_tables(name, content).items():
        table = table.iloc[:, :scan.MAX_COLUMNS]
        result["columns"] += table.shape[1]
        result["copied"] = max(result["copied"], copied_rows(table))
        for i in range(table.shape[1] if hits else 0):
            label = scan.cell(f"{sheet}: {table.columns[i]}" if name.lower().endswith(".zip") else table.columns[i])
            if label in found:
                result["exact"].append(label)
            elif any(follows(table.iloc[:, i], family, seed, strides) for (family, seed), strides in generators.items()):
                result["follow"].append(label)
            result["other_seeds"] += any(follows(table.iloc[:, i], family, seed, strides) for seed in OTHER_SEEDS
                                         for (family, _), strides in generators.items())
    return result


def names(labels):
    more = len(labels) - MAX_NAMES
    return "; ".join(labels[:MAX_NAMES]) + (f"; and {more} more" if more > 0 else "")


def look_at_dataset(site, doi, hits):
    record = page(doi)
    dataset = scan.parse_record(site, record)
    files, _ = site.list_files(dataset)
    chosen, problems = scan.choose_files(files)
    results = {}
    for name, _, link in chosen:
        content = scan.fetch(link, scan.MAX_FILE_BYTES)
        try:
            with scan.time_limit(scan.SECONDS_PER_FILE):
                results[name] = look_at_file(name, content, [hit for hit in hits if hit["file"] == scan.cell(name)])
        except scan.TimeUp:
            problems.append(f"timeout: {name}")
        except Exception as error:   # a damaged file, or a fault here: say so and go on with the other files
            problems.append(f"{type(error).__name__}: {name}")
    copies = [(name, *r["copied"]) for name, r in results.items() if r["copied"][0]]
    return {"doi": doi, "title": dataset.title, "date": datetime.now(timezone.utc).date().isoformat(),
            "generators": "; ".join(sorted({f"{f}, seed {s}" for f, s, _ in map(generator_of, hits)})),
            "columns": sum(r["columns"] for r in results.values()),
            "exact": names([c for r in results.values() for c in r["exact"]]),
            "follow": names([c for r in results.values() for c in r["follow"]]),
            "other_seeds": sum(r["other_seeds"] for r in results.values()),
            "copied_rows": "; ".join(f"{name}: {rows}" for name, rows, _ in copies),
            "copied_run": max((run for *_, run in copies), default=0),
            "page_says": page_says(dataset), "papers": papers(dataset, record),
            "status": "; ".join(problems) or "done"}


def save(path, row):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if new:
            writer.writerow(FIELDS)
        writer.writerow([short(row[field]) for field in FIELDS])


def short(value):
    text = " ".join(str(value).split())[:3000]
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def run(name, folder):
    """Look at every dataset of one site that has a hit. Returns what went wrong; those are tried again next time."""
    site, waiting = scan.SITES[name], defaultdict(list)
    done = {row["doi"] for row in scan.read_rows(folder / "followups.csv")}
    for hit in scan.read_rows(folder / "hits.csv"):
        if hit["doi"].startswith(site.prefix + "/") and hit["doi"] not in done:
            waiting[hit["doi"]].append(hit)
    wrong = []
    for doi, hits in waiting.items():
        try:
            row = look_at_dataset(site, doi, hits)
        except scan.Refused as error:
            return wrong + [f"stopped at {doi}: {error}"]
        except (scan.Unexpected, OSError, HTTPException, json.JSONDecodeError) as error:
            wrong.append(f"{doi}: {error!r}")
            continue
        save(folder / "followups.csv", row)
        print(f"{doi}: {len(row['exact'].split('; '))} exact, follow: {row['follow'] or 'none'}", flush=True)
    return wrong


def main():
    parser = argparse.ArgumentParser(description="Look closer at the datasets of one site that have a hit.")
    parser.add_argument("--site", choices=scan.SITES, required=True)
    wrong = run(parser.parse_args().site, scan.HERE)
    if wrong:
        raise SystemExit("finished, with problems:\n" + "\n".join(wrong))


if __name__ == "__main__":
    main()
