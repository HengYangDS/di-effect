# Testing Strategy

- **Status**: Active
- **Last Updated**: 2026-02-10
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

**Reference guide** | test layers, property tests, scenario coverage

Back: [README.md](README.md)

______________________________________________________________________

## Goals

- Keep core tests deterministic and fast across Python 3.6-3.13.
- Add modern property-based checks without breaking the legacy matrix.
- Validate end-to-end data-platform scenarios that mirror A-share workflows.
- Make failures observable (Allure + artifacts), not just red/green.

______________________________________________________________________

## Runbook Registry (SSOT)

Canonical command forms live in [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md).
Use the registry for exact CLI invocations; this guide focuses on intent.

______________________________________________________________________

## Policy Gates (SSOT)

- RUN-01 is the full policy gate (SSOT + deps + docs).
- RUN-08 checks package build targets (Hatch wheel include/sources).
- SSOT-26 enforces metadata blocks after the H1 in SSOT docs.

______________________________________________________________________

## Test Layers (MECE)

1. **Unit tests (default):** pure functions, adapters, validation, policy. Always on.
1. **Property tests (opt-in):** generative invariants for pure logic (Hypothesis).
1. **Integration tests (default):** connectors + lightweight scenario smoke (stubs by default; set `DI_EFFECT_IT_REAL=1` + env vars for real connectors).
1. **E2E tests (opt-in):** env + services; require `DI_EFFECT_IT_REAL=1` plus service env vars for full A-share flows.
   Default folder mapping:

- `tests/unit/<component>/` -> `unit`
- `tests/integration/<component>/` -> `integration`
- `tests/e2e/<domain>/` -> `e2e`
- `tests/property/<component>/` -> `property` (keeps component labels aligned to packages)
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

- Allure report (HTML) for every full run.
- Attach payloads (JSON) for scenario tests.
- Keep logs and artifacts in `var/reports/tests/` (override with `--report-dir` or `DI_EFFECT_TEST_REPORT_DIR`) for audits.
- Default Allure output: `var/reports/tests/allure-results/` and `var/reports/tests/allure-report/`.
- Allure categories in `tests/allure_categories.json` bucket common failures (assertion, dependency, authentication/authorization, database, data quality, import, network, filesystem, timeouts).
- Allure environment properties include git branch/commit/dirty state when available.
- Failed tests attach traceback, stdout/stderr, and captured logs to Allure (truncated to keep reports lean).

Test summaries:

- RUN-10 emits `summary.json` and `summary.md` (defaults to `var/reports/tests/summary.*`).
- Control output with `DI_EFFECT_TEST_REPORT=1`, `DI_EFFECT_TEST_REPORT_DIR`, and `DI_EFFECT_TEST_REPORT_NAME`.
- Allure paths are recorded in the summary when `--allure` is used.
- JUnit/Coverage paths are recorded in the summary when run via RUN-10 (including `--coverage-json` outputs).
- `junit.xml` and `coverage.xml` are emitted under `var/reports/tests/` unless overridden with `--junit-xml` or `--coverage-xml`.
- Summaries include a module table and a classification audit (missing layer/component/module samples).

______________________________________________________________________

## Artifact Layout (var/)

- Runtime test artifacts must live under `var/` to keep the repo root clean.
- Test outputs: `var/reports/tests/` (junit.xml, coverage.xml, htmlcov, allure results/report, pytest temp dirs).
- Caches: `var/cache/pytest_cache` (pytest), `var/cache/hypothesis` (Hypothesis database), `var/cache/mypy` and `var/cache/ruff` (lint).
- E2E artifacts: `var/artifacts/e2e/` (pipeline payloads and output files).
- Local data: `var/data/` (DuckDB/SQLite files for integration tests).
- Tool state: `var/tools/<tool>/` (Integration/Airflow/Dagster/DataHub/dbt/BI).
- Use RUN-50 in [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md) to move legacy outputs into the canonical tree.
- Use RUN-51 in [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md) to remove legacy root artifacts.

______________________________________________________________________

## Test Utilities

- Factories live in `tests/_factories.py` for `RunContext`, `AdapterContext`, `StepSpec`, and `PipelineSpec`.
- Snapshots live in `tests/snapshots/` and are managed by `tests/_snapshots.py`.
- Set `DI_EFFECT_SNAPSHOT_UPDATE=1` to update snapshots (override root with `DI_EFFECT_SNAPSHOT_DIR`).

______________________________________________________________________

## Agile Execution

Canonical CLI forms live in [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md). Guidance:

- Fast iteration uses RUN-11 (`--fast`: no coverage, maxfail=1).
- Focused runs use RUN-10 with coverage/workers/maxfail overrides.
- Diff-based selection uses RUN-12; use `--print-only` to preview.
- Makefile shortcuts wrap the same runbook commands.

______________________________________________________________________

## Diff Coverage

Use RUN-10 to emit `coverage.json`, then gate diffs with RUN-07.
See [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md) for the canonical commands.

______________________________________________________________________

## Mutation Testing

- RUN-14 runs optional mutation tests (requires `mutmut`).

______________________________________________________________________

## Allure Report Structure

- **Epic/Feature/Story (Behaviors view)**: default mapping is layer -> epic; component -> feature (or module when no component); module -> story when component exists. Explicit `@epic` / `@feature` / `@story` labels take precedence.
- **Parent suite**: test layer (`Unit`, `Integration`, `E2E`, `Property`).
- **Suite**: component folder (ex: `di_effect_core`) or module when no component folder.
- **Sub-suite**: module name (with `test_` prefix stripped).
- **Labels**: `layer`, `component`, `module`, plus `requires_env` / `requires_optional` (CSV list) when gated.
- **Tags**: `unit`, `integration`, `e2e`, `property`, `legacy`, `slow`, `requires_env`, `requires_optional`.

Recommended attachments:

- Mermaid graph for pipelines.
- Data quality reports (row count / schema / drift).
- Governance payloads (data map, OpenLineage, audit events).

______________________________________________________________________

## Zero-Skip Rule

The default matrix run must be green with **zero skips**.
Opt-in suites are deselected (not skipped) unless explicitly enabled.
Use `@pytest.mark.requires_env(...)` / `@pytest.mark.requires_optional(...)` to deselect gated tests.

______________________________________________________________________

## Matrix Execution

- RUN-13 auto-discovers conda envs and constrains versions from `di-effect-core` `requires-python`.
- It honors `CONDA_EXE`, `CONDA_PREFIX`, and `MAMBA_ROOT_PREFIX`, then falls back to `conda info --base` if available.
- Env names `py36`, `py37`, ... resolve to `<conda-base>/envs/<name>` (covers D: installs without manual paths).
- You can still override per-version with `--python36` / `--python37` etc.
- Matrix runs emit per-env summaries in `<reports-dir>/<env>/summary.*` and a consolidated `matrix-summary.*` in `<reports-dir>`.
- Matrix summary tables include Allure report paths when `--allure` is enabled.

______________________________________________________________________

## Tests vs Examples (Boundary)

- **Examples** are runnable narratives for users (low boilerplate, high clarity).
- **Tests** are verification artifacts (assertions, invariants, regression safety).
- Examples must never be the only place a behavior is validated.
- Tests should not double as usage docs; examples should not hide failure cases.
