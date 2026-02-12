# Architecture Overview

This repo is a monorepo for the di-effect ecosystem. The core design is
captured in the SSOT design documentation under docs/ssot.
Reference map: [docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md](docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

## System Layers

- Core runtime: packages/di-effect-core
- Compatibility shims: packages/di-effect-compat
- Optional helpers: packages/di-effect-stdlib and extension packages
- Data platform DSL: packages/di-effect-data and packages/di-effect-dataeng
- Orchestration contract: packages/di-effect-orchestration

---

## Dao -> Fa -> Shu -> Yong Map

- Dao (principles): SSOT rules + ADRs; see docs/ssot/adr/README.md and docs/ssot/planning/00/04_FULL_PICTURE_PROGRESS.md.
- Fa (runtime contracts): Result/Effect/Computation + DI graph; packages/di-effect-core; see docs/ssot/core/01/01_LAYERS_DSL.md.
- Shu (composition tools): compat/stdlib + DSL + plan/run helpers; packages/di-effect-compat, di-effect-stdlib, di-effect-data.
- Yong (solutions): data platform reference scenario + extensions; packages/di-effect-dataeng, di-effect-orchestration, di-effect-governance, di-effect-ai.

Data platform is the reference scenario because it exercises spec -> compile -> plan -> run; see docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md and docs/ssot/guides/data-platform/13_SPEC_PLAN_RUNNER.md.

---

## Cross-Scenario Alignment (SSOT)

- Unified substrate: Spec/Plan/Runner + policy registry + Result boundaries.
- Data platform is the reference; ML, research, BI, and AI are additive Yong layers.
- End-state and evolution path live in docs/ssot/guides/data-platform/00_INTRO/02_OVERVIEW.md and docs/ssot/planning/00/04_FULL_PICTURE_PROGRESS.md.
- Keep this summary aligned with the SSOT map and the progress ledger.

---

## Architectural References

- SSOT index: docs/ssot/README.md
- Core architecture: docs/ssot/core/01/01_LAYERS_DSL.md
- Concurrency and graph model: docs/ssot/core/01/02_CONCURRENCY_GRAPH.md
- ADR index: docs/ssot/adr/README.md
- Design style guide: docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md
- Runbook registry: docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md (canonical commands)

---

## Repository Structure

- packages/: Source packages (src layout, Hatchling)
- docs/: Design and reference docs
- scripts/: Policy gates and automation (see docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md)
- examples/: Minimal end-to-end flows
- var/: Runtime artifacts (tests, caches, tool state)
- tools/: Tool configs and docker-compose definitions
- sitecustomize.py: Coverage auto-start hook + routes pycache/hypothesis/benchmark storage into var/cache and var/benchmarks

---

## Design Principles

- Immutable, versioned core data structures
- Compatibility-first (Python 3.6-3.13)
- Clear boundaries between core and extensions
- SSOT documentation for all design decisions

---

## Artifact Layout

Rules:
- Root is source and config only; no generated outputs should live here.
- `var/` is the single sink for runtime artifacts (tests, caches, tool state).
- `tools/` contains static configs only; tool state lives under `var/tools/<tool>`.

---

## Tool Layout

Rules:
- `tools/<tool>/` holds static configs and source entrypoints only.
- Workflow definitions live under `tools/<tool>/flows/` (Prefect) or `tools/<tool>/dags/` (Airflow).
- Use one canonical file per workflow; avoid duplicate copies at the tool root.
- Admin/utility scripts live under `tools/<tool>/scripts/`.
- Cross-tool integration stacks live under `tools/integration/`.

Common paths:
- `var/artifacts/`: user-facing payloads (E2E outputs, generated docs).
- `var/evidence/`: execution evidence logs (policy gates, test runs, example runs).
- `var/cache/`: pytest, Hypothesis, pycache, ruff, mypy, pip caches.
- `var/data/`: local data files (DuckDB, SQLite).
- `var/reports/tests/`: pytest summaries, junit.xml, coverage.xml, allure outputs.
- `var/benchmarks/`: benchmark reports and baselines.
- `var/tools/<tool>/`: tool runtime state (Airflow, Dagster, DataHub, dbt, BI).
- `var/tmp/`: scratch space for local workflows.
