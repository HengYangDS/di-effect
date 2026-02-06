# Benchmarks

Tracked files:
- `baseline.json`: baseline results snapshot (used for regression checks).
- `baseline_report.md`: baseline markdown report (human-readable snapshot).
- `run_benchmarks.py`: benchmark runner.

Generated outputs:
- `var/reports/benchmarks/benchmark_results.json`: latest results (ignored).
- `var/reports/benchmarks/benchmark_report.md`: latest report (ignored).

Run and compare:
- Run: `python scripts/run_benchmarks.py`
- Smoke (pytest-benchmark): `python -m pytest -o addopts= benchmarks/ --benchmark-storage=var/reports/benchmarks --benchmark-json=var/reports/benchmarks/benchmark_results.json`
- Compare: `python scripts/compare_benchmarks.py var/reports/benchmarks/benchmark_results.json benchmarks/baseline.json --fail`

Refreshing the baseline:
1) Run benchmarks to generate `var/reports/benchmarks/benchmark_results.json`.
2) Replace `benchmarks/baseline.json` with the new results.
3) Copy `var/reports/benchmarks/benchmark_report.md` to `benchmarks/baseline_report.md`.
4) Commit the updated baseline files.
