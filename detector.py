"""Does a column of a table match the output of a seeded random number generator?

find_match(column) returns a Match or None. Common generators and seeds are tried at many starting points. A match
needs at least MIN_ROWS rows, at least MIN_AGREEMENT of the rows equal to what the generator gives (after the rounding
seen in the column), and at least MIN_BITS of evidence. High correlation is used only to pick candidates: on 20 to 30
values, a search this wide finds correlations above 0.99 by luck.
"""
import math
import random
from collections import namedtuple
from functools import lru_cache

import numpy as np
import pandas as pd

MIN_ROWS = 40
MIN_AGREEMENT = 0.98
MIN_BITS = 64            # a chance match has odds of about 1 in 2**64 at any one place tried; about 2**25 places are

SEEDS = [42, 0, 1, 123, 1234, 2023, 2024]
MORE_SEEDS = [s for s in [*range(2, 101), 111, 200, 314, 999, 1000, 2000, 2022, 2025, 2026, 4321, 12345, 123456]
              if s not in SEEDS]
ROW_BY_ROW_SEEDS = SEEDS + [7, 10, 21, 99, 100, 2021, 2022, 2025, 2026, 12345, 999]

STREAM_LENGTH = 30000
STRIDES = range(1, 13)   # a script that draws d values per row leaves each column d draws apart
STRIDE_OFFSETS = 5000    # starting points tried when the stride is not 1
EXTRA_LENGTH = 3000      # starting points tried for MORE_SEEDS
FIRST = 40               # rows used to pick candidates
MIN_CORRELATION = 0.975  # to pick candidates only

WORDS = 12000            # raw 32-bit outputs per generator in the row-by-row search
START_WORDS = 3000
MAX_GAP = 48             # raw outputs that may be used up between one row and the next

Match = namedtuple("Match", "generator detail")


# ---- generator output ----

def python_gauss(seed, n):
    g = random.Random(seed)
    return np.array([g.gauss(0, 1) for _ in range(n)])


def python_uniform(seed, n):
    g = random.Random(seed)
    return np.array([g.random() for _ in range(n)])


CONTINUOUS = {
    "numpy RandomState normal": lambda seed, n: np.random.RandomState(seed).standard_normal(n),
    "numpy RandomState uniform": lambda seed, n: np.random.RandomState(seed).random_sample(n),
    "numpy RandomState exponential": lambda seed, n: np.random.RandomState(seed).standard_exponential(n),
    "numpy default_rng normal": lambda seed, n: np.random.default_rng(seed).standard_normal(n),
    "numpy default_rng uniform": lambda seed, n: np.random.default_rng(seed).random(n),
    "numpy default_rng exponential": lambda seed, n: np.random.default_rng(seed).standard_exponential(n),
    "python random gauss": python_gauss,
    "python random uniform": python_uniform,
}
EXTRA_KINDS = [kind for kind in CONTINUOUS if "exponential" not in kind]
UNIFORM_KINDS = [kind for kind in CONTINUOUS if "uniform" in kind]
NORMAL_KINDS = [kind for kind in CONTINUOUS if "normal" in kind or "gauss" in kind]


def python_randint(seed, low, high, n):
    g = random.Random(seed)
    return np.array([g.randint(low, high) for _ in range(n)])


INTEGER = {
    "numpy RandomState randint": lambda seed, low, high, n: np.random.RandomState(seed).randint(low, high + 1, n),
    "numpy default_rng integers": lambda seed, low, high, n: np.random.default_rng(seed).integers(low, high + 1, n),
    "python random randint": python_randint,
}


@lru_cache(maxsize=2000)
def continuous_stream(kind, seed):
    return CONTINUOUS[kind](seed, STREAM_LENGTH)


@lru_cache(maxsize=1000)
def integer_stream(kind, seed, low, high):
    """Draws from low to high, both included."""
    return INTEGER[kind](seed, low, high, STREAM_LENGTH)


@lru_cache(maxsize=None)
def raw_words(kind, seed):
    """Raw 32-bit outputs of the Mersenne Twister as Python or NumPy seeds it."""
    if kind == "python random":
        g = random.Random(seed)
        return np.array([g.getrandbits(32) for _ in range(WORDS)], dtype=np.uint32)
    return np.random.RandomState(seed).randint(0, 1 << 32, WORDS, dtype=np.uint32)


# ---- evidence ----

def binomial_bits(n, misses):
    """log2 of the number of ways to choose which rows are allowed to miss."""
    return (math.lgamma(n + 1) - math.lgamma(misses + 1) - math.lgamma(n - misses + 1)) / math.log(2)


def enough(agree, row_bits):
    """agree: which rows equal the generator's value. row_bits: log2(1 / chance) of agreeing by luck, per row."""
    n, hits = len(agree), int(agree.sum())
    if n < MIN_ROWS or hits < MIN_AGREEMENT * n:
        return False
    counted = agree & (row_bits > 0)
    return counted.sum() >= MIN_ROWS and row_bits[counted].sum() - binomial_bits(n, n - hits) >= MIN_BITS


def decimal_places(x):
    """Fewest decimal places that hold every value (negative: multiples of 10, 100, 1000). None if over six."""
    for places in range(-3, 7):
        if np.allclose(x, np.round(x, places), rtol=0, atol=1e-9):
            return places
    return None


# ---- numbers drawn as a block and scaled: normal, uniform, exponential, lognormal ----

def windows(stream, width, stride):
    starts = np.arange(len(stream) - (width - 1) * stride)
    return stream[starts[:, None] + np.arange(width) * stride]


def standardized(rows):
    rows = rows.astype(np.float32)
    rows -= rows.mean(1, keepdims=True)
    size = np.linalg.norm(rows, axis=1, keepdims=True)
    size[size == 0] = 1
    return rows / size


def build_bank(entries):
    """entries: (kind, seed, stride, number of draws). Returns all windows stacked, their first rows, and entries."""
    parts = [standardized(windows(continuous_stream(kind, seed)[:length], FIRST, stride))
             for kind, seed, stride, length in entries]
    first_rows = np.cumsum([0] + [len(p) for p in parts[:-1]])
    return np.concatenate(parts), first_rows, entries


@lru_cache(maxsize=None)
def main_bank():
    return build_bank([(kind, seed, d, STREAM_LENGTH if d == 1 else STRIDE_OFFSETS)
                       for kind in CONTINUOUS for seed in SEEDS for d in STRIDES])


@lru_cache(maxsize=None)
def extra_bank():
    return build_bank([(kind, seed, 1, EXTRA_LENGTH) for kind in EXTRA_KINDS for seed in MORE_SEEDS])


def best_window(bank, first):
    """The window that correlates best with the first rows: (kind, seed, stride, offset), or None."""
    rows, first_rows, entries = bank
    centered = first - first.mean()
    size = np.linalg.norm(centered)
    if size == 0:
        return None
    r = np.abs(rows @ (centered / size).astype(np.float32))
    best = int(np.argmax(r))
    if r[best] < MIN_CORRELATION:
        return None
    entry = int(np.searchsorted(first_rows, best, side="right")) - 1
    kind, seed, stride, _ = entries[entry]
    return kind, seed, stride, best - int(first_rows[entry])


def fit_line(draws, y, weights):
    slope, intercept = np.polyfit(draws, y, 1, w=weights)
    return intercept, slope


def scaled_match(x, place, logged):
    """Check every row: is x the draws, shifted and scaled (and exponentiated), limited to a range and rounded?"""
    kind, seed, stride, offset = place
    n = min(len(x), (STREAM_LENGTH - offset - 1) // stride + 1)
    x, draws = x[:n], continuous_stream(kind, seed)[offset:offset + n * stride:stride]
    places = decimal_places(x)
    tolerance = 0.65 * 10.0 ** -places if places is not None else 1e-6 * x.std()
    low, high = x.min(), x.max()
    y = np.log(x) if logged else x
    weights = x if logged else np.ones(n)
    use = (x > low) & (x < high) & (np.arange(n) < 60)
    for _ in range(4):
        if use.sum() < 20 or np.ptp(draws[use]) == 0:
            return None
        intercept, slope = fit_line(draws[use], y[use], weights[use])
        line = intercept + slope * draws
        raw = np.exp(np.minimum(line, 700)) if logged else line
        agree = np.abs(x - np.clip(raw, low, high)) <= tolerance
        use = agree & (x > low) & (x < high)
    inside = (raw >= low - tolerance) & (raw <= high + tolerance)
    spread = np.abs(slope) * (raw if logged else 1.0)
    density = 0.4 if kind in NORMAL_KINDS else 1.0
    chance = np.minimum(1.0, 2 * tolerance * density / np.maximum(spread, 1e-300))
    if not enough(agree, np.where(inside, -np.log2(chance), 0.0)):
        return None
    shape = "log scale, " if logged else ""
    return Match(f"{kind}, seed {seed}", f"{shape}offset {offset}, stride {stride}, {agree.sum()} of {n} rows agree")


def match_scaled(x):
    for logged in (False, True):
        if logged and x.min() <= 0:
            continue
        first = np.log(x[:FIRST]) if logged else x[:FIRST]
        for bank in (main_bank, extra_bank):
            place = best_window(bank(), first)
            match = scaled_match(x, place, logged) if place else None
            if match:
                return match
    return None


def match_clipped_normal(x):
    """Normal draws cut off at a minimum or maximum: pick candidates on the rows that were not cut off."""
    first = x[:60]
    kept = np.flatnonzero((first > x.min()) & (first < x.max()))[:FIRST]
    if len(x) < 60 or len(kept) < 30:
        return None
    centered = first[kept] - first[kept].mean()
    size = np.linalg.norm(centered)
    if size == 0:
        return None
    for kind in NORMAL_KINDS:
        for seed in SEEDS:
            rows = standardized(continuous_stream(kind, seed)[np.arange(STRIDE_OFFSETS)[:, None] + kept])
            r = np.abs(rows @ (centered / size).astype(np.float32))
            best = int(np.argmax(r))
            match = scaled_match(x, (kind, seed, 1, best), False) if r[best] >= MIN_CORRELATION else None
            if match:
                return match
    return None


# ---- whole numbers and categories drawn as a block ----

def stream_starts(stride):
    return np.arange(STREAM_LENGTH - (FIRST - 1) * stride)


def match_integers(x):
    """randint-style draws, with the range taken from the column's own minimum and maximum."""
    low, high = int(x.min()), int(x.max())
    row_bits = math.log2(high - low + 1)
    for kind in INTEGER:
        for seed in SEEDS:
            stream = integer_stream(kind, seed, low, high)
            for stride in STRIDES:
                starts = stream_starts(stride)
                for j in range(FIRST):
                    starts = starts[stream[starts + j * stride] == x[j]]
                    if not len(starts):
                        break
                if len(starts):
                    offset = int(starts[0])
                    drawn = stream[offset::stride][:len(x)]
                    agree = drawn == x[:len(drawn)]
                    if enough(agree, np.full(len(agree), row_bits)):
                        return Match(f"{kind}({low} to {high}), seed {seed}",
                                     f"offset {offset}, stride {stride}, {agree.sum()} of {len(agree)} rows agree")
    return None


def same_grouping_starts(stream, stride, groups):
    """Starting points where rows with equal labels have equal draws and rows with different labels do not."""
    starts = stream_starts(stride)
    for rows in groups:
        for row in rows[1:]:
            starts = starts[stream[starts + rows[0] * stride] == stream[starts + row * stride]]
    for i, rows in enumerate(groups):
        for other in groups[:i]:
            starts = starts[stream[starts + rows[0] * stride] != stream[starts + other[0] * stride]]
    return starts


def match_even_choice(codes, k):
    """Categories picked with equal chances, whatever the labels are."""
    first = codes[:FIRST]
    groups = [np.flatnonzero(first == c) for c in range(k) if (first == c).any()]
    for kind in INTEGER:
        for seed in SEEDS:
            stream = integer_stream(kind, seed, 0, k - 1)
            for stride in STRIDES:
                starts = same_grouping_starts(stream, stride, groups)
                if not len(starts):
                    continue
                offset = int(starts[0])
                drawn = stream[offset::stride][:len(codes)]
                draw_for = {int(first[rows[0]]): drawn[rows[0]] for rows in groups}
                agree = np.array([draw_for.get(int(c), -1) == d for c, d in zip(codes, drawn)])
                row_bits = math.log2(k) - math.lgamma(k + 1) / math.log(2) / len(agree)
                if enough(agree, np.full(len(agree), row_bits)):
                    return Match(f"{kind} choice of {k}, seed {seed}",
                                 f"offset {offset}, stride {stride}, {agree.sum()} of {len(agree)} rows agree")
    return None


def label_order_bits(codes):
    """log2(1 / chance) that random draws split perfectly into one interval per category."""
    counts = np.unique(codes, return_counts=True)[1]
    ways = math.lgamma(len(codes) + 1) - sum(math.lgamma(c + 1) for c in counts) - math.lgamma(len(counts) + 1)
    return ways / math.log(2)


def separated(draws, codes):
    """draws: one row per table row, one column per starting point. Where does every category have its own interval?"""
    groups = [draws[codes == c] for c in np.unique(codes)]
    low = np.sort(np.stack([g.min(0) for g in groups]), 0)
    high = np.sort(np.stack([g.max(0) for g in groups]), 0)
    return (high[:-1] < low[1:]).all(0)


def separated_starts(stream, stride, codes):
    """Starting points where the first rows are separated: a few rows everywhere, then more rows where those fit."""
    starts = stream_starts(stride)
    starts = starts[separated(np.lib.stride_tricks.sliding_window_view(stream, len(starts))[::stride][:10], codes[:10])]
    for width in (18, FIRST):
        if len(starts):
            starts = starts[separated(stream[starts + np.arange(width)[:, None] * stride], codes[:width])]
    return starts


def match_weighted_choice(codes):
    """Categories picked with unequal chances: each takes its own interval of one uniform draw, on every row."""
    if len(np.unique(codes[:FIRST])) < 2 or label_order_bits(codes) < MIN_BITS:
        return None
    for kind in UNIFORM_KINDS:
        for seed in SEEDS:
            stream = continuous_stream(kind, seed)
            for stride in STRIDES:
                for offset in separated_starts(stream, stride, codes):
                    drawn = stream[offset::stride][:len(codes)]
                    if separated(drawn[:, None], codes[:len(drawn)])[0] \
                            and label_order_bits(codes[:len(drawn)]) >= MIN_BITS:
                        return Match(f"{kind} weighted choice, seed {seed}",
                                     f"offset {offset}, stride {stride}, all {len(drawn)} rows agree")
    return None


# ---- numbers drawn row by row, mixed with other draws ----

def follow_rows(agrees, n, gap):
    """Can rows 0..n-1 be found in order, each at most gap words after the last? Returns the generator's index.

    agrees(j) says, for each generator (row) and word (column), whether that word gives row j's value.
    """
    reached = agrees(0).copy()
    reached[:, START_WORDS:] = False
    for j in range(1, n):
        total = np.cumsum(reached, axis=1, dtype=np.int32)
        before = np.zeros_like(total)
        before[:, 1:] = total[:, :-1]
        too_early = np.zeros_like(total)
        too_early[:, gap + 1:] = total[:, :-(gap + 1)]
        reached = agrees(j) & (before > too_early)
        if not reached.any():
            return None
    return int(np.flatnonzero(reached.any(1))[0])


def row_by_row_bits(n, chance, gap, generators):
    """Each further row is found by luck with chance at most gap * chance."""
    return -n * math.log2(chance * gap) - math.log2(generators * START_WORDS)


def match_integers_row_by_row(x):
    low, high = int(x.min()), int(x.max())
    size = high - low + 1
    n = min(len(x), 150)
    values = x[:n] - low
    if not 17 <= size <= 1 << 30 or len(np.unique(values)) < 10:
        return None
    for kind in ("python random", "numpy RandomState"):
        python = kind == "python random"
        bits = size.bit_length() if python else (size - 1).bit_length()
        gap = min(MAX_GAP, 1 << (bits - 1))
        if row_by_row_bits(n, 2.0 ** -bits, gap, len(ROW_BY_ROW_SEEDS)) < MIN_BITS:
            continue
        words = np.stack([raw_words(kind, seed) for seed in ROW_BY_ROW_SEEDS])
        draws = words >> (32 - bits) if python else words & ((1 << bits) - 1)
        found = follow_rows(lambda j: draws == values[j], n, gap)
        if found is not None:
            return Match(f"{kind} randint({low} to {high}) row by row, seed {ROW_BY_ROW_SEEDS[found]}",
                         f"first {n} rows agree in order, at most {gap} draws apart")
    return None


@lru_cache(maxsize=None)
def row_by_row_uniforms():
    keys = [(kind, seed) for kind in ("python random", "numpy RandomState") for seed in ROW_BY_ROW_SEEDS]
    words = np.stack([raw_words(*key) for key in keys])
    return keys, ((words[:, :-1] >> 5) * 67108864.0 + (words[:, 1:] >> 6)) / 9007199254740992.0


def likely_limits(value, rounding):
    return {float(value), float(rounding(value)), float(rounding(value / 5) * 5), float(rounding(value / 10) * 10)}


def match_uniform_row_by_row(x):
    places = decimal_places(x)
    n = min(len(x), 120)
    if places is None or places > 4 or len(np.unique(x[:n])) < 15:
        return None
    places = max(places, 0)
    keys, uniforms = row_by_row_uniforms()
    for low in likely_limits(x.min(), np.floor):
        for high in likely_limits(x.max(), np.ceil):
            chance = 10.0 ** -places / (high - low)
            if chance > 1 / 30:
                continue
            gap = int(min(MAX_GAP, 0.5 / chance))
            if row_by_row_bits(n, chance, gap, len(keys)) < MIN_BITS:
                continue
            values = low + (high - low) * uniforms
            found = follow_rows(lambda j: np.abs(values - x[j]) <= 0.5 * 10.0 ** -places + 1e-9, n, gap)
            if found is not None:
                kind, seed = keys[found]
                return Match(f"{kind} uniform({low:g} to {high:g}) row by row, seed {seed}",
                             f"first {n} rows agree in order, at most {gap} draws apart")
    return None


# ---- one column ----

def first_match(attempts):
    """Result of the first attempt that finds something."""
    return next((match for match in (attempt() for attempt in attempts) if match), None)


def numeric_match(x):
    distinct = len(np.unique(x))
    steps = np.diff(x)
    if distinct < 2 or (steps >= 0).all() or (steps <= 0).all():
        return None
    attempts = []
    whole = bool((x == np.round(x)).all() and np.abs(x).max() < 1e7)
    if whole:
        integers = x.astype(np.int64)
        if distinct >= 3 and np.ptp(integers) < 2_000_000:
            attempts.append(lambda: match_integers(integers))
        if distinct <= 8:
            attempts.append(lambda: category_match(np.unique(integers, return_inverse=True)[1]))
    if distinct >= 10:
        if whole:
            attempts.append(lambda: match_integers_row_by_row(integers))
        attempts += [lambda: match_scaled(x), lambda: match_clipped_normal(x), lambda: match_uniform_row_by_row(x)]
    return first_match(attempts)


def category_match(codes):
    k = len(np.unique(codes))
    if not 2 <= k <= 8 or np.bincount(codes[:FIRST]).max() >= 0.9 * FIRST:
        return None
    return first_match([lambda: match_even_choice(codes, k), lambda: match_weighted_choice(codes)])


def find_match(column):
    """The generator that reproduces a pandas column, or None. Blank cells are dropped first."""
    values = column.dropna()
    if len(values) < MIN_ROWS or pd.api.types.is_datetime64_any_dtype(values):
        return None
    numbers = pd.to_numeric(values, errors="coerce")
    if numbers.notna().mean() > 0.95:
        x = numbers.dropna().to_numpy(float)
        x = x[np.isfinite(x)]
        return numeric_match(x) if len(x) >= MIN_ROWS else None
    return category_match(pd.factorize(values.astype(str).str.strip())[0])
