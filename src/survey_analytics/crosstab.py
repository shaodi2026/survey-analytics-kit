"""Cross-tabulation and grouped comparisons.

A crosstab counts records by (row value, column value). Records missing
either field are excluded and reported as ``excluded``. Row and column
labels are sorted by string form for deterministic output. Proportions:
``row_proportions`` divides each cell by its row total (0.0 for an empty
row), ``col_proportions`` divides by its column total.
"""

from __future__ import annotations

from typing import Any, Mapping, Optional, Sequence

from .stats import scale_stats, single_choice_stats

Record = Mapping[str, Any]


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _clean_label(value: Any) -> Any:
    return value.strip() if isinstance(value, str) else value


def crosstab(
    records: Sequence[Record],
    row_field: str,
    col_field: str,
) -> dict[str, Any]:
    """Build a contingency table of row_field x col_field.

    Returns {"row_field", "col_field", "rows", "cols", "counts",
    "row_totals", "col_totals", "total", "excluded",
    "row_proportions", "col_proportions"} where ``counts`` is a list of
    row lists aligned with ``rows`` and ``cols``.
    """
    pair_counts: dict[tuple[Any, Any], int] = {}
    row_labels: set[Any] = set()
    col_labels: set[Any] = set()
    excluded = 0
    for record in records:
        row_value = record.get(row_field)
        col_value = record.get(col_field)
        if _is_missing(row_value) or _is_missing(col_value):
            excluded += 1
            continue
        row_value = _clean_label(row_value)
        col_value = _clean_label(col_value)
        row_labels.add(row_value)
        col_labels.add(col_value)
        pair_counts[(row_value, col_value)] = pair_counts.get((row_value, col_value), 0) + 1

    rows = sorted(row_labels, key=lambda v: str(v))
    cols = sorted(col_labels, key=lambda v: str(v))
    counts: list[list[int]] = []
    row_totals: list[int] = []
    col_totals = [0] * len(cols)
    for row_value in rows:
        row_counts: list[int] = []
        for j, col_value in enumerate(cols):
            count = pair_counts.get((row_value, col_value), 0)
            row_counts.append(count)
            col_totals[j] += count
        counts.append(row_counts)
        row_totals.append(sum(row_counts))
    total = sum(row_totals)

    row_proportions = [
        [(count / row_totals[i]) if row_totals[i] else 0.0 for count in row_counts]
        for i, row_counts in enumerate(counts)
    ]
    col_proportions = [
        [(count / col_totals[j]) if col_totals[j] else 0.0 for j, count in enumerate(row_counts)]
        for row_counts in counts
    ]
    return {
        "row_field": row_field,
        "col_field": col_field,
        "rows": rows,
        "cols": cols,
        "counts": counts,
        "row_totals": row_totals,
        "col_totals": col_totals,
        "total": total,
        "excluded": excluded,
        "row_proportions": row_proportions,
        "col_proportions": col_proportions,
    }


def _group_records(
    records: Sequence[Record], group_field: str
) -> tuple[dict[Any, list[Record]], int]:
    groups: dict[Any, list[Record]] = {}
    excluded = 0
    for record in records:
        value = record.get(group_field)
        if _is_missing(value):
            excluded += 1
            continue
        value = _clean_label(value)
        groups.setdefault(value, []).append(record)
    return groups, excluded


def group_scale_stats(
    records: Sequence[Record],
    group_field: str,
    scale_field: str,
    *,
    scale_min: Optional[float] = None,
    scale_max: Optional[float] = None,
) -> dict[str, Any]:
    """Scale statistics per group, e.g. satisfaction mean by age group.

    Returns {"group_field", "scale_field", "excluded",
    "groups": [{"group", "count", "missing", "mean", "median", "stdev",
    "min", "max", "distribution"}]} with groups sorted by label.
    """
    groups, excluded = _group_records(records, group_field)
    rows: list[dict[str, Any]] = []
    for label in sorted(groups, key=lambda v: str(v)):
        stats = scale_stats(
            groups[label], scale_field, scale_min=scale_min, scale_max=scale_max
        )
        rows.append(
            {
                "group": label,
                "count": stats["count"],
                "missing": stats["missing"],
                "mean": stats["mean"],
                "median": stats["median"],
                "stdev": stats["stdev"],
                "min": stats["min"],
                "max": stats["max"],
                "distribution": stats["distribution"],
            }
        )
    return {
        "group_field": group_field,
        "scale_field": scale_field,
        "excluded": excluded,
        "groups": rows,
    }


def group_single_choice_stats(
    records: Sequence[Record],
    group_field: str,
    choice_field: str,
) -> dict[str, Any]:
    """Single-choice frequency table per group.

    Returns {"group_field", "choice_field", "excluded",
    "groups": [{"group", "answered", "missing", "options"}]}.
    """
    groups, excluded = _group_records(records, group_field)
    rows: list[dict[str, Any]] = []
    for label in sorted(groups, key=lambda v: str(v)):
        stats = single_choice_stats(groups[label], choice_field)
        rows.append(
            {
                "group": label,
                "answered": stats["answered"],
                "missing": stats["missing"],
                "options": stats["options"],
            }
        )
    return {
        "group_field": group_field,
        "choice_field": choice_field,
        "excluded": excluded,
        "groups": rows,
    }
