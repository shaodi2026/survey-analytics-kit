"""Per-question statistics: single choice, multi choice, and scales.

Conventions:
- Missing values (None, or strings that are empty after stripping) are
  excluded from denominators and reported separately as ``missing``.
- ``proportion`` for single choice = count / number of answered records.
- For multi choice, ``proportion`` = count / number of respondents who
  selected at least one option, so proportions can sum to more than 1.
  ``selection_share`` = count / total selections.
- Scale statistics use numeric values only; non-numeric answers count as
  missing. ``stdev`` is the sample standard deviation (n-1 denominator),
  0.0 when fewer than 2 values. ``pstdev`` is the population version.
- Result rows are sorted by count descending, then by string form of the
  value ascending, so output is deterministic.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Mapping, Optional, Sequence

Record = Mapping[str, Any]


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _numeric_values(records: Sequence[Record], field: str) -> tuple[list[float], int]:
    values: list[float] = []
    missing = 0
    for record in records:
        value = record.get(field)
        if isinstance(value, bool) or value is None:
            missing += 1
            continue
        if isinstance(value, (int, float)):
            if isinstance(value, float) and math.isnan(value):
                missing += 1
                continue
            values.append(float(value))
            continue
        if isinstance(value, str):
            text = value.strip()
            if text == "":
                missing += 1
                continue
            try:
                values.append(float(text))
            except ValueError:
                missing += 1
            continue
        missing += 1
    return values, missing


def mean(values: Sequence[float]) -> Optional[float]:
    """Arithmetic mean, or None for an empty sequence."""
    if not values:
        return None
    return sum(values) / len(values)


def median(values: Sequence[float]) -> Optional[float]:
    """Median (average of the two middle values for even n), or None."""
    if not values:
        return None
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _variance(values: Sequence[float], *, sample: bool) -> float:
    n = len(values)
    if n == 0:
        return 0.0
    if sample and n < 2:
        return 0.0
    avg = sum(values) / n
    total = sum((v - avg) ** 2 for v in values)
    return total / (n - 1) if sample else total / n


def stdev(values: Sequence[float]) -> float:
    """Sample standard deviation; 0.0 when fewer than 2 values."""
    return math.sqrt(_variance(values, sample=True))


def pstdev(values: Sequence[float]) -> float:
    """Population standard deviation; 0.0 for an empty sequence."""
    return math.sqrt(_variance(values, sample=False))


def single_choice_stats(
    records: Sequence[Record], field: str
) -> dict[str, Any]:
    """Frequency table for a single-choice question.

    Returns {"field", "answered", "missing", "total",
    "options": [{"value", "count", "proportion"}]}.
    Values are kept in their original type; grouping uses equality, and
    ordering ties break on the string form of the value.
    """
    counts: dict[Any, int] = {}
    order_key: dict[Any, str] = {}
    missing = 0
    for record in records:
        value = record.get(field)
        if _is_missing(value):
            missing += 1
            continue
        if isinstance(value, str):
            value = value.strip()
        counts[value] = counts.get(value, 0) + 1
        order_key[value] = str(value)
    answered = sum(counts.values())
    options = [
        {
            "value": value,
            "count": count,
            "proportion": (count / answered) if answered else 0.0,
        }
        for value, count in counts.items()
    ]
    options.sort(key=lambda row: (-row["count"], order_key[row["value"]]))
    return {
        "field": field,
        "answered": answered,
        "missing": missing,
        "total": len(records),
        "options": options,
    }


def _split_multi(value: Any, delimiter: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        parts = [str(item).strip() for item in value]
        return [p for p in parts if p != ""]
    if isinstance(value, str):
        if value.strip() == "":
            return []
        return [p.strip() for p in value.split(delimiter) if p.strip() != ""]
    return [str(value)]


def multi_choice_stats(
    records: Sequence[Record],
    field: str,
    *,
    delimiter: str = ";",
) -> dict[str, Any]:
    """Frequency table for a multi-choice question.

    Answers may be delimiter-joined strings or lists/tuples/sets.
    Duplicate selections inside one answer count once per respondent.
    Returns {"field", "respondents", "missing", "total",
    "total_selections", "options": [{"value", "count", "proportion",
    "selection_share"}]}.
    """
    counts: dict[str, int] = {}
    respondents = 0
    missing = 0
    total_selections = 0
    for record in records:
        selections = _split_multi(record.get(field), delimiter)
        unique = sorted(set(selections))
        if not unique:
            missing += 1
            continue
        respondents += 1
        total_selections += len(unique)
        for item in unique:
            counts[item] = counts.get(item, 0) + 1
    options = [
        {
            "value": value,
            "count": count,
            "proportion": (count / respondents) if respondents else 0.0,
            "selection_share": (count / total_selections) if total_selections else 0.0,
        }
        for value, count in counts.items()
    ]
    options.sort(key=lambda row: (-row["count"], row["value"]))
    return {
        "field": field,
        "respondents": respondents,
        "missing": missing,
        "total": len(records),
        "total_selections": total_selections,
        "options": options,
    }


def scale_stats(
    records: Sequence[Record],
    field: str,
    *,
    scale_min: Optional[float] = None,
    scale_max: Optional[float] = None,
) -> dict[str, Any]:
    """Descriptive statistics and distribution for a numeric scale.

    When ``scale_min``/``scale_max`` are given, the distribution covers
    every integer point in that inclusive range (zero-filled); values
    outside the range are still counted in ``distribution`` under their
    own value and included in the summary statistics. Without a range,
    the distribution covers the observed values only.

    Returns {"field", "count", "missing", "total", "mean", "median",
    "stdev", "pstdev", "min", "max", "distribution"} where mean/median/
    min/max are None when count is 0. Distribution keys are ints when the
    value is integral, otherwise floats.
    """
    values, missing = _numeric_values(records, field)
    distribution: dict[Any, int] = {}
    if scale_min is not None and scale_max is not None:
        if scale_min > scale_max:
            raise ValueError("scale_min must be <= scale_max")
        point = math.ceil(scale_min)
        last = math.floor(scale_max)
        while point <= last:
            distribution[int(point)] = 0
            point += 1
    for value in values:
        key: Any = int(value) if float(value).is_integer() else value
        distribution[key] = distribution.get(key, 0) + 1
    ordered_distribution = {
        key: distribution[key] for key in sorted(distribution, key=lambda k: float(k))
    }
    return {
        "field": field,
        "count": len(values),
        "missing": missing,
        "total": len(records),
        "mean": mean(values),
        "median": median(values),
        "stdev": stdev(values),
        "pstdev": pstdev(values),
        "min": min(values) if values else None,
        "max": max(values) if values else None,
        "distribution": ordered_distribution,
    }


def top_option(stats_result: Mapping[str, Any]) -> Optional[dict[str, Any]]:
    """Return the most frequent option row, or None when there are none."""
    options = stats_result.get("options") or []
    return dict(options[0]) if options else None
