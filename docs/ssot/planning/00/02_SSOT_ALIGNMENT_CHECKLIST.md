# 00.02 - SSOT Alignment Checklist

- **Document Series**: 00 Planning (Part 2/4)
- **Previous**: [01_ECOSYSTEM_PLAN.md](01_ECOSYSTEM_PLAN.md)
- **Next**: [03_CLOSED_LOOP_CHECKLIST.md](03_CLOSED_LOOP_CHECKLIST.md)
- **Reading Time**: 10 minutes
- **Last Updated**: 2026-02-14
- **Status**: Active
- **Status Notes**: Aligned + metadata audit
- **Version**: 0.6
- **Source SSOT**: docs/ssot (this repo)
- **Destination**: docs/ssot (this repo)
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

## 1. SSOT Baseline

- Canonical source: docs/ssot (this repo).
- Maintenance: update docs/ssot directly; use SSOT-09 for count checks.

______________________________________________________________________

## 2. Core Alignment (Docs -> Code)

| Area                      | SSOT Doc                                                                  | Code                                       | Status | Notes                                          |
| ------------------------- | ------------------------------------------------------------------------- | ------------------------------------------ | ------ | ---------------------------------------------- |
| Result/Effect/Computation | docs/ssot/core/02/01_CORE_TYPES_SPEC.md + 01_CORE_TYPES_IMPLEMENTATION.md | packages/di-effect-core/src/di_effect_core | ✅     | Implemented in code; tests present             |
| DI + Graph + Registry     | docs/ssot/core/03/02_DI_SYSTEM.md                                         | packages/di-effect-core/src/di_effect_core | ✅     | Graph export + registry + injector implemented |
| Scope + Lazy              | docs/ssot/core/03/03_UTILITIES.md                                         | packages/di-effect-core/src/di_effect_core | ✅     | Request + Session scopes implemented           |
| Hooks + Plugins           | docs/ssot/core/03/04_HOOKS_PLUGINS.md                                     | core + di-effect-observability             | ✅     | Hook manager in core, OTel in extension        |
| Compilation cache         | docs/ssot/core/04/01_COMPILATION_CACHE.md                                 | core compiler + plan cache                 | ✅     | Progressive compilation implemented            |
| Lifecycle/diagnostics     | docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md                             | core injector/scope                        | ✅     | pre/post hooks in injector/scope               |

______________________________________________________________________

## 3. Extension Alignment (Docs -> Code)

| Package                 | SSOT           | Code                             | Status | Notes                                                                                       |
| ----------------------- | -------------- | -------------------------------- | ------ | ------------------------------------------------------------------------------------------- |
| di-effect-compat        | ADR-032        | packages/di-effect-compat        | ✅     | Backports + map_backend consolidated                                                        |
| di-effect-stdlib        | Ecosystem plan | packages/di-effect-stdlib        | ✅     | Utilities split, optional extras                                                            |
| di-effect-fp            | Ecosystem plan | packages/di-effect-fp            | ✅     | IO/Reader/State/Writer implemented                                                          |
| di-effect-data          | ADR-034        | packages/di-effect-data          | ✅     | Pipeline DSL + metadata policy                                                              |
| di-effect-orchestration | ADR-035        | packages/di-effect-orchestration | ✅     | Airflow adapter implemented                                                                 |
| di-effect-perf          | Ecosystem plan | packages/di-effect-perf          | ✅     | Caching + optimization + resilience                                                         |
| di-effect-test          | Ecosystem plan | packages/di-effect-test          | ✅     | Fixtures implemented                                                                        |
| di-effect-async         | Ecosystem plan | packages/di-effect-async         | ✅     | Async scope helpers + concurrency utilities                                                 |
| di-effect-validators    | Ecosystem plan | packages/di-effect-validators    | ✅     | Validation adapters + reports                                                               |
| di-effect-cli           | Ecosystem plan | packages/di-effect-cli           | ✅     | CLI adapters (rich/typer/tqdm)                                                              |
| di-effect-text          | Ecosystem plan | packages/di-effect-text          | ✅     | Text adapters (inflection/humanize)                                                         |
| di-effect-security      | Ecosystem plan | packages/di-effect-security      | ✅     | Crypto helpers (bcrypt/pyjwt/cryptography)                                                  |
| di-effect-serialization | Ecosystem plan | packages/di-effect-serialization | ✅     | Serialization adapters (orjson/msgpack)                                                     |
| di-effect-system        | Ecosystem plan | packages/di-effect-system        | ✅     | System helpers (filelock)                                                                   |
| di-effect-collections   | Ecosystem plan | packages/di-effect-collections   | ✅     | Collection helpers (bidict)                                                                 |
| di-effect-web           | Ecosystem plan | packages/di-effect-web           | ✅     | Request scope + context builders; framework adapters complete                               |
| di-effect-db            | Ecosystem plan | packages/di-effect-db            | ✅     | Session scope + transaction helpers; Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors |
| di-effect-cloud         | Ecosystem plan | packages/di-effect-cloud         | ✅     | Env credentials + boto3 session/client/resource helpers + OSS optional helpers complete     |
| di-effect-stream        | Ecosystem plan | packages/di-effect-stream        | ✅     | Message scope + context builders; Kafka/RabbitMQ adapters complete                          |
| di-effect-distributed   | Ecosystem plan | packages/di-effect-distributed   | ✅     | Dask/Ray client helpers + lifecycle scopes                                                  |
| di-effect-dataframe     | Ecosystem plan | packages/di-effect-dataframe     | ✅     | Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO                                        |
| di-effect-reactive      | Ecosystem plan | packages/di-effect-reactive      | ✅     | Observable adapters + backpressure                                                          |
| di-effect-events        | Ecosystem plan | packages/di-effect-events        | ✅     | Event envelopes + in-memory store + Kafka/Postgres adapters                                 |
| di-effect-saga          | Ecosystem plan | packages/di-effect-saga          | ✅     | Saga execution + compensation                                                               |
| di-effect-dataeng       | Ecosystem plan | packages/di-effect-dataeng       | ✅     | Data assets + transforms + quality checks                                                   |
| di-effect-governance    | Ecosystem plan | packages/di-effect-governance    | ✅     | Catalog + lineage primitives + DataHub/OpenLineage adapters                                 |
| di-effect-ai            | Ecosystem plan | packages/di-effect-ai            | ✅     | Prompts/tools + OpenAI adapter (client.chat.completions.create only)                        |
| di-effect-api           | Ecosystem plan | packages/di-effect-api           | ✅     | gRPC context + channel helpers                                                              |

______________________________________________________________________

## 4. Quality Gates Alignment (Docs -> Tooling)

| Item                      | SSOT Reference                                 | Status | Notes                                                                                          |
| ------------------------- | ---------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------- |
| tox matrix SSOT           | docs/ssot/README.md references tox.ini         | ✅     | tox.ini added                                                                                  |
| CI workflow               | README.md                                      | ✅     | .github/workflows/ci.yml                                                                       |
| Matrix run logs           | tox.ini (envlist)                              | ✅     | py36-py313 logs refreshed (2026-02-01) in var/reports/tests/matrix                             |
| Allure report             | README.md                                      | ✅     | var/reports/tests/allure-report regenerated (single-file + env/categories/history, 2026-02-01) |
| Compat import gate        | ADR-032                                        | ✅     | [SSOT-14](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Tier dependency gate      | 01_ECOSYSTEM_PLAN.md                           | ✅     | [SSOT-15](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Internal import gate      | 01_ECOSYSTEM_PLAN.md                           | ✅     | [SSOT-16](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| BOM gate                  | DESIGN_STYLE_GUIDE.md                          | ✅     | [SSOT-17](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Markdown line-break lint  | guides/design/01_DESIGN_STYLE_GUIDE.md         | ✅     | [SSOT-18](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Markdown format lint      | guides/design/01_DESIGN_STYLE_GUIDE.md         | ✅     | [SSOT-19](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Legacy artifact path lint | guides/reference/04_TESTING_STRATEGY.md        | ✅     | [SSOT-20](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Pipeline spec validation  | guides/data-platform/13_SPEC_PLAN_RUNNER.md    | ✅     | [SSOT-21](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Root artifact guard       | guides/reference/06_REPO_LAYOUT.md             | ✅     | [SSOT-23](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Tools state guard         | guides/reference/06_REPO_LAYOUT.md             | ✅     | [SSOT-24](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| var layout guard          | guides/reference/06_REPO_LAYOUT.md             | ✅     | [SSOT-27](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| TypeVar import gate       | core/02/02_ADVANCED_TYPES.md                   | ✅     | [SSOT-13](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Superseded ADR refs       | adr/ADR_AUDIT_REPORT.md                        | ✅     | [SSOT-05](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| ADR metadata check        | adr/ADR_TEMPLATE.md                            | ✅     | [SSOT-22](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Mermaid label lint        | guides/design/01_DESIGN_STYLE_GUIDE.md         | ✅     | [SSOT-04](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Doc naming check          | docs/ssot/REGISTRY.md                          | ✅     | [SSOT-02](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Doc anchor check          | docs/ssot/NOTICE.md                            | ✅     | [SSOT-01](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Doc registry check        | docs/ssot/REGISTRY.md                          | ✅     | [SSOT-03](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| SSOT metadata check       | docs/ssot/REGISTRY.md                          | ✅     | [SSOT-26](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Package build target gate | guides/reference/07_PACKAGE_METADATA_POLICY.md | ✅     | [RUN-08](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                        |
| Version history check     | docs/ssot/NOTICE.md                            | ✅     | [SSOT-06](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| CJK scan                  | docs/ssot/NOTICE.md                            | ✅     | [SSOT-07](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Doc count check           | docs/ssot/NOTICE.md                            | ✅     | [SSOT-09](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                       |
| Policy runner             | 03_CLOSED_LOOP_CHECKLIST.md                    | ✅     | [RUN-01](../../guides/reference/05_RUNBOOK_REGISTRY.md)                                        |

______________________________________________________________________

## 5. Known SSOT Drift (Requires SSOT Update)

Dependency tables refreshed locally to match compat/stdlib usage; SSOT should mirror these deltas. Benchmark baseline remains environment-specific by design; compare script skips on platform/python mismatch.

______________________________________________________________________

## 6. Next Actions (Stage 0-6)

- Benchmark validation + baseline refresh completed (2026-02-07).
- ADR-034/ADR-035 parity + determinism gates completed (tests + policy registry sync).
- [OK] Release artifacts built (sdist+wheel per package, v0.3.0).
- [BLOCKED] Publish packages pending registry credentials (HATCH_INDEX_USER/HATCH_INDEX_AUTH).
- Next: publish packages (credentials + registry target required).

______________________________________________________________________

## 7. Pyproject Metadata Audit (2026-02-09)

- Package metadata normalized to Markdown readme format (`file` + `content-type`) across all packages.
- Optional extras remain MECE and `all` unions are complete (RUN-05).
- Dependency consistency and optional dependency usage checks pass (RUN-02/RUN-04).
- Patch-level Python minima enforced via `python_full_version` markers where required.
- Optional metadata (urls/keywords/classifiers) intentionally omitted; add only with uniform, repo-wide policy.
- Evidence: `var/evidence/run_20260209_daily_snapshot_v6/policy/policy-gates.log`.
