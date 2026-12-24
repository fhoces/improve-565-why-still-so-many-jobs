"""Chunked reader of the packed IPUMS USA extract (one file, five samples).

The file is read straight from the .csv.gz, never unpacked to disk, and only the
columns that are asked for. The reader stops with a clear message when the file,
a column or a sample is missing, or when the file is cut short.
"""
import gzip
import os
import sys
import zlib

import pandas as pd

# IPUMS sample identifier -> (the name of the author's raw file, the year the author's code gives it)
SAMPLES = {
    198001: ("1980", 1980),
    199001: ("1990", 1990),
    200001: ("2000", 2000),
    200803: ("2006-2008", 2007),
    201201: ("2012", 2012),
}
CHUNK_ROWS = 1_000_000


def stop(message):
    sys.exit("STOP: " + message)


def read_chunks(path, columns, chunk_rows=CHUNK_ROWS, require_all=True):
    """Yield (sample code, rows of that sample) piece by piece, in file order."""
    if not os.path.isfile(path):
        stop(f"the IPUMS extract is not at {path}. See README.md, 'The data'.")
    columns = list(dict.fromkeys(["SAMPLE"] + list(columns)))
    try:
        with gzip.open(path, "rt") as f:
            header = [c.strip().strip('"') for c in f.readline().split(",")]
    except (OSError, EOFError, zlib.error) as e:
        stop(f"the extract cannot be opened as a packed CSV file ({e}).")
    missing = [c for c in columns if c not in header]
    if missing:
        stop("the extract lacks the variable(s) " + ", ".join(missing))
    seen = set()
    try:
        for piece in pd.read_csv(path, usecols=columns, chunksize=chunk_rows,
                                 compression="gzip", dtype="float64", engine="c"):
            if piece["SAMPLE"].isna().any():
                stop("a row has no SAMPLE value.")
            for code, rows in piece.groupby("SAMPLE", sort=True):
                code = int(code)
                if code not in SAMPLES:
                    stop(f"the extract holds sample {code}, which the study does not use.")
                seen.add(code)
                yield code, rows
    except (EOFError, zlib.error, gzip.BadGzipFile) as e:
        stop(f"the extract is cut short or damaged ({e}).")
    absent = [f"{s} ({SAMPLES[s][0]})" for s in SAMPLES if s not in seen]
    if absent and require_all:
        stop("the extract has no rows for sample(s) " + ", ".join(absent))
