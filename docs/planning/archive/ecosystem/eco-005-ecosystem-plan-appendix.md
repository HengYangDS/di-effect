---
Status: stable
Date: 2026-04-14
---

# Ecosystem Plan Appendix

- **Document Series**: 00 Planning (Appendix)
- **Parent**: [Ecosystem Plan (Monorepo + Extensions)](eco-001-ecosystem-plan.md)
- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**: [Planning Index](../../README.md)

## Execution Roadmap (Stages 0-5)

> **Section Goal**: Track the execution stages and completion status.

This roadmap is the executable subset approved for immediate delivery. Status is tracked in
[`docs/planning/archive/ecosystem/eco-002-ssot-alignment-checklist.md`][ref-1].

| Stage   | Scope                       | Status   | Evidence                                             |
| ------- | --------------------------- | -------- | ---------------------------------------------------- |
| Stage 0 | SSOT + Alignment            | Complete | SSOT alignment + checklist                           |
| Stage 1 | Quality gates               | Complete | tox + local policy checks (CI disabled)              |
| Stage 2 | Core/design closure         | Complete | optional graph + HybridCache policy + config helpers |
| Stage 3 | Tier 2 extensions           | Complete | async/test/fp delivered                              |
| Stage 4 | Tier 3 integrations         | Complete | shared invocation, provider, and messaging adapters  |
| Stage 5 | Tier 4 advanced extensions  | Complete | distributed/dataframe/reactive/events/saga           |
| Stage 6 | Tier 5 enterprise scenarios | Complete | dataeng/governance/ai/api                            |

### Stage 0: SSOT + Alignment

- [OK] Maintain canonical docs through [`docs/README.md`](../../README.md) (single canonical
  source).
- [OK] Maintain alignment checklist (docs -> code).
- [OK] Record drift items for SSOT updates.

### Stage 1: Quality Gates

- [OK] Add [Python portability authority][ref-2] as the Python runtime and portability-lane SSOT;
  keep [`tox.ini`](../../../../tox.ini) as a projection.
- [Removed] CI workflows disabled; run tests/doc checks/policy locally.
- [OK] Capture performance baselines and publish reports (optional CI job).
- [OK] Enforce SSOT metadata lint + package build target gate
  ([SSOT-26](../../../guides/reference/runbook-registry.md) +
  [RUN-08](../../../guides/reference/runbook-registry.md)).

### Stage 2: Core/Design Closure

- [OK] Optional graph analysis path via networkx (extension-only import, core remains lean).
- [OK] HybridCache policy gating (`di-effect-adapters.redis`).
- [OK] Config adapter helpers (dynaconf plus Pydantic 2 validation) as optional utilities; canonical
  config remains the stdlib env/file/layered loader surface.

### Stage 3: Tier-2 Extensions (Core-Adjacent)

- [OK] core async helpers (bounded concurrency + async scope wrappers).
- [OK] di-effect-test package upgrade (law checks + fixtures).
- [OK] core computation law checks (IO/Reader/State/Writer laws).
- [OK] di-effect-cli helpers (rich/typer/tqdm adapters).
- [OK] stdlib text helpers (inflection/humanize adapters).
- [OK] di-effect-security helpers (bcrypt/pyjwt/cryptography adapters).
- [OK] stdlib serialization helpers (orjson/msgpack/msgspec adapters).
- [OK] stdlib system helpers (filelock adapter).
- [OK] stdlib collection helpers (bidict adapter).

### Stage 4: Tier-3 Integrations (Baseline Helpers)

- [OK] di-effect-surface request scope + header/ASGI/WSGI context helpers + gRPC/MCP transport
  adapters.
- [OK] di-effect-adapters session scope + transaction helpers +
  Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors.
- [OK] di-effect-adapters env credential + boto3 session/client/resource helpers.
- [OK] di-effect-orchestration owns message scope + header/message context helpers + Kafka/RabbitMQ
  adapters.

### Stage 5: Tier-4 Advanced Extensions (Foundational)

- [OK] di-effect-data owns Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO + Dask/Ray
  distributed helpers + lifecycle scopes.
- [OK] di-effect-orchestration owns reactive adapters + backpressure utilities.
- [OK] event primitives now converge across di-effect-contracts, di-effect-orchestration, and
  di-effect-adapters.
- [OK] di-effect-orchestration owns saga execution + compensation flow.

### Stage 6: Tier-5 Enterprise Scenarios

- [OK] di-effect-data owns platform connectors, runtime IO, and data quality projections.
- [OK] di-effect-governance catalog + lineage primitives + DataHub/OpenLineage adapters.
- [OK] di-effect-ai prompt/tools + OpenAI adapter.

[ref-1]: eco-002-ssot-alignment-checklist.md
[ref-2]: ../../../../.config/tooling/repo/python_portability_authority.toml
