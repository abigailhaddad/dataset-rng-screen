"""Rewrite the results section of README.md from the files the runs write.

results.json  written by the repro scripts
hits.csv      written by scan.py
checked.csv   written by scan.py
links.json    facts a run cannot establish, each with its source

Run:  python build_readme.py
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = "<!-- results -->", "<!-- /results -->"
# The README names a dataset only once somebody has written what they found in the review column of hits.csv.
UNNAMED = ("unreviewed", "not a match")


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


def rebuilt_section(doi, result, links):
    full = [column for column, count in result["matches"].items() if count == result["rows"]]
    lines = [f"### {plain(result['title'])}", "",
             f"{doi_link(doi)}: {len(full)} of {result['columns']} columns match on all {result['rows']:,} rows, from "
             f"{plain(result['generator'])} seed {result['seed']}. Run `python {result['script']}`.", "",
             "Columns: " + ", ".join(map(plain, full)) + "."]
    for link in links:
        lines += ["", f"{plain(link['text'])} ([source]({link['source']}))"]
    return "\n".join(lines)


def scan_section(checked, hits, rebuilt):
    datasets = {row["doi"] for row in checked}
    if not datasets:
        return ""
    complete = {row["doi"] for row in checked if row["status"] in ("checked", "no tables")}
    columns = sum(int(row["columns"]) for row in checked)
    shown = [row for row in hits if row["doi"] not in rebuilt and row["review"] not in UNNAMED]
    waiting = {row["doi"] for row in hits if row["doi"] not in rebuilt and row["review"] == "unreviewed"}
    lines = ["### From the daily scan", "",
             f"{len(datasets):,} datasets and {columns:,} columns checked as of {max(r['date'] for r in checked)}; "
             f"{len(datasets - complete):,} of the datasets could not be checked in full. "
             f"Besides any above, datasets with a hit waiting for review: {len(waiting):,} (listed in hits.csv)."]
    if shown:
        rows = [[f"[{plain(r['title'])}](https://doi.org/{r['doi']})", plain(r["column"]), r["rows"],
                 plain(r["generator"]), plain(r["review"])] for r in shown]
        lines += ["", table(["Dataset", "Column", "Rows", "Generator", "Review"], rows)]
    return "\n".join(lines)


def results_text(results, links, checked, hits):
    sections = [rebuilt_section(doi, results[doi], links.get(doi, [])) for doi in sorted(results)]
    sections.append(scan_section(checked, hits, results))
    return "\n\n".join(section for section in sections if section)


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
