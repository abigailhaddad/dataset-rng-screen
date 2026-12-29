"""Add the rows that several scans wrote in folders of their own to checked.csv and hits.csv.

A dataset that checked.csv already has is left out, so running this twice adds nothing twice.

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
        checked, hits = new_rows("checked.csv", CHECKED_FIELDS), new_rows("hits.csv", HITS_FIELDS)
        save(target, checked, hits)
        print(f"{folder.name}: {len(checked)} datasets, {len(hits)} hits added")


if __name__ == "__main__":
    merge(Path(sys.argv[1]), HERE)
