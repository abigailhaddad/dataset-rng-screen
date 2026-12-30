"""Rewrite the results section of README.md from the files the runs write.

results.json  written by the repro scripts
hits.csv      written by scan.py
checked.csv   written by scan.py
links.json    facts a run cannot establish, each with its source

Run:  python build_readme.py
"""
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = "<!-- results -->", "<!-- /results -->"
# scan.py writes "passed" or why not in the review column of hits.csv. The README names only datasets with a passed hit.
PASSED = "passed"
TAG = re.compile(r"</?[a-zA-Z]+>")   # some titles hold HTML tags
SEED = re.compile(r"(?:\(\d+ to \d+\))?, seed (\d+)$")
HEADER = ["Dataset", "Matching columns", "Rows", "Generator", "Rebuild it"]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def plain(text):
    """Text from a dataset, made safe to put in Markdown."""
    text = " ".join(str(text).split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return "".join("\\" + c if c in "\\`*_[]|~#!$@" else c for c in text)


def doi_link(doi):
    return f"[{doi}](https://doi.org/{doi})"


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def dataset_link(title, doi):
    return f"[{plain(TAG.sub('', title))}](https://doi.org/{doi})"


def rebuilt_row(doi, result):
    full = [column for column, count in result["matches"].items() if count == result["rows"]]
    return [dataset_link(result["title"], doi),
            f"{len(full)} of {result['columns']}: " + ", ".join(map(plain, full)), f"{result['rows']:,}",
            f"{plain(result['generator'])}, seed {result['seed']}", f"`python {result['script']}`"]


def listed_datasets(hits):
    """doi -> its hits that passed."""
    listed = {}
    for row in hits:
        if row["review"] == PASSED:
            listed.setdefault(row["doi"], []).append(row)
    return listed


def generator_names(generators):
    """The kinds of draw and the seeds, each once. The full list is in hits.csv."""
    kinds = dict.fromkeys(SEED.sub("", generator) for generator in generators)
    seeds = dict.fromkeys(found[1] for found in map(SEED.search, generators) if found)
    return f"{'; '.join(kinds)}, seed {' and '.join(seeds)}"


def scanned_row(doi, rows):
    columns = list(dict.fromkeys(row["column"] for row in rows))
    return [dataset_link(rows[0]["title"], doi), plain(", ".join(columns)),
            f"{max(int(row['rows']) for row in rows):,}", plain(generator_names([row["generator"] for row in rows])), ""]


def results_text(results, links, checked, hits):
    """One table of every dataset the page names, then what it says about them."""
    listed = {doi: rows for doi, rows in listed_datasets(hits).items() if doi not in results}
    lines = [table(HEADER, [rebuilt_row(doi, results[doi]) for doi in sorted(results)]
                   + [scanned_row(doi, rows) for doi, rows in listed.items()])]
    for doi in sorted(links):
        for link in links[doi]:
            lines += ["", f"{dataset_link(results[doi]['title'], doi)}: {plain(link['text'])} "
                          f"([source]({link['source']}))"]
    datasets = {row["doi"] for row in checked}
    if datasets:
        complete = {row["doi"] for row in checked if row["status"] in ("checked", "no tables")}
        columns = sum(int(row["columns"]) for row in checked)
        others = {row["doi"] for row in hits} - set(listed) - set(results)
        lines += ["", f"{len(datasets):,} datasets and {columns:,} columns scanned as of "
                      f"{max(row['date'] for row in checked)}; {len(datasets - complete):,} of the datasets could not "
                      f"be checked in full. {len(others):,} more had a hit that did not pass the checks below (every "
                      "hit is in hits.csv). Datasets with no script were listed by the code, and nobody has read them."]
    return "\n".join(lines)


def replace_results(readme, text):
    if readme.count(START) != 1 or readme.count(END) != 1 or readme.index(START) > readme.index(END):
        raise SystemExit(f"README.md needs one {START} followed by one {END}")
    before, rest = readme.split(START)
    return f"{before}{START}\n\n{text}\n\n{END}{rest.split(END)[1]}"


def build(folder):
    text = results_text(read_json(folder / "results.json"), read_json(folder / "links.json"),
                        read_csv(folder / "checked.csv"), read_csv(folder / "hits.csv"))
    path = folder / "README.md"
    path.write_text(replace_results(path.read_text(encoding="utf-8"), text), encoding="utf-8")


if __name__ == "__main__":
    build(HERE)
