"""CSV import and cleaning for survey responses.

Cleaning rules (all deterministic and documented):
- String values are stripped of surrounding whitespace.
- Missing tokens (case-insensitive for ASCII tokens): "", "NA", "N/A",
  "null", "NULL", "None", "-", "--", "无", "未填写", "不知道" is NOT missing
  (it can be a real answer), so it is kept. Missing values become None.
- Numeric fields listed in ``numeric_fields`` are converted to int when the
  text is an integer literal, otherwise to float. A value that cannot be
  parsed becomes None and is counted as a type error.
- Outliers: when ``numeric_ranges`` gives (low, high) for a field and a
  parsed value falls outside, ``outlier_strategy`` decides the outcome:
  "null" (default, value becomes None), "clip" (clamped to the bound),
  or "drop" (the whole row is dropped).
- Required fields: a row whose required field is None after cleaning is
  dropped.
- De-duplication: if ``id_field`` is given, the first row per id value is
  kept (rows with a None id are kept and never treated as duplicates of
  each other). Without ``id_field``, fully identical cleaned rows are
  de-duplicated, keeping the first occurrence.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field as dc_field
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence, Union

DEFAULT_MISSING_TOKENS = frozenset(
    {"", "na", "n/a", "null", "none", "-", "--", "无", "未填写"}
)

Record = dict[str, Any]


@dataclass
class CleaningReport:
    """Counts describing what cleaning changed."""

    total_in: int = 0
    total_out: int = 0
    duplicates_removed: int = 0
    rows_dropped_missing_required: int = 0
    rows_dropped_outlier: int = 0
    missing_counts: dict[str, int] = dc_field(default_factory=dict)
    outlier_counts: dict[str, int] = dc_field(default_factory=dict)
    type_error_counts: dict[str, int] = dc_field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_in": self.total_in,
            "total_out": self.total_out,
            "duplicates_removed": self.duplicates_removed,
            "rows_dropped_missing_required": self.rows_dropped_missing_required,
            "rows_dropped_outlier": self.rows_dropped_outlier,
            "missing_counts": dict(self.missing_counts),
            "outlier_counts": dict(self.outlier_counts),
            "type_error_counts": dict(self.type_error_counts),
        }


def _is_missing_token(text: str, missing_tokens: frozenset[str]) -> bool:
    return text.strip().lower() in missing_tokens


def _parse_number(text: str) -> Union[int, float]:
    stripped = text.strip()
    try:
        return int(stripped)
    except ValueError:
        return float(stripped)


def load_csv_text(text: str) -> list[Record]:
    """Parse CSV text with a header row into a list of raw string records."""
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        return []
    records: list[Record] = []
    for row in reader:
        record: Record = {}
        for key, value in row.items():
            if key is None:
                continue
            record[key.strip()] = "" if value is None else value
        records.append(record)
    return records


def load_csv(path: Union[str, Path]) -> list[Record]:
    """Load a CSV file (UTF-8, BOM tolerated) into raw string records."""
    text = Path(path).read_text(encoding="utf-8-sig")
    return load_csv_text(text)


def clean_records(
    records: Sequence[Mapping[str, Any]],
    *,
    id_field: Optional[str] = None,
    required_fields: Optional[Iterable[str]] = None,
    numeric_fields: Optional[Iterable[str]] = None,
    numeric_ranges: Optional[Mapping[str, tuple[float, float]]] = None,
    outlier_strategy: str = "null",
    missing_tokens: Optional[Iterable[str]] = None,
) -> tuple[list[Record], CleaningReport]:
    """Clean raw records and return (cleaned_records, report).

    See the module docstring for the exact rules. ``outlier_strategy``
    must be one of "null", "clip", "drop".
    """
    if outlier_strategy not in ("null", "clip", "drop"):
        raise ValueError(
            f"outlier_strategy must be 'null', 'clip' or 'drop', got {outlier_strategy!r}"
        )
    tokens = (
        DEFAULT_MISSING_TOKENS
        if missing_tokens is None
        else frozenset(t.strip().lower() for t in missing_tokens)
    )
    required = list(required_fields or [])
    numeric = list(numeric_fields or [])
    ranges = dict(numeric_ranges or {})
    for name, bounds in ranges.items():
        low, high = bounds
        if low > high:
            raise ValueError(f"numeric_ranges[{name!r}] has low > high")

    report = CleaningReport(total_in=len(records))
    cleaned: list[Record] = []
    seen_keys: set[Any] = set()

    for raw in records:
        record: Record = {}
        drop_for_outlier = False
        for key, value in raw.items():
            name = str(key).strip()
            if value is None:
                record[name] = None
                report.missing_counts[name] = report.missing_counts.get(name, 0) + 1
                continue
            if isinstance(value, str):
                text = value.strip()
                if _is_missing_token(text, tokens):
                    record[name] = None
                    report.missing_counts[name] = report.missing_counts.get(name, 0) + 1
                    continue
                if name in numeric:
                    try:
                        number = _parse_number(text)
                    except ValueError:
                        record[name] = None
                        report.type_error_counts[name] = (
                            report.type_error_counts.get(name, 0) + 1
                        )
                        continue
                    record[name] = number
                else:
                    record[name] = text
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                record[name] = value
            else:
                record[name] = value

        # Numeric fields that were absent from the raw row stay absent;
        # fields present but non-string numbers are already kept above.
        for name in numeric:
            if name in record and isinstance(record[name], str):
                try:
                    record[name] = _parse_number(record[name])
                except ValueError:
                    record[name] = None
                    report.type_error_counts[name] = (
                        report.type_error_counts.get(name, 0) + 1
                    )

        # Outlier handling.
        for name, (low, high) in ranges.items():
            value = record.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if value < low or value > high:
                    report.outlier_counts[name] = report.outlier_counts.get(name, 0) + 1
                    if outlier_strategy == "null":
                        record[name] = None
                    elif outlier_strategy == "clip":
                        record[name] = low if value < low else high
                        if float(record[name]).is_integer() and isinstance(value, int):
                            record[name] = int(record[name])
                    else:  # drop
                        drop_for_outlier = True
        if drop_for_outlier:
            report.rows_dropped_outlier += 1
            continue

        # Required fields.
        if any(record.get(name) is None for name in required):
            report.rows_dropped_missing_required += 1
            continue

        # De-duplication.
        if id_field is not None:
            id_value = record.get(id_field)
            if id_value is not None:
                if id_value in seen_keys:
                    report.duplicates_removed += 1
                    continue
                seen_keys.add(id_value)
        else:
            key = tuple(sorted((k, repr(v)) for k, v in record.items()))
            if key in seen_keys:
                report.duplicates_removed += 1
                continue
            seen_keys.add(key)

        cleaned.append(record)

    report.total_out = len(cleaned)
    return cleaned, report


def import_csv(
    path: Union[str, Path],
    **clean_kwargs: Any,
) -> tuple[list[Record], CleaningReport]:
    """Load a CSV file and clean it in one call."""
    return clean_records(load_csv(path), **clean_kwargs)
