from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


class DataLoadError(RuntimeError):
    """Raised when the dataset cannot be loaded from disk."""


def load_leads_csv(csv_path: str | Path) -> list[dict[str, str]]:
    """
    Loads leads from a CSV file as a list of row dictionaries (raw strings).

    Normalization and validation are done in processor.py to keep concerns split:
    - this module focuses on I/O only
    - processor.py focuses on correctness and data shaping
    """

    path = Path(csv_path)
    if not path.exists():
        raise DataLoadError(f"CSV not found: {path}")
    if not path.is_file():
        raise DataLoadError(f"CSV path is not a file: {path}")

    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                raise DataLoadError("CSV has no header row")
            return [(_strip_dict(row)) for row in reader]
    except OSError as e:
        raise DataLoadError(f"Failed reading CSV: {path}. {e}") from e


def _strip_dict(row: dict[str, str | None]) -> dict[str, str]:
    stripped: dict[str, str] = {}
    for k, v in row.items():
        key = (k or "").strip()
        value = (v or "").strip()
        stripped[key] = value
    return stripped


def write_csv(path: str | Path, rows: Iterable[dict[str, object]], fieldnames: list[str]) -> None:
    """
    Writes a deterministic CSV (stable header order via fieldnames).
    """

    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

