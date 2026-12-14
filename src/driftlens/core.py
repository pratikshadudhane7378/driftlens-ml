"""Dependency-free CSV drift analysis using smoothed Population Stability Index."""

import csv
import math
from bisect import bisect_right
from pathlib import Path

_EPSILON = 1e-6


def _read_csv(path):
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = reader.fieldnames
        if not columns or any(not name for name in columns):
            raise ValueError(f"{path}: CSV must have a non-empty header")
        if len(set(columns)) != len(columns):
            raise ValueError(f"{path}: CSV column names must be unique")

        rows = []
        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"{path}:{line_number}: row has more values than the header")
            if all(value is None for value in row.values()):
                continue
            values = {name: (row.get(name) or "").strip() for name in columns}
            rows.append(values)

    if not rows:
        raise ValueError(f"{path}: CSV must contain at least one non-empty data row")
    return columns, rows


def _parse_number(value):
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _severity(psi):
    if psi >= 0.2:
        return "high"
    if psi >= 0.1:
        return "moderate"
    return "low"


def _psi(expected_counts, actual_counts):
    expected_total = sum(expected_counts)
    actual_total = sum(actual_counts)
    bucket_count = len(expected_counts)
    score = 0.0

    for expected, actual in zip(expected_counts, actual_counts):
        expected_share = (expected + _EPSILON) / (expected_total + _EPSILON * bucket_count)
        actual_share = (actual + _EPSILON) / (actual_total + _EPSILON * bucket_count)
        score += (actual_share - expected_share) * math.log(actual_share / expected_share)
    return score


def _missing_rate(values):
    return sum(value == "" for value in values) / len(values)


def _analyze_feature(name, baseline, current, bins):
    baseline_values = [value for value in baseline if value != ""]
    current_values = [value for value in current if value != ""]
    parsed = [_parse_number(value) for value in baseline_values + current_values]
    is_numeric = bool(parsed) and all(value is not None for value in parsed)

    if is_numeric:
        baseline_numbers = [_parse_number(value) for value in baseline_values]
        current_numbers = [_parse_number(value) for value in current_values]
        ordered = sorted(baseline_numbers)
        edges = sorted({
            ordered[min(len(ordered) - 1, (len(ordered) * index) // bins)]
            for index in range(1, bins)
        })
        baseline_counts = [0] * (len(edges) + 1)
        current_counts = [0] * (len(edges) + 1)
        for value in baseline_numbers:
            baseline_counts[bisect_right(edges, value)] += 1
        for value in current_numbers:
            current_counts[bisect_right(edges, value)] += 1
        kind = "numeric"
        psi = _psi(baseline_counts, current_counts)
        baseline_mean = sum(baseline_numbers) / len(baseline_numbers) if baseline_numbers else None
        current_mean = sum(current_numbers) / len(current_numbers) if current_numbers else None
    else:
        categories = sorted(set(baseline_values) | set(current_values))
        baseline_counts = [baseline_values.count(category) for category in categories]
        current_counts = [current_values.count(category) for category in categories]
        if not categories:
            baseline_counts = current_counts = [0]
        kind = "categorical"
        psi = _psi(baseline_counts, current_counts)
        baseline_mean = current_mean = None

    baseline_missing_rate = _missing_rate(baseline)
    current_missing_rate = _missing_rate(current)
    return {
        "name": name,
        "kind": kind,
        "psi": round(psi, 6),
        "severity": _severity(psi),
        "baseline_missing_rate": round(baseline_missing_rate, 6),
        "current_missing_rate": round(current_missing_rate, 6),
        "missing_rate_delta": round(current_missing_rate - baseline_missing_rate, 6),
        "baseline_mean": round(baseline_mean, 6) if baseline_mean is not None else None,
        "current_mean": round(current_mean, 6) if current_mean is not None else None,
    }


def analyze_files(baseline_path, current_path, bins=10):
    """Compare two CSV files and return a JSON-serializable feature report."""
    if not isinstance(bins, int) or isinstance(bins, bool) or bins < 2:
        raise ValueError("bins must be an integer of at least 2")

    baseline_columns, baseline_rows = _read_csv(baseline_path)
    current_columns, current_rows = _read_csv(current_path)
    if baseline_columns != current_columns:
        raise ValueError("baseline and current CSVs must have identical column names in the same order")

    features = [
        _analyze_feature(
            name,
            [row[name] for row in baseline_rows],
            [row[name] for row in current_rows],
            bins,
        )
        for name in baseline_columns
    ]
    severity_order = {"low": 0, "moderate": 1, "high": 2}
    overall = max(features, key=lambda feature: severity_order[feature["severity"]])
    return {"overall_severity": overall["severity"], "features": features}
