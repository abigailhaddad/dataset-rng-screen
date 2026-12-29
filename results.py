"""Record what a repro script found in results.json. build_readme.py reads it."""
import html
import json
import urllib.request
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results.json"


def dataset_title(doi):
    request = urllib.request.Request(f"https://api.datacite.org/dois/{doi}",
                                     headers={"User-Agent": "dataset-rng-screen/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return html.unescape(json.load(response)["data"]["attributes"]["titles"][0]["title"])


def save_result(doi, script, generator, seed, rows, columns, matches):
    """matches: column -> number of rows that match. columns: how many the table has."""
    saved = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    saved[doi] = {"title": dataset_title(doi), "script": script, "generator": generator, "seed": seed, "rows": rows,
                  "columns": columns, "matches": matches}
    RESULTS.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
