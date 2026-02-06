# Runbook Registry

**Reference guide** | canonical run/test commands (SSOT)

Back: [README.md](README.md)

---

## Scope

- Single source for command invocations referenced by docs and scripts.
- Commands assume repo root unless stated otherwise.
- Use this registry for the exact CLI forms; other docs focus on intent.

## Environment Setup

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| ENV-00 | `python scripts/env/bootstrap_env.py --tool uv` | Print setup commands | stdout | Use `--tool conda|poetry|pip|all`; add `--apply` to execute. |
| ENV-01 | `conda env create -f environment.yml` | Create base dev env | conda env `di-effect` | Activate with `conda activate di-effect`. |
| ENV-02 | `uv venv .venv` | Create uv-managed venv | `.venv/` | Follow with `uv pip sync requirements.lock`. |
| ENV-03 | `uv pip sync requirements.lock` | Sync dev deps via uv | venv site-packages | Run inside the venv or pass `--python`. |
| ENV-04 | `pip install -r requirements-dev.txt` | Baseline dev deps | venv site-packages | Use when uv/conda are unavailable. |

## Policy + Quality Gates

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-01 | `python scripts/run/run_policy.py` | Full policy gate run (SSOT + deps + docs) | stdout | Use for release readiness and SSOT verification. |

## Tests

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-10 | `python scripts/run/run_tests.py` | Default unit + integration run | `var/reports/tests/` | Emits `summary.json` and `summary.md`. |
| RUN-11 | `python scripts/run/run_tests.py --fast` | Fast iteration (no coverage, maxfail=1) | `var/reports/tests/` | Caps failures; disables coverage. |
| RUN-12 | `python scripts/run/run_changed_tests.py` | Diff-based selection | `var/reports/tests/` | Uses `DI_EFFECT_DIFF_BASE` or `origin/master`. |
| RUN-13 | `python scripts/run/run_matrix_tests.py` | Multi-Python matrix | `var/reports/tests/matrix/` | Auto-discovers conda envs. |
| RUN-14 | `python scripts/run/run_mutation_tests.py` | Mutation tests (opt-in) | stdout | Requires `mutmut`. |

## Examples + Scenarios

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-20 | `python scripts/run/run_examples.py` | Core example sweep | stdout | Uses repo `PYTHONPATH`. |
| RUN-21 | `python scripts/run/run_data_platform_examples.py` | Data platform PoCs | stdout + `var/` outputs | Add `--include-e2e` for quant daily flow. |
| RUN-22 | `python scripts/run/run_wsgi_service.py --smoke-test` | WSGI example smoke | stdout | Uses `--port 0` by default. |

## Benchmarks

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-30 | `python scripts/benchmarks/run_benchmarks.py` | Canonical benchmark suite | `var/benchmarks/` | Writes `benchmark_results.json`. |
| RUN-31 | `python -m pytest -o addopts= benchmarks/ --benchmark-json=var/benchmarks/benchmark_results.json` | Smoke benchmark | `var/benchmarks/` | Storage defaults to `var/benchmarks` via pyproject config; override with `--benchmark-storage`. |
| RUN-32 | `python scripts/benchmarks/compare_benchmarks.py var/benchmarks/benchmark_results.json benchmarks/baseline.json --fail` | Compare benchmarks vs baseline | stdout | Positional args; add `--max=0.20` to change regression threshold. |

## Integration Stack

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-40 | `python scripts/run/run_integration_stack.py` | Bring up integration stack | stdout | Docker compose stack; use `up --profile heavy` for MSSQL/DolphinDB. |
| RUN-41 | `python scripts/run/run_integration_suite.py` | Stack + integration suite | `var/reports/tests/` | Runs tests against the stack; reads `.env.integration.local` when present (see `.env.integration.example`). |

## Maintenance

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-50 | `python scripts/maintenance/normalize_var_layout.py --apply` | Normalize `var/` layout | `var/` | Moves legacy paths into canonical tree. |
| RUN-51 | `python scripts/maintenance/clean_artifacts.py --apply --include-var` | Remove legacy artifacts | stdout | Use `--include-tools` when cleaning tool state. |

## Environment Flags (Selected)

- `DI_EFFECT_DIFF_BASE`: base ref for `run_changed_tests.py`.
- `DI_EFFECT_PROPERTY_TESTS`: enable property tests (default off).
- `DI_EFFECT_LEGACY_TESTS`: enable legacy tests (default off).
- `DI_EFFECT_IT_REAL`: enable real connector integration.
- `DI_EFFECT_IT_DUCKDB_PATH`: DuckDB path for integration tests.
- `DI_EFFECT_IT_DOLPHINDB_URL`: DolphinDB URL for E2E runs.
