# Benchmarks

Tracked files:
- `baseline.json`: baseline results snapshot (used for regression checks).
- `baseline_report.md`: baseline markdown report (human-readable snapshot).
- `run_benchmarks.py`: benchmark runner.

Generated outputs:
- `var/benchmarks/benchmark_results.json`: latest results (ignored).
- `var/benchmarks/benchmark_report.md`: latest report (ignored).

Run and compare:
- Run: `python scripts/benchmarks/run_benchmarks.py`
- Smoke (pytest-benchmark): `python -m pytest -o addopts= benchmarks/ --benchmark-json=var/benchmarks/benchmark_results.json`
- Storage defaults to `var/benchmarks` (repo `conftest.py`); override with `--benchmark-storage`.
- Compare: `python scripts/benchmarks/compare_benchmarks.py var/benchmarks/benchmark_results.json benchmarks/baseline.json --fail`

Refreshing the baseline:
1) Run benchmarks to generate `var/benchmarks/benchmark_results.json`.
2) Replace `benchmarks/baseline.json` with the new results.
3) Copy `var/benchmarks/benchmark_report.md` to `benchmarks/baseline_report.md`.
4) Commit the updated baseline files.
