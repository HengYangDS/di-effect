# SSOT Alignment Checklist

- **Document Series**: 00 Planning (Part 2/4)
- **Previous**: [Ecosystem Plan (Monorepo + Extensions)](eco-001-ecosystem-plan.md)
- **Next**: [Closed-Loop Checklist (Ecosystem Completion)](eco-003-closed-loop-checklist.md)
- **Reading Time**: 10 minutes
- **Last Updated**: 2026-03-01
- **Status**: Active
- **Status Notes**: Aligned + metadata audit
- **Version**: 0.6
- **Source**: docs/ (this repo)
- **Destination**: docs/ (this repo)
- **Reference map**: [Planning Index](../README.md)

## SSOT Baseline

- Canonical source: docs/ (this repo).
- Maintenance: update canonical docs via [`docs/README.md`](../../README.md); use [SSOT-09](../../guides/reference/runbook-registry.md) for count checks.

---

## Core Alignment (Docs -> Code)

| Area                      | SSOT Doc                                       | Code                                       | Status | Notes                                          |
| ------------------------- | ---------------------------------------------- | ------------------------------------------ | ------ | ---------------------------------------------- |
| Result/Effect/Computation | docs/architecture/type-system.md               | packages/di-effect-core/src/di_effect_core | ✅     | Implemented in code; tests present             |
| DI + Graph + Registry     | docs/architecture/implementation-reference.md  | packages/di-effect-core/src/di_effect_core | ✅     | Graph export + registry + injector implemented |
| Scope + Lazy              | docs/architecture/implementation-reference.md  | packages/di-effect-core/src/di_effect_core | ✅     | Request + Session scopes implemented           |
| Hooks + Plugins           | docs/architecture/implementation-reference.md  | core + di-effect-observability             | ✅     | Hook manager in core, OTel in extension        |
| Compilation cache         | docs/architecture/lifecycle-and-diagnostics.md | core compiler + plan cache                 | ✅     | Progressive compilation implemented            |
| Lifecycle/diagnostics     | docs/architecture/lifecycle-and-diagnostics.md | core injector/scope                        | ✅     | pre/post hooks in injector/scope               |

---

## Extension Alignment (Docs -> Code)

| Package                 | SSOT                                                                    | Code                                                                                    | Status | Notes                                                                                       |
| ----------------------- | ----------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------- |
| di-effect-compat        | [ADR-032](../../adr/accepted/adr-032-compatibility-base-boundary.md)    | [packages/di-effect-compat](../../../packages/di-effect-compat/README.md)               | ✅     | Backports + map_backend consolidated                                                        |
| di-effect-stdlib        | [Ecosystem Plan](eco-001-ecosystem-plan.md)                             | [packages/di-effect-stdlib](../../../packages/di-effect-stdlib/README.md)               | ✅     | Utilities split, optional extras                                                            |
| di-effect-fp            | [Ecosystem Plan](eco-001-ecosystem-plan.md)                             | [packages/di-effect-fp](../../../packages/di-effect-fp/README.md)                       | ✅     | IO/Reader/State/Writer implemented                                                          |
| di-effect-data          | [ADR-034](../../adr/accepted/adr-034-pipeline-dsl-specification.md)     | [packages/di-effect-data](../../../packages/di-effect-data/README.md)                   | ✅     | Pipeline DSL + metadata policy                                                              |
| di-effect-orchestration | [ADR-035](../../adr/accepted/adr-035-orchestration-adapter-contract.md) | [packages/di-effect-orchestration](../../../packages/di-effect-orchestration/README.md) | ✅     | Airflow adapter implemented                                                                 |
| di-effect-perf          | [Ecosystem Plan](eco-001-ecosystem-plan.md)                             | [packages/di-effect-perf](../../../packages/di-effect-perf/README.md)                   | ✅     | Caching + optimization + resilience                                                         |
| di-effect-test          | Ecosystem plan                                                          | packages/di-effect-test                                                                 | ✅     | Fixtures implemented                                                                        |
| di-effect-async         | Ecosystem plan                                                          | packages/di-effect-async                                                                | ✅     | Async scope helpers + concurrency utilities                                                 |
| di-effect-validators    | Ecosystem plan                                                          | packages/di-effect-validators                                                           | ✅     | Validation adapters + reports                                                               |
| di-effect-cli           | Ecosystem plan                                                          | packages/di-effect-cli                                                                  | ✅     | CLI adapters (rich/typer/tqdm)                                                              |
| di-effect-text          | Ecosystem plan                                                          | packages/di-effect-text                                                                 | ✅     | Text adapters (inflection/humanize)                                                         |
| di-effect-security      | Ecosystem plan                                                          | packages/di-effect-security                                                             | ✅     | Crypto helpers (bcrypt/pyjwt/cryptography)                                                  |
| di-effect-serialization | Ecosystem plan                                                          | packages/di-effect-serialization                                                        | ✅     | Serialization adapters (orjson/msgpack)                                                     |
| di-effect-system        | Ecosystem plan                                                          | packages/di-effect-system                                                               | ✅     | System helpers (filelock)                                                                   |
| di-effect-collections   | Ecosystem plan                                                          | packages/di-effect-collections                                                          | ✅     | Collection helpers (bidict)                                                                 |
| di-effect-web           | Ecosystem plan                                                          | packages/di-effect-web                                                                  | ✅     | Request scope + context builders; framework adapters complete                               |
| di-effect-db            | Ecosystem plan                                                          | packages/di-effect-db                                                                   | ✅     | Session scope + transaction helpers; Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors |
| di-effect-cloud         | Ecosystem plan                                                          | packages/di-effect-cloud                                                                | ✅     | Env credentials + boto3 session/client/resource helpers + OSS optional helpers complete     |
| di-effect-stream        | Ecosystem plan                                                          | packages/di-effect-stream                                                               | ✅     | Message scope + context builders; Kafka/RabbitMQ adapters complete                          |
| di-effect-distributed   | Ecosystem plan                                                          | packages/di-effect-distributed                                                          | ✅     | Dask/Ray client helpers + lifecycle scopes                                                  |
| di-effect-dataframe     | Ecosystem plan                                                          | packages/di-effect-dataframe                                                            | ✅     | Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO                                        |
| di-effect-reactive      | Ecosystem plan                                                          | packages/di-effect-reactive                                                             | ✅     | Observable adapters + backpressure                                                          |
| di-effect-events        | Ecosystem plan                                                          | packages/di-effect-events                                                               | ✅     | Event envelopes + in-memory store + Kafka/Postgres adapters                                 |
| di-effect-saga          | Ecosystem plan                                                          | packages/di-effect-saga                                                                 | ✅     | Saga execution + compensation                                                               |
| di-effect-dataeng       | Ecosystem plan                                                          | packages/di-effect-dataeng                                                              | ✅     | Data assets + transforms + quality checks                                                   |
| di-effect-governance    | Ecosystem plan                                                          | packages/di-effect-governance                                                           | ✅     | Catalog + lineage primitives + DataHub/OpenLineage adapters                                 |
| di-effect-ai            | Ecosystem plan                                                          | packages/di-effect-ai                                                                   | ✅     | Prompts/tools + OpenAI adapter (client.chat.completions.create only)                        |
| di-effect-api           | Ecosystem plan                                                          | packages/di-effect-api                                                                  | ✅     | gRPC context + channel helpers                                                              |

---

## Quality Gates Alignment (Docs -> Tooling)

| Item                             | SSOT Reference                                                                                   | Status  | Notes                                                                                          |
| -------------------------------- | ------------------------------------------------------------------------------------------------ | ------- | ---------------------------------------------------------------------------------------------- |
| tox matrix SSOT                  | [docs/README.md](../../README.md) references [`tox.ini`](../../../tox.ini)                       | ✅      | tox.ini added                                                                                  |
| CI workflow                      | [README.md](../../../README.md)                                                                  | Removed | CI workflows disabled; run policy gates locally (no workflow file).                            |
| Matrix run logs                  | [`tox.ini`](../../../tox.ini) (envlist)                                                          | ✅      | py36-py313 logs refreshed (2026-02-01) in var/reports/tests/matrix                             |
| Allure report                    | [README.md](../../../README.md)                                                                  | ✅      | var/reports/tests/allure-report regenerated (single-file + env/categories/history, 2026-02-01) |
| Compat import gate               | [ADR-032 Compatibility Base Boundary](../../adr/accepted/adr-032-compatibility-base-boundary.md) | ✅      | [SSOT-14](../../guides/reference/runbook-registry.md)                                          |
| Tier dependency gate             | [eco-001-ecosystem-plan.md](eco-001-ecosystem-plan.md)                                           | ✅      | [SSOT-15](../../guides/reference/runbook-registry.md)                                          |
| Internal import gate             | [eco-001-ecosystem-plan.md](eco-001-ecosystem-plan.md)                                           | ✅      | [SSOT-16](../../guides/reference/runbook-registry.md)                                          |
| BOM gate                         | [Design Style Guide](../../guides/design/design-style-guide.md)                                  | ✅      | [SSOT-17](../../guides/reference/runbook-registry.md)                                          |
| Markdown line-break lint         | [guides/design/design-style-guide.md](../../guides/design/design-style-guide.md)                 | ✅      | [SSOT-18](../../guides/reference/runbook-registry.md)                                          |
| Markdown format lint             | [guides/design/design-style-guide.md](../../guides/design/design-style-guide.md)                 | ✅      | [SSOT-19](../../guides/reference/runbook-registry.md)                                          |
| Non-canonical artifact path lint | [guides/reference/testing-strategy.md](../../guides/reference/testing-strategy.md)               | ✅      | [SSOT-20](../../guides/reference/runbook-registry.md)                                          |
| Pipeline spec validation         | [guides/data-platform/spec-plan-runner.md](../../guides/data-platform/spec-plan-runner.md)       | ✅      | [SSOT-21](../../guides/reference/runbook-registry.md)                                          |
| Root artifact guard              | [guides/reference/repo-layout.md](../../guides/reference/repo-layout.md)                         | ✅      | [SSOT-23](../../guides/reference/runbook-registry.md)                                          |
| Tools state guard                | [guides/reference/repo-layout.md](../../guides/reference/repo-layout.md)                         | ✅      | [SSOT-24](../../guides/reference/runbook-registry.md)                                          |
| var layout guard                 | [guides/reference/repo-layout.md](../../guides/reference/repo-layout.md)                         | ✅      | [SSOT-27](../../guides/reference/runbook-registry.md)                                          |
| TypeVar import gate              | [architecture/type-system.md](../../architecture/type-system.md)                                 | ✅      | [SSOT-13](../../guides/reference/runbook-registry.md)                                          |
| Superseded ADR refs              | [adr/reports/adr-audit-report.md](../../adr/reports/adr-audit-report.md)                         | ✅      | [SSOT-05](../../guides/reference/runbook-registry.md)                                          |
| ADR metadata check               | [adr/templates/adr-template.md](../../adr/templates/adr-template.md)                             | ✅      | [SSOT-22](../../guides/reference/runbook-registry.md)                                          |
| Mermaid label lint               | [guides/design/design-style-guide.md](../../guides/design/design-style-guide.md)                 | ✅      | [SSOT-04](../../guides/reference/runbook-registry.md)                                          |
| Doc naming check                 | [docs/operations/registry-guide.md](../../operations/registry-guide.md)                          | ✅      | [SSOT-02](../../guides/reference/runbook-registry.md)                                          |
| Doc anchor check                 | [docs/operations/notice.md](../../operations/notice.md)                                          | ✅      | [SSOT-01](../../guides/reference/runbook-registry.md)                                          |
| Doc registry check               | [docs/operations/registry-guide.md](../../operations/registry-guide.md)                          | ✅      | [SSOT-03](../../guides/reference/runbook-registry.md)                                          |
| SSOT metadata check              | [docs/operations/registry-guide.md](../../operations/registry-guide.md)                          | ✅      | [SSOT-26](../../guides/reference/runbook-registry.md)                                          |
| Package build target gate        | [Package Metadata Policy](../../guides/reference/package-metadata-policy.md)                     | ✅      | [RUN-08](../../guides/reference/runbook-registry.md)                                           |
| Version history check            | [Operations Notice](../../operations/notice.md)                                                  | ✅      | [SSOT-06](../../guides/reference/runbook-registry.md)                                          |
| CJK scan                         | [Operations Notice](../../operations/notice.md)                                                  | ✅      | [SSOT-07](../../guides/reference/runbook-registry.md)                                          |
| Doc count check                  | [Operations Notice](../../operations/notice.md)                                                  | ✅      | [SSOT-09](../../guides/reference/runbook-registry.md)                                          |
| Policy runner                    | [eco-003-closed-loop-checklist.md](eco-003-closed-loop-checklist.md)                             | ✅      | [RUN-01](../../guides/reference/runbook-registry.md)                                           |

---

## Known SSOT Drift (Requires SSOT Update)

Dependency tables refreshed locally to match compat/stdlib usage; SSOT should mirror these deltas.
Benchmark baseline remains environment-specific by design; compare script skips on platform/python
mismatch.

---

## Next Actions (Stage 0-6)

- Benchmark validation + baseline refresh completed (2026-02-07).
- [ADR-034](../../adr/accepted/adr-034-pipeline-dsl-specification.md)/
  [ADR-035](../../adr/accepted/adr-035-orchestration-adapter-contract.md) parity + determinism
  gates completed (tests + [policy registry](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml) sync).
- [OK] Release artifacts built (sdist+wheel per package, v0.3.0).
- [BLOCKED] Publish packages pending registry credentials (HATCH_INDEX_USER/HATCH_INDEX_AUTH).
- Next: publish packages (credentials + registry target required).

---

## Pyproject Metadata Audit (2026-02-09)

- Package metadata normalized to Markdown readme format (`file` + `content-type`) across all
  packages.
- Optional extras remain MECE and `all` unions are complete ([RUN-05](../../guides/reference/runbook-registry.md)).
- Dependency consistency and optional dependency usage checks pass ([RUN-02](../../guides/reference/runbook-registry.md)/[RUN-04](../../guides/reference/runbook-registry.md)).
- Patch-level Python minima enforced via `python_full_version` markers where required.
- Optional metadata (urls/keywords/classifiers) intentionally omitted; add only with uniform,
  repo-wide policy.
- Evidence: `var/evidence/run_20260209_daily_snapshot_v6/policy/policy-gates.log`.
