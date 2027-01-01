"""Screen new datasets in public repositories for columns that match a seeded random number generator.

Lists datasets whose description mentions patients, participants, students, surveys or the like, newest first, skips those already in checked.csv,
downloads their tables one request at a time and adds to checked.csv and hits.csv after each dataset.
Stops with an error as soon as a site refuses (403 or 429).

Run:  python scan.py --site mendeley --datasets 10
      python scan.py --site zenodo --minutes 320
      python scan.py --site figshare --minutes 320
      python scan.py --recheck        download every dataset found so far again and check it again

The scheduled job lists the datasets of all sites first, one site after the other, because they share DataCite:
      python scan.py --site zenodo --save-list lists
      python scan.py --site zenodo --use-list lists --results results/zenodo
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
from collections import Counter, namedtuple
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path

from detector import find_match
from repeats import find_runs
from tables import READABLE_TYPES, UNREADABLE_TYPES, Crashed, read_tables, run_apart

HERE = Path(__file__).resolve().parent
CHECKED_FIELDS = ["doi", "date", "files", "columns", "status"]
REPEATS_FIELDS = ["doi", "title", "file", "sheet", "rows", "copied", "length", "first", "again"]
HITS_FIELDS = ["doi", "title", "file", "column", "rows", "generator", "detail", "review"]

DATACITE = "https://api.datacite.org/dois"
MENDELEY = "https://data.mendeley.com/public-api/datasets"
ZENODO = "https://zenodo.org"
FIGSHARE = "https://api.figshare.com/v2/articles"
PAGE_SIZE = 1000
LIST_ATTEMPTS = 3
LIST_SECONDS = 300   # DataCite can take over a minute for one page
SECONDS_BETWEEN_REQUESTS = 2.5
SECONDS_BETWEEN_REQUESTS_TO = {"zenodo.org": 10}   # from its robots.txt
SECONDS_PER_FILE = 240
MAX_LIST_BYTES = 100_000_000
MAX_FILE_BYTES = 50_000_000
MAX_FILES = 50
MAX_FOLDERS = 50
MAX_COLUMNS = 500
MAX_FAILURES_IN_A_ROW = 5
NOT_DATA = re.compile(r"read.?me|codebook|dictionary", re.I)
SAYS_GENERATED = re.compile(
    r"synthetic|simulat|fabricated|fictitious|fictional|(randomly|artificially|computer)[ -]generated|generated (at )?random"
    r"|(dummy|mock|artificial|hypothetical|illustrative) (data|patients?|participants?)", re.I)
NOTES = re.compile(r"(read.?me|codebook|dictionary).*\.(txt|md)$", re.I)
MAX_NOTES_BYTES = 1_000_000
MAX_NOTES = 5
# Columns a study may fill from a random number generator on purpose.
ASSIGNED = re.compile(r"random|^(group|arm|condition|treatment|intervention|block|fold|split|order|id|index"
                      r"|(study|treatment|experimental|intervention) group|(participant|subject|patient) id)$", re.I)
MIN_MATCHING_COLUMNS = 2
EVERY_ROW = re.compile(r"all \d+ rows agree|\b(\d+) of \1 rows agree")

Dataset = namedtuple("Dataset", "doi id version title description")
Site = namedtuple("Site", "prefix parse_doi list_files")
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
    seconds = SECONDS_BETWEEN_REQUESTS_TO.get(host, SECONDS_BETWEEN_REQUESTS)
    pause = _last_request.get(host, 0) + seconds - time.monotonic()
    if pause > 0:
        time.sleep(pause)


def fetch(url, max_bytes, timeout=60):
    if not url.startswith("https://"):
        raise Unexpected("a link that is not https")
    host = urllib.parse.urlparse(url).netloc
    wait_turn(host)
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-rng-screen/1.0", "Accept": "*/*"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status == 202:
                raise Refused(host, 202)
            content = response.read(max_bytes + 1)
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise Refused(urllib.parse.urlparse(error.url or url).netloc, error.code) from error
        if error.code in (404, 410, 422):   # a deleted record (Zenodo's list answers 422). Tried again, it would end every run.
            raise Unexpected(f"{host} answered {error.code}") from error
        raise
    finally:
        _last_request[host] = time.monotonic()
    if len(content) > max_bytes:
        raise Unexpected(f"{host} sent more than {max_bytes} bytes")
    return content


# ---- which datasets ----

def listing_page(prefix, before):
    """Up to PAGE_SIZE DataCite records created at or before a time, newest first."""
    query = f"descriptions.description:(patients OR participants OR respondents OR students OR survey OR subjects OR volunteers OR clinical) AND created:[* TO {before}]"
    parameters = {"prefix": prefix, "resource-type-id": "dataset", "sort": "-created", "page[size]": PAGE_SIZE,
                  "query": query}
    url = f"{DATACITE}?{urllib.parse.urlencode(parameters)}"
    for attempt in range(1, LIST_ATTEMPTS + 1):
        try:
            return json.loads(fetch(url, MAX_LIST_BYTES, LIST_SECONDS))["data"]
        except (OSError, HTTPException) as error:   # a refusal is not one of these
            if attempt == LIST_ATTEMPTS:
                raise
            print(f"DataCite failed, trying again: {error}", flush=True)


def mendeley_doi(doi, related):
    found = re.fullmatch(r"10\.17632/([a-z0-9]+)\.(\d+)", doi)
    return found and (found[1], int(found[2]))


def zenodo_doi(doi, related):
    """Every version has its own number, so the id is the DOI that stands for all versions. The version is always 1."""
    if not re.fullmatch(r"10\.5281/zenodo\.\d+", doi) or any(r["relationType"] == "HasVersion" for r in related):
        return None
    parents = [r["relatedIdentifier"].lower() for r in related if r["relationType"] == "IsVersionOf"]
    return next((p for p in parents if p.startswith("10.5281/zenodo.")), doi), 1


def parse_record(site, record):
    """A Dataset, or None for the extra record that stands for all versions of a dataset."""
    attributes = record["attributes"]
    found = site.parse_doi(record["id"], attributes["relatedIdentifiers"])
    if not found:
        return None
    description = " ".join(d.get("description") or "" for d in attributes["descriptions"])
    return Dataset(record["id"], *found, html.unescape(attributes["titles"][0]["title"]), description)


def new_datasets(site, checked):
    """Datasets not yet checked, newest first. checked: the DOIs in checked.csv.

    DataCite stops at 10,000 records per query, so each page starts from the date the last one ended. A page can be
    short of PAGE_SIZE when more follow, so only an empty page ends the list. The newest
    version of a dataset comes first, so once an id has been seen, its older versions are passed over.
    """
    seen = {}
    for doi in checked:
        if doi.startswith(site.prefix + "/"):
            dataset, version = site.parse_doi(doi, [])
            seen[dataset] = max(seen.get(dataset, 0), version)
    before = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    first = True
    while True:
        records = listing_page(site.prefix, before)
        if first and not records:
            raise Unexpected("DataCite listed no datasets at all")
        first = False
        for dataset in filter(None, (parse_record(site, record) for record in records)):
            is_new = seen.get(dataset.id, 0) < dataset.version and dataset.doi not in checked
            seen[dataset.id] = max(seen.get(dataset.id, 0), dataset.version)
            if is_new:
                yield dataset
        if not records:
            return
        oldest = records[-1]["attributes"]["created"]
        before = oldest if oldest != before else one_second_before(oldest)


def one_second_before(moment):
    """So that a page on which every record has the same time cannot be asked for again and again."""
    earlier = datetime.strptime(moment, "%Y-%m-%dT%H:%M:%SZ") - timedelta(seconds=1)
    return earlier.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- one dataset ----

def mendeley_list(path):
    answer = json.loads(fetch(f"{MENDELEY}/{path}", 10_000_000))
    if isinstance(answer, list):
        return answer
    code = answer.get("error") if isinstance(answer, dict) else None
    if code == 429:
        raise Refused("data.mendeley.com", 429)
    raise Unexpected(f"file list not available ({code})")   # {"error": 403} means this one dataset's files are closed


def mendeley_files(dataset):
    """(name, size, link) of every file, and whether some folders were left out."""
    def files_in(folder):
        return mendeley_list(f"{dataset.id}/files?folder_id={folder}&version={dataset.version}")
    files = files_in("root")
    folders = [folder["id"] for folder in mendeley_list(f"{dataset.id}/folders/{dataset.version}")]
    for folder in folders[:MAX_FOLDERS]:
        files += files_in(folder)
    return [(f["filename"], f["size"], f["content_details"]["download_url"]) for f in files], len(folders) > MAX_FOLDERS


def zenodo_files(dataset):
    number = dataset.doi.rpartition(".")[2]
    # Zenodo answers 403 for the files of a closed record, so look first whether the record is open.
    query = {"verb": "GetRecord", "identifier": f"oai:zenodo.org:{number}", "metadataPrefix": "oai_datacite"}
    record = fetch(f"{ZENODO}/oai2d?{urllib.parse.urlencode(query)}", MAX_LIST_BYTES).decode("utf-8")
    access = re.findall(r'rightsURI="info:eu-repo/semantics/(\w+)"', record)
    if access != ["openAccess"]:
        raise Unexpected(f"files not open ({', '.join(access) or 'no access statement'})")
    answer = json.loads(fetch(f"{ZENODO}/api/records/{number}/files", MAX_LIST_BYTES))
    return [(f["key"], f["size"], f["links"]["content"]) for f in answer["entries"]], False


def figshare_doi(doi, related):
    """The DOI without a version number stands for all versions, so it is passed over."""
    found = re.fullmatch(r"10\.6084/m9\.figshare\.(\d+)\.v(\d+)", doi)
    return found and (found[1], int(found[2]))


def figshare_files(dataset):
    """An embargoed or confidential record lists no files. A link to another site is not followed."""
    record = json.loads(fetch(f"{FIGSHARE}/{dataset.id}/versions/{dataset.version}", MAX_LIST_BYTES))
    if record["is_embargoed"] or record["is_confidential"]:
        raise Unexpected("files not open")
    return [(f["name"], f["size"], f["download_url"]) for f in record["files"] if not f["is_link_only"]], False


SITES = {"mendeley": Site("10.17632", mendeley_doi, mendeley_files),
         "zenodo": Site("10.5281", zenodo_doi, zenodo_files),
         "figshare": Site("10.6084", figshare_doi, figshare_files)}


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
            for sheet, table in sheets.items():
                if table.shape[1] > MAX_COLUMNS:
                    problem = "more columns than the limit"
                for i in range(min(table.shape[1], MAX_COLUMNS)):
                    match = find_match(table.iloc[:, i])
                    where = f"{sheet}: " if name.lower().endswith(".zip") else ""
                    columns += 1
                    if match:
                        hits.append((f"{where}{table.columns[i]}", len(table), match))
    except TimeUp:
        problem = "timeout"
    except Exception as error:   # a fault in the detector: finish the other datasets, then fail the job
        print(f"error while screening: {error!r}", flush=True)   # flushed: the process is ended next
        problem = f"error {type(error).__name__}"
    return FileResult(columns, hits, problem)


def screen_apart(name, content):
    """screen_file in its own process, so that a file that crashes it does not end the scan."""
    try:
        return run_apart(screen_file, name, content)
    except Crashed as error:
        print(f"{name!r}: {error}", flush=True)
        return FileResult(0, [], "file crashed the reader")


def repeats_in_file(name, content, seconds=SECONDS_PER_FILE):
    """(sheet, Runs) of each table that holds a copied run of rows."""
    with time_limit(seconds):
        found = [(sheet, find_runs(table.iloc[:, :MAX_COLUMNS])) for sheet, table in read_tables(name, content).items()]
    return [(sheet, runs) for sheet, runs in found if runs and runs.copied]


def repeats_apart(name, content):
    """repeats_in_file in its own process. None if it failed, which must not change what the scan itself reports."""
    try:
        return run_apart(repeats_in_file, name, content)
    except (Crashed, ValueError):
        return None


def status_of(files, problems):
    if "timeout" in problems:
        return "timeout"
    if problems:
        return "not fully checked: " + "; ".join(sorted(set(problems)))
    return "checked" if files else "no tables"


def says_generated(dataset):
    return bool(SAYS_GENERATED.search(f"{dataset.title} {dataset.description}"))


def judge(hits, generated):
    """Fill in the review column (the last) of one dataset's hits, as soon as they are found.

    A hit passes when every row of its column matches, at least MIN_MATCHING_COLUMNS columns of the same file do, the
    column is not one a study would randomise on purpose, and the dataset's page and notes files do not say the data is
    synthetic or simulated.
    """
    every_row = [bool(EVERY_ROW.search(hit[6])) for hit in hits]
    assigned = [bool(ASSIGNED.search(hit[3].split(": ")[-1].replace("_", " ").strip())) for hit in hits]
    full = Counter(hit[2] for hit, every, by_design in zip(hits, every_row, assigned) if every and not by_design)
    for hit, every, by_design in zip(hits, every_row, assigned):
        if generated:
            hit[-1] = "failed: says the data is synthetic or simulated"
        elif not every:
            hit[-1] = "failed: not every row matches"
        elif by_design:
            hit[-1] = "failed: a column a study would randomise on purpose"
        elif full[hit[2]] < MIN_MATCHING_COLUMNS:
            hit[-1] = "failed: only one matching column in the file"
        else:
            hit[-1] = "passed"


def notes_text(files):
    """The text of a dataset's readme and codebook files."""
    notes = [f for f in files if NOTES.search(f[0]) and f[1] <= MAX_NOTES_BYTES]
    return " ".join(fetch(link, MAX_NOTES_BYTES).decode("utf-8", "replace") for _, _, link in notes[:MAX_NOTES])


def check_dataset(site, dataset, repeats=None):
    """Returns the row for checked.csv and the rows for hits.csv. Rows for repeats.csv are added to the list repeats."""
    doi = dataset.doi
    files, more_folders = site.list_files(dataset)
    chosen, problems = choose_files(files)
    problems += ["more folders than the limit"] if more_folders else []
    note = "; description mentions synthetic or simulated" if says_generated(dataset) else ""
    columns, hits = 0, []
    for name, _, link in chosen:
        content = fetch(link, MAX_FILE_BYTES)
        result = screen_apart(name, content)
        if repeats is not None:
            repeats += [[doi, dataset.title, name, sheet, *runs] for sheet, runs in repeats_apart(name, content) or []]
        columns += result.columns
        problems += [result.problem] if result.problem else []
        hits += [[doi, dataset.title, name, column, rows, match.generator, match.detail + note, ""]
                 for column, rows, match in result.hits]
    if hits:
        judge(hits, says_generated(dataset) or bool(SAYS_GENERATED.search(notes_text(files))))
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


def read_rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def checked_dois(folder):
    return {row["doi"] for row in read_rows(folder / "checked.csv")}


def save(folder, checked, hits):
    append_rows(folder / "hits.csv", HITS_FIELDS, hits)
    append_rows(folder / "checked.csv", CHECKED_FIELDS, checked)


# ---- hits found before ----

def recheck(folder):
    """Download every dataset in results.json and hits.csv, run the same screen and checks, and replace its rows.

    A dataset that no longer matches keeps its rows and says so.
    """
    rows = read_rows(folder / "hits.csv")
    rebuilt = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    for doi in dict.fromkeys([*rebuilt, *(row["doi"] for row in rows)]):
        site = next(site for site in SITES.values() if doi.startswith(site.prefix + "/"))
        record = json.loads(fetch(f"{DATACITE}/{doi}", MAX_LIST_BYTES, LIST_SECONDS))["data"]
        checked, hits = check_dataset(site, parse_record(site, record))
        old = [row for row in rows if row["doi"] == doi]
        if hits:
            new = [dict(zip(HITS_FIELDS, map(cell, hit))) for hit in hits]
        elif checked[-1] == "checked" and old:
            new = [dict(row, review="failed: not found again") for row in old]
        else:
            raise SystemExit(f"{doi} could not be checked again: {checked[-1]}")
        start = rows.index(old[0]) if old else len(rows)
        rows = [row for row in rows if row["doi"] != doi]
        rows[start:start] = new
        with open(folder / "hits.csv", "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, HITS_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"{doi}  {len(hits)} hits, {', '.join(sorted({row['review'] for row in new}))}", flush=True)


# ---- the list of datasets ----

def save_list(folder, name):
    """Every dataset not yet checked. A list already in the folder is kept, because making one takes hours."""
    path = folder / f"{name}.json"
    if path.exists():
        print(f"{name}: list already made")
        return
    datasets = [dataset._replace(description="simulated" if says_generated(dataset) else "")
                for dataset in new_datasets(SITES[name], checked_dois(HERE))]
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(datasets), encoding="utf-8")
    print(f"{name}: {len(datasets)} datasets to check")


def read_list(folder, name):
    """The datasets of a saved list that have not been checked since it was made."""
    checked = checked_dois(HERE)
    datasets = [Dataset(*values) for values in json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))]
    return [dataset for dataset in datasets if dataset.doi not in checked]


# ---- the run ----

def run(site, datasets, folder, minutes, limit, private=None):
    """Check datasets until the time or the limit is used up. Returns a list of things that went wrong.

    private: a folder for repeats.csv. What is in it has not been looked at by a person, so it is never printed: the log
    of a run is public.
    """
    end = time.monotonic() + minutes * 60
    wrong, done, failures, unfetched = [], 0, 0, 0
    for dataset in datasets:
        if time.monotonic() > end or done == limit:
            break
        doi = dataset.doi
        repeats = None if private is None else []
        try:
            checked, hits = check_dataset(site, dataset, repeats)
        except Refused as error:
            if error.code == 403:
                # May be this dataset alone. Recorded so that the next run starts with the next one; delete the row
                # to try it again.
                save(folder, [checked_row(doi, 0, 0, "refused")], [])
            raise SystemExit(f"stopped at {doi}: {error}")
        except Unexpected as error:
            checked, hits = checked_row(doi, 0, 0, f"not fully checked: {error}"), []
        except (OSError, HTTPException, json.JSONDecodeError) as error:
            # Not recorded, so the next run tries it again. One slow or broken dataset does not fail the job.
            failures += 1
            unfetched += 1
            print(f"{doi}  failed: {error}", flush=True)
            if failures == MAX_FAILURES_IN_A_ROW:
                raise SystemExit(f"stopped: {failures} datasets in a row could not be fetched")
            continue
        if repeats:
            append_rows(private / "repeats.csv", REPEATS_FIELDS, repeats)
        save(folder, [checked], hits)
        done, failures = done + 1, 0
        status = checked[-1]
        if "error " in status:
            wrong.append(f"{doi}: {status}")
        print(f"{doi}  files {checked[2]}, columns {checked[3]}, hits {len(hits)}, {status}", flush=True)
    print(f"{done} datasets checked, {unfetched} could not be fetched")
    return wrong


def main():
    parser = argparse.ArgumentParser(description="Screen new datasets of one site.")
    parser.add_argument("--site", choices=SITES)
    parser.add_argument("--recheck", action="store_true", help="check the datasets in hits.csv again")
    parser.add_argument("--minutes", type=float, default=320, help="start no new dataset after this long")
    parser.add_argument("--datasets", type=int, default=-1, help="stop after this many datasets")
    parser.add_argument("--save-list", type=Path, metavar="FOLDER", help="only list the datasets to check")
    parser.add_argument("--use-list", type=Path, metavar="FOLDER", help="check the datasets of a saved list")
    parser.add_argument("--results", type=Path, metavar="FOLDER", default=HERE, help="where to write the CSV files")
    parser.add_argument("--private", type=Path, metavar="FOLDER", help="also look for repeated rows, and write them here")
    arguments = parser.parse_args()
    if arguments.recheck:
        recheck(HERE)
        return
    if not arguments.site:
        parser.error("--site is required")
    if arguments.save_list:
        save_list(arguments.save_list, arguments.site)
        return
    for folder in filter(None, (arguments.results, arguments.private)):
        folder.mkdir(parents=True, exist_ok=True)
    datasets = read_list(arguments.use_list, arguments.site) if arguments.use_list \
        else new_datasets(SITES[arguments.site], checked_dois(HERE))
    wrong = run(SITES[arguments.site], datasets, arguments.results, arguments.minutes, arguments.datasets,
                arguments.private)
    if wrong:
        sys.exit("finished, with problems:\n" + "\n".join(wrong))


if __name__ == "__main__":
    main()
