# DriftLens

**Catch tabular data drift before it quietly degrades your model.** DriftLens is a tiny, dependency-free Python CLI that compares a baseline CSV with a current CSV and produces an explainable JSON report—no model training, cloud account, or pandas required.

## Why this project?

Many monitoring tools need a service or a large dependency stack. DriftLens is intentionally transparent and portable: inspect the metrics, run it in CI, or use it as a starting point for your own monitoring pipeline.

## Features

- Automatically handles numeric and categorical columns.
- Uses baseline-quantile bins for numeric features and smoothed Population Stability Index (PSI) for both feature types.
- Reports missing-value rates alongside drift scores.
- Produces stable, machine-readable JSON and a simple severity label.
- Uses only the Python standard library (Python 3.9+).

## Quick start

```bash
python -m pip install .
driftlens examples/baseline.csv examples/current.csv
```

Or run without installing:

```bash
PYTHONPATH=src python -m driftlens examples/baseline.csv examples/current.csv
```

Save the report to a file:

```bash
driftlens examples/baseline.csv examples/current.csv --output report.json
```

Choose the number of quantile bins for numeric columns (default: 10):

```bash
driftlens baseline.csv current.csv --bins 5
```

## Example output

```json
{
  "overall_severity": "high",
  "features": [
    {
      "name": "session_minutes",
      "kind": "numeric",
      "psi": 0.734,
      "severity": "high",
      "baseline_missing_rate": 0.0,
      "current_missing_rate": 0.0,
      "missing_rate_delta": 0.0,
      "baseline_mean": 18.3,
      "current_mean": 42.7
    }
  ]
}
```

PSI guide: `< 0.1` low, `0.1–0.2` moderate, and `>= 0.2` high. These are practical heuristics, not universal statistical guarantees. Review feature-level metrics in context before taking action. Missing rates are reported separately and do not alter the PSI severity.

## CSV expectations

Both files must have the same unique column names and at least one data row. Empty cells count as missing and are excluded from PSI calculations. A column is treated as numeric only when every non-empty value in both files parses as a number; otherwise it is treated as categorical. Numeric bin edges are learned from the baseline, and repeated quantile edges are safely collapsed. Rows with extra fields are rejected.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Limitations

Drift is not the same as model-quality degradation or causation. PSI can be sensitive to sample size and binning, and this first version does not support weights, time windows, schema evolution, or statistical significance testing. Treat the report as a lightweight signal, not an automated retraining decision.

## License

MIT (see [LICENSE](LICENSE)).
