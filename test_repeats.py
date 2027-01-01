"""Run with: python -m unittest -v   (uses no network)"""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

import scan
import send_repeats
from repeats import Runs, find_runs

SECRET = "hidden-file.csv"


def people(rows=60):
    g = np.random.default_rng(5)
    return pd.DataFrame({"id": range(1, rows + 1), "age": g.integers(18, 90, rows), "weight": g.normal(70, 9, rows).round(1),
                         "height": g.normal(170, 9, rows).round(1)})


def with_copy():
    """Rows 11 to 16 again as rows 41 to 46, under new ids."""
    table = people()
    table.iloc[40:46, 1:] = table.iloc[10:16, 1:].to_numpy()
    return table


class FindRunsTests(unittest.TestCase):
    def test_copied_run_is_found_under_new_ids(self):
        self.assertEqual(find_runs(with_copy()), Runs(60, 6, 6, 11, 41))

    def test_no_copy(self):
        self.assertEqual(find_runs(people()), Runs(60, 0, 0, 0, 0))

    def test_places_count_blank_rows(self):
        table = pd.concat([pd.DataFrame({"id": [None]}), with_copy()], ignore_index=True)
        self.assertEqual(find_runs(table)[3:], (12, 42))

    def test_things_that_are_not_copied_cases(self):
        zeros = people()
        zeros.iloc[10:20, 1:] = 0
        one_row = people()
        one_row.iloc[10:30, 1:] = one_row.iloc[10, 1:].to_numpy()
        for table in (zeros, one_row):
            self.assertEqual(find_runs(table).copied, 0)

    def test_tables_it_does_not_judge(self):
        answers = pd.DataFrame(np.random.default_rng(1).integers(1, 6, (80, 6)))
        for table in (pd.DataFrame(), people(6), answers):
            self.assertIsNone(find_runs(table))


class PrivateTests(unittest.TestCase):
    def scan(self, private):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        site = scan.SITES["mendeley"]._replace(list_files=lambda dataset: ([(SECRET, 10, "https://x/")], False))
        dataset = scan.Dataset("10.17632/abc.2", "abc", 2, "title", "patients")
        log = io.StringIO()
        with mock.patch.object(scan, "fetch", lambda url, limit: with_copy().to_csv(index=False).encode()), \
                contextlib.redirect_stdout(log):
            self.assertEqual(scan.run(site, [dataset], folder, 1, -1, folder / "p" if private else None), [])
        return folder, log.getvalue()

    def setUp(self):
        original = scan.append_rows

        def append(path, fields, rows):
            path.parent.mkdir(exist_ok=True)
            original(path, fields, rows)
        self.enterContext(mock.patch.object(scan, "append_rows", append))

    def test_repeats_are_kept_out_of_the_log_and_the_public_files(self):
        folder, log = self.scan(private=True)
        self.assertEqual([row["copied"] for row in scan.read_rows(folder / "p/repeats.csv")], ["6"])
        public = log + "".join(path.read_text() for path in folder.glob("*.csv"))
        for word in (SECRET, "repeat", "copied"):
            self.assertNotIn(word, public)

    def test_public_files_are_the_same_with_and_without(self):
        names = ("checked.csv", "hits.csv")
        (one, log_one), (two, log_two) = self.scan(True), self.scan(False)
        self.assertEqual([(one / n).read_text() for n in names], [(two / n).read_text() for n in names])
        self.assertEqual(log_one, log_two)
        self.assertFalse((two / "p").exists())

    def test_a_fault_in_the_check_changes_nothing_else(self):
        with mock.patch.object(scan, "find_runs", side_effect=RuntimeError):
            folder, _ = self.scan(private=True)
        self.assertEqual(scan.read_rows(folder / "checked.csv")[0]["status"], "checked")


class SendTests(unittest.TestCase):
    ROW = dict(zip(scan.REPEATS_FIELDS, ["10.17632/abc.2", "A|title @someone", SECRET, "", "60", "6", "6", "11", "41"]))

    def send(self, code, count=1, **settings):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "repeats.csv"
        scan.append_rows(path, scan.REPEATS_FIELDS, [list(self.ROW.values())] * count)
        log = io.StringIO()
        environment = {"GH_TOKEN": "t", "REPEATS_REPO": "o/r", **settings}
        with mock.patch("subprocess.run", return_value=mock.Mock(returncode=code, stderr=SECRET)) as run, \
                mock.patch("time.sleep"), mock.patch.dict(os.environ, environment), contextlib.redirect_stdout(log):
            try:
                send_repeats.main(path)
                error = ""
            except SystemExit as stop:
                error = str(stop)
        self.assertNotIn(SECRET, log.getvalue() + error)
        return run, error

    def test_issue_goes_to_the_private_repository(self):
        run, error = self.send(0)
        self.assertEqual((run.call_count, error), (1, ""))
        self.assertIn("o/r", run.call_args.args[0])
        self.assertIn("6 rows, from row 11 and again from row 41", run.call_args.kwargs["input"])
        self.assertNotIn(" @someone", run.call_args.kwargs["input"])

    def test_failures_stop_the_job(self):
        self.assertIn("could not be opened", self.send(1)[1])
        self.assertIn("not set", self.send(0, REPEATS_REPO="")[1])

    def test_a_long_list_is_split(self):
        self.assertGreater(self.send(0, count=600)[0].call_count, 1)


if __name__ == "__main__":
    unittest.main()
