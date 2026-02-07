# Benchmarks

Tracked files:
- `baseline.json`: baseline results snapshot (used for regression checks).
- `baseline_report.md`: baseline markdown report (human-readable snapshot).
- `run_benchmarks.py`: benchmark runner.

Generated outputs:
- `var/benchmarks/benchmark_results.json`: latest results (ignored).
- `var/benchmarks/benchmark_report.md`: latest report (ignored).

Run and compare:
- Run: RUN-30
- Smoke (pytest-benchmark): RUN-31
- Storage defaults to `var/benchmarks` (pyproject config); when using `-o addopts=`, pass `--benchmark-storage=var/benchmarks` and `python -B` (RUN-31 does).
- `.benchmarks` storage is normalized to `var/benchmarks`.
- Compare: RUN-32

Refreshing the baseline:
0) Use Python 3.13 (supported max) for baseline snapshots.
1) Run benchmarks to generate `var/benchmarks/benchmark_results.json`.
2) Replace `benchmarks/baseline.json` with the new results.
3) Copy `var/benchmarks/benchmark_report.md` to `benchmarks/baseline_report.md`.
4) Commit the updated baseline files.
