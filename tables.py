"""Read the tables in a CSV, text, Excel, SPSS, Stata, SAS or R file held in memory, or in a zip of those."""
import io
import multiprocessing
import tempfile
import zipfile
from pathlib import Path

import pandas as pd
import pyreadr
import pyreadstat

TEXT_TYPES = (".csv", ".tsv", ".tab", ".txt")
SPSS_TYPES = (".sav", ".zsav", ".por")
R_TYPES = (".rdata", ".rda", ".rds")
MEMBER_TYPES = TEXT_TYPES + (".xlsx", ".xls", ".dta", ".xpt", ".sas7bdat") + SPSS_TYPES + R_TYPES
READABLE_TYPES = MEMBER_TYPES + (".zip",)
UNREADABLE_TYPES = (".xlsb", ".ods", ".parquet", ".rar", ".7z")   # may hold tables, but this program does not open them
MAX_ROWS = 20000
MAX_UNZIPPED = 300_000_000


class TooBig(Exception):
    """The file would unpack to more than MAX_UNZIPPED bytes."""


class Crashed(Exception):
    """A child process ended without an answer."""


def read_text(content):
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    separator = max([",", ";", "\t"], key=text[:5000].count)
    return pd.read_csv(io.StringIO(text), sep=separator, decimal="," if separator == ";" else ".", nrows=MAX_ROWS,
                       on_bad_lines="skip")


def read_excel(content):
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if sum(item.file_size for item in archive.infolist()) > MAX_UNZIPPED:
            raise TooBig("workbook unpacks to too much data")
    return pd.read_excel(io.BytesIO(content), sheet_name=None, nrows=MAX_ROWS)


def send_result(function, arguments, connection):
    try:
        connection.send((function(*arguments), None))
    except Exception as error:
        connection.send((None, repr(error)))


def run_apart(function, *arguments):
    """function(*arguments) in a child process. Some damaged files crash C libraries, which no except clause can catch."""
    context = multiprocessing.get_context("fork")
    receiving, sending = context.Pipe(duplex=False)
    child = context.Process(target=send_result, args=(function, arguments, sending))
    child.start()
    sending.close()   # so that recv ends when the child dies
    try:
        try:
            result, error = receiving.recv()
        except EOFError:
            child.join()
            raise Crashed(f"the process ended with code {child.exitcode}") from None
    finally:
        child.kill()   # it may still be running if the wait was interrupted
        child.join()
        receiving.close()
    if error:
        raise ValueError(error)
    return result


def read_from_disk(reader, suffix, content):
    """For the libraries that read a file only from a path."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / f"file{suffix}"
        path.write_bytes(content)
        return reader(str(path))


def read_spss(name, content):
    reader = pyreadstat.read_por if name.endswith(".por") else pyreadstat.read_sav
    return read_from_disk(lambda path: reader(path, row_limit=MAX_ROWS)[0], Path(name).suffix, content)


def read_r(name, content):
    objects = read_from_disk(pyreadr.read_r, Path(name).suffix, content)
    return {str(key or ""): table.head(MAX_ROWS) for key, table in objects.items()}


def read_zip(content):
    """The tables of every readable file in a zip. A zip inside a zip is not opened."""
    tables = {}
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        members = [item for item in archive.infolist()
                   if item.filename.lower().endswith(MEMBER_TYPES) and not item.filename.startswith("__MACOSX/")]
        if sum(item.file_size for item in members) > MAX_UNZIPPED:
            raise TooBig("zip unpacks to too much data")
        for member in members:
            for sheet, table in read_tables(member.filename, archive.read(member)).items():
                tables[f"{member.filename} {sheet}".strip()] = table
    return tables


def read_sas(content, format):
    """Without an encoding pandas gives text as bytes, which then fails as UTF-8. latin-1 reads any byte, as in read_text."""
    return pd.read_sas(io.BytesIO(content), format=format, encoding="latin-1")


def read_tables(name, content):
    """Sheet name -> table. The sheet name is empty for files that hold one table."""
    name = name.lower()
    if name.endswith(".zip"):
        return read_zip(content)
    if name.endswith(SPSS_TYPES):
        return {"": read_spss(name, content)}
    if name.endswith(R_TYPES):
        return read_r(name, content)
    if name.endswith(".xls"):
        return pd.read_excel(io.BytesIO(content), sheet_name=None, nrows=MAX_ROWS, engine="xlrd")
    if name.endswith(".sas7bdat"):
        return {"": read_sas(content, "sas7bdat").head(MAX_ROWS)}
    if name.endswith(TEXT_TYPES):
        return {"": read_text(content)}
    if name.endswith(".xlsx"):
        return read_excel(content)
    if name.endswith(".dta"):
        return {"": pd.read_stata(io.BytesIO(content), convert_categoricals=False)}
    if name.endswith(".xpt"):
        return {"": read_sas(content, "xport")}
    raise ValueError(f"not a type this program reads: {name}")
