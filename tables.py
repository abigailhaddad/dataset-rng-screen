"""Read the tables in a CSV, text, Excel, Stata or SAS transport file held in memory."""
import io
import zipfile

import pandas as pd

TEXT_TYPES = (".csv", ".tsv", ".tab", ".txt")
READABLE_TYPES = TEXT_TYPES + (".xlsx", ".dta", ".xpt")
UNREADABLE_TYPES = (".xls", ".xlsb", ".ods", ".sav", ".zsav", ".por", ".rdata", ".rds", ".sas7bdat", ".parquet",
                    ".zip", ".rar", ".7z")   # may hold tables, but this program does not open them
MAX_ROWS = 20000
MAX_UNZIPPED = 300_000_000


class TooBig(Exception):
    """The file would unpack to more than MAX_UNZIPPED bytes."""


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


def read_tables(name, content):
    """Sheet name -> table. The sheet name is empty for files that hold one table."""
    name = name.lower()
    if name.endswith(TEXT_TYPES):
        return {"": read_text(content)}
    if name.endswith(".xlsx"):
        return read_excel(content)
    if name.endswith(".dta"):
        return {"": pd.read_stata(io.BytesIO(content), convert_categoricals=False)}
    if name.endswith(".xpt"):
        return {"": pd.read_sas(io.BytesIO(content), format="xport")}
    raise ValueError(f"not a type this program reads: {name}")
