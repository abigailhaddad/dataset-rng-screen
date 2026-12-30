"""Add the rows that several scans wrote in folders of their own to checked.csv and hits.csv.

A dataset that checked.csv already has is left out, so running this twice adds nothing twice. A dataset checked again
keeps the hits, and their reviews, that hits.csv already has.

Run:  python merge.py results
"""
import sys
from pathlib import Path

from scan import CHECKED_FIELDS, HERE, HITS_FIELDS, checked_dois, read_rows, save


def merge(source, target):
    folders = sorted(path for path in source.iterdir() if path.is_dir())
    if not folders:
        raise SystemExit(f"no results in {source}")
    for folder in folders:
        known = checked_dois(target)

        def new_rows(name, fields):
            return [[row[field] for field in fields] for row in read_rows(folder / name) if row["doi"] not in known]
        found = {(row["doi"], row["file"], row["column"]) for row in read_rows(target / "hits.csv")}
        checked, hits = new_rows("checked.csv", CHECKED_FIELDS), new_rows("hits.csv", HITS_FIELDS)
        hits = [hit for hit in hits if (hit[0], hit[2], hit[3]) not in found]
        save(target, checked, hits)
        print(f"{folder.name}: {len(checked)} datasets, {len(hits)} hits added")


if __name__ == "__main__":
    merge(Path(sys.argv[1]), HERE)
