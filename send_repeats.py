"""Open an issue in a private repository that lists the tables with repeated rows.

Needs GH_TOKEN, a token that may write issues there, and REPEATS_REPO, its owner/name.
Prints only how many were sent, because the log of a run is public.

Run:  python send_repeats.py private/repeats.csv
"""
import os
import subprocess
import sys
import time
from pathlib import Path

from build_readme import dataset_link, plain, read_csv, table

HEADER = ["Dataset", "Table", "Rows", "Rows in a second copy", "Longest run"]
CAVEAT = ("Not yet looked at. A copied run can be a paste, a file merged twice, repeated measurements or a table printed "
          "twice, so open the file first. Row 1 is the first row under the header.")
ATTEMPTS = 3
SECONDS_BETWEEN_ATTEMPTS = 20
MAX_BODY = 60_000   # GitHub takes 65,536 characters


def issue_row(row):
    length, first, again = int(row["length"]), int(row["first"]), int(row["again"])
    return [dataset_link(row["title"], row["doi"]), plain(f"{row['file']} {row['sheet']}"), f"{int(row['rows']):,}",
            f"{int(row['copied']):,}", f"{length} rows, from row {first} and again from row {again}"]


def bodies(rows):
    """The text of each issue: as many rows in one as fit."""
    parts, part = [], []
    for row in map(issue_row, rows):
        if part and len(table(HEADER, [*part, row])) > MAX_BODY:
            parts.append(part)
            part = []
        part.append(row)
    return [f"{table(HEADER, part)}\n\n{CAVEAT}" for part in [*parts, part]]


def open_issue(repo, title, body):
    """Says nothing about the text on failure, only that it failed."""
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(SECONDS_BETWEEN_ATTEMPTS)
        done = subprocess.run(["gh", "issue", "create", "--repo", repo, "--title", title, "--body-file", "-"],
                              input=body, text=True, capture_output=True)
        if done.returncode == 0:
            return True
    return False


def main(path):
    rows = read_csv(path)
    if not rows:
        return
    if not os.environ.get("GH_TOKEN") or not os.environ.get("REPEATS_REPO"):
        raise SystemExit("repeated rows were found but not sent: REPEATS_TOKEN or REPEATS_REPO is not set")
    datasets = len({row["doi"] for row in rows})
    for body in bodies(rows):
        if not open_issue(os.environ["REPEATS_REPO"], f"Repeated rows to look at: {datasets} datasets", body):
            raise SystemExit("repeated rows were found but the issue could not be opened")
    print("sent")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
