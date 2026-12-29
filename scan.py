"""Screen new Mendeley Data datasets for columns that match a seeded random number generator.

Lists datasets whose description mentions patients, participants, students, surveys or the like, newest first, skips those already in checked.csv,
downloads their tables one request at a time and adds to checked.csv and hits.csv after each dataset.
Stops with an error as soon as a site refuses (403 or 429).

Run:  python scan.py --minutes 320
      python scan.py --datasets 10
"""
import argparse
import csv
import html
import json
import re
import signal
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import namedtuple
from contextlib import contextmanager
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path

from detector import find_match
from tables import READABLE_TYPES, UNREADABLE_TYPES, read_tables

HERE = Path(__file__).resolve().parent
CHECKED, HITS = HERE / "checked.csv", HERE / "hits.csv"
CHECKED_FIELDS = ["doi", "date", "files", "columns", "status"]
HITS_FIELDS = ["doi", "title", "file", "column", "rows", "generator", "detail", "review"]

DATACITE = "https://api.datacite.org/dois"
MENDELEY = "https://data.mendeley.com/public-api/datasets"
PAGE_SIZE = 1000
SECONDS_BETWEEN_REQUESTS = 2.5
SECONDS_PER_FILE = 240
MAX_LIST_BYTES = 100_000_000
MAX_FILE_BYTES = 10_000_000
MAX_FILES = 10
MAX_FOLDERS = 10
MAX_COLUMNS = 60
MAX_FAILURES_IN_A_ROW = 5
NOT_DATA = re.compile(r"read.?me|codebook|dictionary", re.I)
SAYS_GENERATED = re.compile(r"synthetic|simulat", re.I)

Dataset = namedtuple("Dataset", "id version title description")
FileResult = namedtuple("FileResult", "columns hits problem")


class Refused(Exception):
    """A site answered 403 or 429, or sent a waiting page instead of data. code: the HTTP status."""

    def __init__(self, host, code):
        super().__init__(f"{host} answered {code}")
        self.code = code


class Unexpected(Exception):
    """A site's answer does not have the form this program knows."""


class TimeUp(BaseException):
    """The time limit for one file has passed. Not an Exception, so that no library catches it."""


# ---- requests ----

_last_request = {}


def wait_turn(host):
    pause = _last_request.get(host, 0) + SECONDS_BETWEEN_REQUESTS - time.monotonic()
    if pause > 0:
        time.sleep(pause)


def fetch(url, max_bytes):
    if not url.startswith("https://"):
        raise Unexpected("a link that is not https")
    host = urllib.parse.urlparse(url).netloc
    wait_turn(host)
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-rng-screen/1.0", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            if response.status == 202:
                raise Refused(host, 202)
            content = response.read(max_bytes + 1)
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise Refused(urllib.parse.urlparse(error.url or url).netloc, error.code) from error
        if error.code in (404, 410):
            raise Unexpected(f"{host} answered {error.code}") from error
        raise
    finally:
        _last_request[host] = time.monotonic()
    if len(content) > max_bytes:
        raise Unexpected(f"{host} sent more than {max_bytes} bytes")
    return content


# ---- which datasets ----

def listing_page(before):
    """Up to PAGE_SIZE DataCite records created at or before a time, newest first."""
    query = f"descriptions.description:(patients OR participants OR respondents OR students OR survey OR subjects OR volunteers OR clinical) AND created:[* TO {before}]"
    parameters = {"prefix": "10.17632", "resource-type-id": "dataset", "sort": "-created", "page[size]": PAGE_SIZE,
                  "query": query}
    return json.loads(fetch(f"{DATACITE}?{urllib.parse.urlencode(parameters)}", MAX_LIST_BYTES))["data"]


def parse_record(record):
    """A Dataset, or None for the extra record that stands for all versions of a dataset."""
    found = re.fullmatch(r"10\.17632/([a-z0-9]+)\.(\d+)", record["id"])
    if not found:
        return None
    attributes = record["attributes"]
    description = " ".join(d.get("description") or "" for d in attributes["descriptions"])
    return Dataset(found[1], int(found[2]), html.unescape(attributes["titles"][0]["title"]), description)


def new_datasets(checked):
    """Datasets not yet checked, newest first. checked: dataset id -> newest version checked; updated as we go.

    DataCite stops at 10,000 records per query, so each page starts from the date the last one ended.
    """
    before = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    first = True
    while True:
        records = listing_page(before)
        if first and not records:
            raise Unexpected("DataCite listed no datasets at all")
        first = False
        for dataset in filter(None, map(parse_record, records)):
            if checked.get(dataset.id, 0) < dataset.version:
                checked[dataset.id] = dataset.version
                yield dataset
        oldest = records[-1]["attributes"]["created"] if records else before
        if len(records) < PAGE_SIZE or oldest == before:
            return
        before = oldest


# ---- one dataset ----

def mendeley_list(path):
    answer = json.loads(fetch(f"{MENDELEY}/{path}", 10_000_000))
    if isinstance(answer, list):
        return answer
    code = answer.get("error") if isinstance(answer, dict) else None
    if code == 429:
        raise Refused("data.mendeley.com", 429)
    raise Unexpected(f"file list not available ({code})")   # {"error": 403} means this one dataset's files are closed


def list_files(dataset):
    """(name, size, link) of every file, and whether some folders were left out."""
    def files_in(folder):
        return mendeley_list(f"{dataset.id}/files?folder_id={folder}&version={dataset.version}")
    files = files_in("root")
    folders = [folder["id"] for folder in mendeley_list(f"{dataset.id}/folders/{dataset.version}")]
    for folder in folders[:MAX_FOLDERS]:
        files += files_in(folder)
    return [(f["filename"], f["size"], f["content_details"]["download_url"]) for f in files], len(folders) > MAX_FOLDERS


def choose_files(files):
    """Files to screen, and the reasons any table was left out."""
    tables = [f for f in files if f[0].lower().endswith(READABLE_TYPES) and not NOT_DATA.search(f[0])]
    small = [f for f in tables if f[1] <= MAX_FILE_BYTES]
    left_out = {"file type not read": sum(f[0].lower().endswith(UNREADABLE_TYPES) for f in files),
                "file too big": len(tables) - len(small),
                "more files than the limit": max(0, len(small) - MAX_FILES)}
    return small[:MAX_FILES], [f"{reason} ({count})" for reason, count in left_out.items() if count]


@contextmanager
def time_limit(seconds):
    def stop(signum, frame):
        raise TimeUp
    signal.signal(signal.SIGALRM, stop)
    signal.setitimer(signal.ITIMER_REAL, seconds, 5)   # again every 5 s, in case the first is lost inside a library
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def screen_file(name, content, seconds=SECONDS_PER_FILE):
    """Look at every column. On a time limit or an error, keep what was found before it and say what happened."""
    columns, hits, problem = 0, [], None
    try:
        with time_limit(seconds):
            try:
                sheets = read_tables(name, content)
            except Exception:   # damaged, password protected or mislabelled files are common
                return FileResult(0, [], "file could not be read")
            for table in sheets.values():
                if table.shape[1] > MAX_COLUMNS:
                    problem = "more columns than the limit"
                for i in range(min(table.shape[1], MAX_COLUMNS)):
                    match = find_match(table.iloc[:, i])
                    columns += 1
                    if match:
                        hits.append((str(table.columns[i]), len(table), match))
    except TimeUp:
        problem = "timeout"
    except Exception as error:   # a fault in the detector: finish the other datasets, then fail the job
        print(f"error while screening: {error!r}", flush=True)
        problem = f"error {type(error).__name__}"
    return FileResult(columns, hits, problem)


def status_of(files, problems):
    if "timeout" in problems:
        return "timeout"
    if problems:
        return "not fully checked: " + "; ".join(sorted(set(problems)))
    return "checked" if files else "no tables"


def check_dataset(dataset):
    """Returns the row for checked.csv and the rows for hits.csv."""
    doi = f"10.17632/{dataset.id}.{dataset.version}"
    files, more_folders = list_files(dataset)
    chosen, problems = choose_files(files)
    problems += ["more folders than the limit"] if more_folders else []
    note = "; description mentions synthetic or simulated" \
        if SAYS_GENERATED.search(f"{dataset.title} {dataset.description}") else ""
    columns, hits = 0, []
    for name, _, link in chosen:
        result = screen_file(name, fetch(link, MAX_FILE_BYTES))
        columns += result.columns
        problems += [result.problem] if result.problem else []
        hits += [[doi, dataset.title, name, column, rows, match.generator, match.detail + note, "unreviewed"]
                 for column, rows, match in result.hits]
    return checked_row(doi, len(chosen), columns, status_of(chosen, problems)), hits


# ---- the two CSV files ----

def checked_row(doi, files, columns, status):
    return [doi, datetime.now(timezone.utc).date().isoformat(), files, columns, status]


def cell(value):
    """One line, not too long, and not something a spreadsheet would run as a formula."""
    text = " ".join(str(value).split())[:200]
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def append_rows(path, fields, rows):
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if new:
            writer.writerow(fields)
        writer.writerows([[cell(value) for value in row] for row in rows])


def read_checked():
    """Dataset id -> newest version checked."""
    checked = {}
    if CHECKED.exists():
        with open(CHECKED, newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                dataset, version = row["doi"].removeprefix("10.17632/").split(".")
                checked[dataset] = max(checked.get(dataset, 0), int(version))
    return checked


def save(checked, hits):
    append_rows(HITS, HITS_FIELDS, hits)
    append_rows(CHECKED, CHECKED_FIELDS, [checked])


# ---- the run ----

def run(minutes, limit):
    """Check datasets until the time or the limit is used up. Returns a list of things that went wrong."""
    end = time.monotonic() + minutes * 60
    wrong, done, failures = [], 0, 0
    for dataset in new_datasets(read_checked()):
        if time.monotonic() > end or done == limit:
            break
        doi = f"10.17632/{dataset.id}.{dataset.version}"
        try:
            checked, hits = check_dataset(dataset)
        except Refused as error:
            if error.code == 403:
                # May be this dataset alone. Recorded so that the next run starts with the next one; delete the row
                # to try it again.
                save(checked_row(doi, 0, 0, "refused"), [])
            raise SystemExit(f"stopped at {doi}: {error}")
        except Unexpected as error:
            checked, hits = checked_row(doi, 0, 0, f"not fully checked: {error}"), []
        except (OSError, HTTPException, json.JSONDecodeError) as error:
            # Not recorded, so the next run tries it again.
            wrong.append(f"{doi}: {type(error).__name__}")
            failures += 1
            print(f"{doi}  failed: {error}", flush=True)
            if failures == MAX_FAILURES_IN_A_ROW:
                raise SystemExit(f"stopped: {failures} datasets in a row could not be fetched")
            continue
        save(checked, hits)
        done, failures = done + 1, 0
        status = checked[-1]
        if "error " in status:
            wrong.append(f"{doi}: {status}")
        print(f"{doi}  files {checked[2]}, columns {checked[3]}, hits {len(hits)}, {status}", flush=True)
    print(f"{done} datasets checked")
    return wrong


def main():
    parser = argparse.ArgumentParser(description="Screen new Mendeley Data datasets.")
    parser.add_argument("--minutes", type=float, default=320, help="start no new dataset after this long")
    parser.add_argument("--datasets", type=int, default=-1, help="stop after this many datasets")
    arguments = parser.parse_args()
    wrong = run(arguments.minutes, arguments.datasets)
    if wrong:
        sys.exit("finished, with problems:\n" + "\n".join(wrong))


if __name__ == "__main__":
    main()
