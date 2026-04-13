# Testing Strategy

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

**Reference guide** | test layers, property tests, scenario coverage

Back: [Guides - Reference](README.md)

## Goals

- Keep core tests deterministic and fast across Python 3.6-3.13.
- Add modern property-based checks without breaking the Python-version matrix.
- Validate end-to-end data-platform scenarios that mirror A-share workflows.
- Make failures observable (artifacts + optional Allure), not only red/green.

______________________________________________________________________

## Runbook Registry (SSOT)

Canonical command forms live in [Runbook Registry](runbook-registry.md). Use the registry
for exact CLI invocations; this guide focuses on intent.

______________________________________________________________________

## Policy Gates (SSOT)

- [RUN-01](runbook-registry.md) is the full policy gate (SSOT + deps + docs).
- [RUN-08](runbook-registry.md) checks package build targets (Hatch wheel include/sources).
- [SSOT-26](runbook-registry.md) enforces metadata blocks after the H1 in SSOT docs.

______________________________________________________________________

## Test Layers (MECE)

1. **Unit tests (default):** pure functions, adapters, validation, policy. Always on.
1. **Property tests (opt-in):** generative invariants for pure logic (Hypothesis).
1. **Integration tests (default):** connectors + lightweight scenario smoke (stubs by default; set
   `DI_EFFECT_IT_REAL=1` + env vars for real connectors).
1. **E2E tests (opt-in):** env + services; require `DI_EFFECT_IT_REAL=1` plus service env vars for
   full A-share flows. Default folder mapping:

- [`tests/unit/<component>/`](../../../tests/unit/) -> `unit`
- [`tests/integration/<component>/`](../../../tests/integration/) -> `integration`
- [`tests/e2e/<domain>/`](../../../tests/e2e/) -> `e2e`
- [`tests/property/<component>/`](../../../tests/property/) -> `property` (keeps component labels aligned to packages)

Policy gate `check_test_layout` enforces that layer roots contain only component folders.

______________________________________________________________________

## Property-Based Tests (Hypothesis)

- Enabled only when `DI_EFFECT_PROPERTY_TESTS=1`.
- This avoids skips in the 3.6-3.13 matrix while still using modern tooling in 3.10+.
- Property tests must be deterministic: fixed settings, explicit assumptions, no time-based input.
- Do not import Hypothesis at module import time (avoid import errors when deselected).

______________________________________________________________________

## A-Share Scenario Coverage

Focus on quant mid/low frequency workflows:

- **Daily/Minute**: price bars, factors, backtest, live signal prep.
- **Fundamentals PIT**: three-statement tables with announcement dates.
- **Operational reality**: overwrite upstream, PIT via publish-date validity windows.

The goal is not a synthetic demo, but realistic research -> backtest -> live handoff.

______________________________________________________________________

## Observability

- Allure report (HTML) for full runs when `--allure` is enabled.
- Enable with `python -m scripts.run.run_tests --allure` (or `--allure-single-file`).
- Attach payloads (JSON) for scenario tests.
- Keep logs and artifacts in `var/reports/tests/` (override with `--report-dir` or
  `DI_EFFECT_TEST_REPORT_DIR`) for audits.
- Default Allure output (when enabled): `var/reports/tests/allure-results/` and
  `var/reports/tests/allure-report/`.
- Allure categories in [`tests/allure_categories.json`](../../../tests/allure_categories.json)
  bucket common failures (assertion, dependency, authentication/authorization, database, data
  quality, import, network, filesystem, timeouts).
- Allure environment properties include git branch/commit/dirty state when available.
- Failed tests attach traceback, stdout/stderr, and captured logs to Allure (truncated to keep
  reports lean).

Test summaries:

- [RUN-10](runbook-registry.md) emits `summary.json` and `summary.md` (defaults to `var/reports/tests/summary.*`).
- Control output with `DI_EFFECT_TEST_REPORT=1`, `DI_EFFECT_TEST_REPORT_DIR`, and
  `DI_EFFECT_TEST_REPORT_NAME`.
- Allure paths are recorded in the summary when `--allure` is used.
- JUnit/Coverage paths are recorded in the summary when run via [RUN-10](runbook-registry.md) (including `--coverage-json`
  outputs).
- `junit.xml` and `coverage.xml` are emitted under `var/reports/tests/` unless overridden with
  `--junit-xml` or `--coverage-xml`.
- Summaries include a module table and a classification audit (missing layer/component/module
  samples).

______________________________________________________________________

## Artifact Layout (var/)

- Runtime test artifacts must live under `var/` to keep the repo root clean.
- Test outputs: `var/reports/tests/` (junit.xml, coverage.xml, htmlcov, allure results/report,
  pytest temp dirs).
- Caches: `var/cache/pytest_cache` (pytest), `var/cache/hypothesis` (Hypothesis database),
  `var/cache/mypy` and `var/cache/ruff` (lint).
- E2E artifacts: `var/artifacts/e2e/` (pipeline payloads and output files).
- Local data: `var/data/` (DuckDB/SQLite files for integration tests).
- Tool state: `var/tools/<tool>/` (Integration/Airflow/Dagster/DataHub/dbt/BI).
- Use [RUN-50](runbook-registry.md) to move non-canonical outputs into
  the canonical tree.
- Use [RUN-51](runbook-registry.md) to remove non-canonical root
  artifacts.

______________________________________________________________________

## Test Utilities

- Factories live in [`tests/_factories.py`](../../../tests/_factories.py) for `RunContext`,
  `AdapterContext`, `StepSpec`, and `PipelineSpec`.
- Snapshots live in [`tests/snapshots/`](../../../tests/snapshots/) and are managed by
  [`tests/_snapshots.py`](../../../tests/_snapshots.py).
- Set `DI_EFFECT_SNAPSHOT_UPDATE=1` to update snapshots (override root with
  `DI_EFFECT_SNAPSHOT_DIR`).

______________________________________________________________________

## Agile Execution

Canonical CLI forms live in [Runbook Registry](runbook-registry.md). Guidance:

- Fast iteration uses [RUN-11](runbook-registry.md) (`--fast`: no coverage, maxfail=1).
- Focused runs use [RUN-10](runbook-registry.md) with coverage/workers/maxfail overrides.
- Diff-based selection uses [RUN-12](runbook-registry.md); use `--print-only` to preview.
- justfile shortcuts wrap the same runbook commands.

______________________________________________________________________

## Diff Coverage

Use [RUN-10](runbook-registry.md) to emit `coverage.json`, then gate diffs with [RUN-07](runbook-registry.md). See
[Runbook Registry](runbook-registry.md) for the canonical commands.

______________________________________________________________________

## Coverage Targets and Hotspots

- Targets: line >= 95%, branch >= 90%, critical paths >= 100%.
- Use `var/reports/tests/coverage.xml` ([RUN-10](runbook-registry.md)) to identify hotspots before adding regressions.

Current hotspot clusters to prioritize when adding regression tests:

- [`packages/di-effect-core/src/di_effect_core/serde/__init__.py`](../../../packages/di-effect-core/src/di_effect_core/serde/__init__.py)
  (core serialization)
- [`packages/di-effect-core/src/di_effect_core/result/safe.py`](../../../packages/di-effect-core/src/di_effect_core/result/safe.py)
  (Result wrappers)
- [`packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/__init__.py`](../../../packages/di-effect-dataeng/src/di_effect_dataeng/io_connectors/__init__.py)
  (connector adapters)
- [`packages/di-effect-data/src/di_effect_data/memmap/__init__.py`](../../../packages/di-effect-data/src/di_effect_data/memmap/__init__.py)
  (memmap storage)
- [`packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py`](../../../packages/di-effect-stdlib/src/di_effect_stdlib/io/path_scan.py)
  (path scanning helpers)

______________________________________________________________________

## Mutation Testing

- [RUN-14](runbook-registry.md) runs optional mutation tests (requires `mutmut`).

______________________________________________________________________

## Allure Report Structure

- **Epic/Feature/Story (Behaviors view)**: default mapping is layer -> epic; component -> feature
  (or module when no component); module -> story when component exists. Explicit `@epic` /
  `@feature` / `@story` labels take precedence.
- **Parent suite**: test layer (`Unit`, `Integration`, `E2E`, `Property`).
- **Suite**: component folder (ex: `di_effect_core`) or module when no component folder.
- **Sub-suite**: module name (with `test_` prefix stripped).
- **Labels**: `layer`, `component`, `module`, plus `requires_env` / `requires_optional` (CSV list)
  when gated.
- **Tags**: `unit`, `integration`, `e2e`, `property`, `slow`, `requires_env`, `requires_optional`.

Recommended attachments:

- Mermaid graph for pipelines.
- Data quality reports (row count / schema / drift).
- Governance payloads (data map, OpenLineage, audit events).

______________________________________________________________________

## Zero-Skip Rule

The default matrix run must be green with **zero skips**. Opt-in suites are deselected (not skipped)
unless explicitly enabled. Use `@pytest.mark.requires_env(...)` /
`@pytest.mark.requires_optional(...)` to deselect gated tests.

______________________________________________________________________

## Matrix Execution

- [RUN-13](runbook-registry.md) auto-discovers conda envs and constrains versions from `di-effect-core` `requires-python`.
- It honors `CONDA_EXE`, `CONDA_PREFIX`, and `MAMBA_ROOT_PREFIX`, then falls back to
  `conda info --base` if available.
- Env names `py36`, `py37`, ... resolve to `<conda-base>/envs/<name>` (covers D: installs without
  manual paths).
- You can still override per-version with `--python36` / `--python37` etc.
- Matrix runs emit per-env summaries in `<reports-dir>/<env>/summary.*` and a consolidated
  `matrix-summary.*` in `<reports-dir>`.
- Matrix summary tables include Allure report paths when `--allure` is enabled.

______________________________________________________________________

## Tests vs Examples (Boundary)

- **Examples** are runnable narratives for users (low boilerplate, high clarity).
- **Tests** are verification artifacts (assertions, invariants, regression safety).
- Examples must never be the only place a behavior is validated.
- Tests should not double as usage docs; examples should not hide failure cases.
