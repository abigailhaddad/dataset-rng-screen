"""Open a GitHub issue that lists the matches not yet sent, and mentions the owner, who gets it by email.

sent.txt    the DOIs already sent, one per line

Run:  python notify.py
"""
import os
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo

from build_readme import HEADER, HERE, listed_datasets, read_csv, read_json, rebuilt_row, scanned_row, table

SENT = HERE / "sent.txt"
CAVEAT = "A match shows how numbers can be made, not who made them or why."


def matches(folder):
    """doi -> its row of the results table, in the README's order."""
    results = read_json(folder / "results.json")
    rows = {doi: rebuilt_row(doi, results[doi]) for doi in sorted(results)}
    for doi, hits in listed_datasets(read_csv(folder / "hits.csv")).items():
        rows.setdefault(doi, scanned_row(doi, hits))
    return rows


def issue_body(rows, checked):
    datasets = {row["doi"] for row in checked}
    complete = {row["doi"] for row in checked if row["status"] in ("checked", "no tables")}
    return "\n\n".join([table(HEADER, rows),
                        f"{len(datasets):,} datasets checked so far; {len(datasets - complete):,} of them could not be "
                        "checked in full.",
                        CAVEAT])


def open_issue(title, body):
    subprocess.run(["gh", "issue", "create", "--title", title, "--body-file", "-"],
                   input=body, text=True, check=True)


def notify(folder):
    sent = set(SENT.read_text(encoding="utf-8").split())
    new = {doi: row for doi, row in matches(folder).items() if doi not in sent}
    if not new:
        print("No new matches.")
        return
    today = datetime.now(ZoneInfo("America/New_York")).date()
    # A zero-width space after "@" keeps text from a dataset from mentioning a GitHub account.
    body = issue_body(list(new.values()), read_csv(folder / "checked.csv")).replace("@", "@\u200b")
    # A mention puts the whole issue in the email. An assignment sends only a line saying it was assigned.
    open_issue(f"{len(new)} new datasets a random number generator can reproduce, {today}",
               f"@{os.environ['GITHUB_REPOSITORY_OWNER']}\n\n{body}")
    with open(SENT, "a", encoding="utf-8") as handle:
        handle.writelines(f"{doi}\n" for doi in new)


if __name__ == "__main__":
    notify(HERE)
