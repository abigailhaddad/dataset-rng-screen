"""Does a table hold the same run of rows twice, in the same order?

find_runs(table) returns None if the table cannot be judged, or else Runs. A copied run has many possible reasons, such as
a paste, a file merged twice or a table printed twice, so each one needs a person to open the file.
"""
from collections import defaultdict, namedtuple

import numpy as np
import pandas as pd

MIN_RUN = 4         # rows in a row
MIN_VARIED = 3      # number columns with at least MIN_VALUES different values, so that a match is not chance
MIN_VALUES = 10
MIN_NUMBERS = 3     # a row counts only if it holds this many different numbers other than 0, unlike a heading or a note
MIN_FILLED = 0.5    # below this the sheet is a printed page with several small tables
MAX_PLACES = 50     # earlier places compared for each row

# rows: in the table. copied: rows inside a second copy. length, first, again: the longest run and where it starts, with
# the row after the header as 1.
Runs = namedtuple("Runs", "rows copied length first again")


def is_row_label(column, numbers):
    """A running number, or names or codes that differ on nearly every row. These would hide a copied block."""
    if len(numbers) > 1 and (numbers.diff().iloc[1:] == 1).mean() > 0.9:
        return True
    return numbers.notna().mean() < 0.5 and column.nunique() > 0.9 * len(column)


class NumbersPerRow:
    """Counts the different numbers other than 0 in each row, up to MIN_NUMBERS."""

    def __init__(self, rows):
        self.seen = np.full((MIN_NUMBERS, rows), np.nan)
        self.count = np.zeros(rows, dtype=int)

    def add(self, numbers):
        new = ~np.isnan(numbers) & (numbers != 0) & (self.count < MIN_NUMBERS) & ~(self.seen == numbers).any(0)
        at = np.flatnonzero(new)
        self.seen[self.count[at], at] = numbers[at]
        self.count[at] += 1


def row_codes(table):
    """A number for each row, equal where the rows are equal, and which rows hold enough numbers. None if not judged."""
    combined = np.zeros(len(table), dtype=np.uint64)
    numbers_per_row, varied = NumbersPerRow(len(table)), 0
    for i in range(table.shape[1]):
        column = table.iloc[:, i].astype(str)
        numbers = pd.to_numeric(table.iloc[:, i], errors="coerce").astype(float)
        if is_row_label(column, numbers):
            continue
        combined = combined * np.uint64(1_000_003) + pd.util.hash_array(column.to_numpy(object))
        numbers_per_row.add(numbers.to_numpy())
        varied += numbers.nunique() >= MIN_VALUES
    if varied < MIN_VARIED:
        return None
    return pd.factorize(combined)[0].tolist(), (numbers_per_row.count >= MIN_NUMBERS).tolist()


def copied_runs(codes, solid):
    """(length, first place, second place) of each run that repeats an earlier one."""
    places = defaultdict(list)
    for i in range(len(codes) - MIN_RUN + 1):
        window = tuple(codes[i:i + MIN_RUN])
        if len(set(window)) == MIN_RUN and all(solid[i:i + MIN_RUN]):   # one row over and over is a different thing
            places[window].append(i)
    runs, b = [], 0
    while b <= len(codes) - MIN_RUN:
        length, first = 0, 0
        for a in places.get(tuple(codes[b:b + MIN_RUN]), [])[:MAX_PLACES]:
            if a + MIN_RUN > b:
                break
            k = MIN_RUN
            while b + k < len(codes) and a + k < b and codes[a + k] == codes[b + k]:
                k += 1
            if k > length:
                length, first = k, a
        if length:
            runs.append((length, first, b))
        b += length or 1
    return runs


def find_runs(table):
    places = np.flatnonzero(table.notna().any(axis=1).to_numpy())
    table = table.iloc[places].reset_index(drop=True)
    if len(table) < 2 * MIN_RUN or table.notna().to_numpy().mean() < MIN_FILLED:
        return None
    rows = row_codes(table)
    if rows is None:
        return None
    runs = copied_runs(*rows)
    if not runs:
        return Runs(len(table), 0, 0, 0, 0)
    length, first, again = max(runs)
    return Runs(len(table), sum(run[0] for run in runs), length, int(places[first]) + 1, int(places[again]) + 1)
