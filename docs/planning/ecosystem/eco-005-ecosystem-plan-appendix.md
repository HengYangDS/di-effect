---
Status: stable
Date: 2026-04-14
---

# Ecosystem Plan Appendix

- **Document Series**: 00 Planning (Appendix)
- **Parent**: [Ecosystem Plan (Monorepo + Extensions)](../archive/eco-001-ecosystem-plan.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Planning Index](../README.md)

## Execution Roadmap (Stages 0-5)

> **Section Goal**: Track the execution stages and completion status.

This roadmap is the executable subset approved for immediate delivery. Status is tracked in
[`docs/planning/ecosystem/eco-002-ssot-alignment-checklist.md`](../archive/eco-002-ssot-alignment-checklist.md).

| Stage   | Scope                       | Status   | Evidence                                             |
| ------- | --------------------------- | -------- | ---------------------------------------------------- |
| Stage 0 | SSOT + Alignment            | Complete | SSOT alignment + checklist                           |
| Stage 1 | Quality gates               | Complete | tox + local policy checks (CI disabled)              |
| Stage 2 | Core/design closure         | Complete | optional graph + HybridCache policy + config helpers |
| Stage 3 | Tier 2 extensions           | Complete | async/test/fp delivered                              |
| Stage 4 | Tier 3 integrations         | Complete | web/db/cloud/stream adapters                         |
| Stage 5 | Tier 4 advanced extensions  | Complete | distributed/dataframe/reactive/events/saga           |
| Stage 6 | Tier 5 enterprise scenarios | Complete | dataeng/governance/ai/api                            |

### Stage 0: SSOT + Alignment

- [OK] Maintain canonical docs through [`docs/README.md`](../../README.md) (single canonical source).
- [OK] Maintain alignment checklist (docs -> code).
- [OK] Record drift items for SSOT updates.

### Stage 1: Quality Gates

- [OK] Add [`tox.ini`](../../../tox.ini) as the Python matrix SSOT.
- [Removed] CI workflows disabled; run tests/doc checks/policy locally.
- [OK] Capture performance baselines and publish reports (optional CI job).
- [OK] Enforce SSOT metadata lint + package build target gate ([SSOT-26](../../guides/reference/runbook-registry.md) + [RUN-08](../../guides/reference/runbook-registry.md)).

### Stage 2: Core/Design Closure

- [OK] Optional graph analysis path via networkx (extension-only import, core remains lean).
- [OK] HybridCache policy gating (di-effect-core (dissolved)).
- [OK] Config adapter helpers (dynaconf/pydantic v1) as optional utilities.

### Stage 3: Tier-2 Extensions (Core-Adjacent)

- [OK] di-effect-core (runtime.async_) package (async scope helpers + concurrency utilities).
- [OK] di-effect-test package upgrade (law checks + fixtures).
- [OK] di-effect-core (collections.fp) law checks (IO/Reader/State/Writer laws).
- [OK] di-effect-cli helpers (rich/typer/tqdm adapters).
- [OK] di-effect-stdlib (text) helpers (inflection/humanize adapters).
- [OK] di-effect-security helpers (bcrypt/pyjwt/cryptography adapters).
- [OK] di-effect-stdlib (serialization) helpers (orjson/msgpack adapters).
- [OK] di-effect-stdlib (sys_) helpers (filelock adapter).
- [OK] di-effect-stdlib (collections.bidict) helpers (bidict adapter).

### Stage 4: Tier-3 Integrations (Baseline Helpers)

- [OK] di-effect-core (runtime.invocation.web) request scope + header/ASGI/WSGI context helpers + framework adapters.
- [OK] di-effect-db session scope + transaction helpers +
  Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors.
- [OK] di-effect-cloud env credential + boto3 session/client/resource helpers.
- [OK] di-effect-orchestration (streaming) message scope + header/message context helpers + Kafka/RabbitMQ adapters.

### Stage 5: Tier-4 Advanced Extensions (Foundational)

- [OK] di-effect-data (distributed) Dask/Ray helpers + lifecycle scopes.
- [OK] di-effect-data (dataframe) Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO.
- [OK] di-effect-orchestration (reactive) observable adapters + backpressure utilities.
- [OK] di-effect-orchestration (events) event envelopes + in-memory store + Kafka/Postgres adapters.
- [OK] di-effect-orchestration (saga) saga execution + compensation flow.

### Stage 6: Tier-5 Enterprise Scenarios

- [OK] di-effect-data (dataeng) data assets + transforms + quality checks + platform IO connectors.
- [OK] di-effect-governance catalog + lineage primitives + DataHub/OpenLineage adapters.
- [OK] di-effect-ai prompt/tools + OpenAI adapter.
- [OK] di-effect-core (runtime.invocation.api) gRPC context + channel helpers.
