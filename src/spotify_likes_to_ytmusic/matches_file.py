"""Reading and writing matches.csv."""

import csv
import os
from pathlib import Path

from .matching import MATCH_FIELDS


def read_matches(path: Path) -> list:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows):
    """Write atomically: a temp file next to it, then replace. On failure (e.g. the file is
    open in Excel on Windows) the original is untouched and the temp file is removed."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with tmp.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=MATCH_FIELDS, restval="", extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        tmp.replace(path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
