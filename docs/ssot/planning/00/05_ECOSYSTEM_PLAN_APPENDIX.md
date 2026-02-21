# 00.05 - Ecosystem Plan Appendix

- **Document Series**: 00 Planning (Appendix)
- **Parent**: [01_ECOSYSTEM_PLAN.md](01_ECOSYSTEM_PLAN.md)
- **Status**: Active
- **Last Updated**: 2026-02-21
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

## 20. Execution Roadmap (Stages 0-5)

> **Section Goal**: Track the execution stages and completion status.

This roadmap is the executable subset approved for immediate delivery.
Status is tracked in `docs/ssot/planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md`.

| Stage   | Scope                       | Status   | Evidence                                             |
| ------- | --------------------------- | -------- | ---------------------------------------------------- |
| Stage 0 | SSOT + Alignment            | Complete | SSOT alignment + checklist                           |
| Stage 1 | Quality gates               | Complete | tox/CI + performance checks                          |
| Stage 2 | Core/design closure         | Complete | optional graph + HybridCache policy + config helpers |
| Stage 3 | Tier 2 extensions           | Complete | async/test/fp delivered                              |
| Stage 4 | Tier 3 integrations         | Complete | web/db/cloud/stream adapters                         |
| Stage 5 | Tier 4 advanced extensions  | Complete | distributed/dataframe/reactive/events/saga           |
| Stage 6 | Tier 5 enterprise scenarios | Complete | dataeng/governance/ai/api                            |

### Stage 0: SSOT + Alignment

- [OK] Maintain SSOT docs in docs/ssot (single canonical source).
- [OK] Maintain alignment checklist (docs -> code).
- [OK] Record drift items for SSOT updates.

### Stage 1: Quality Gates

- [OK] Add `tox.ini` as the Python matrix SSOT.
- [OK] Add CI workflows for tests + doc checks + policy registry lint.
- [OK] Capture performance baselines and publish reports (optional CI job).
- [OK] Enforce SSOT metadata lint + package build target gate (SSOT-26 + RUN-08).

### Stage 2: Core/Design Closure

- [OK] Optional graph analysis path via networkx (extension-only import, core remains lean).
- [OK] HybridCache policy gating (di-effect-perf).
- [OK] Config adapter helpers (dynaconf/pydantic v1) as optional utilities.

### Stage 3: Tier-2 Extensions (Core-Adjacent)

- [OK] di-effect-async package (async scope helpers + concurrency utilities).
- [OK] di-effect-test package upgrade (law checks + fixtures).
- [OK] di-effect-fp law checks (IO/Reader/State/Writer laws).
- [OK] di-effect-cli helpers (rich/typer/tqdm adapters).
- [OK] di-effect-text helpers (inflection/humanize adapters).
- [OK] di-effect-security helpers (bcrypt/pyjwt/cryptography adapters).
- [OK] di-effect-serialization helpers (orjson/msgpack adapters).
- [OK] di-effect-system helpers (filelock adapter).
- [OK] di-effect-collections helpers (bidict adapter).

### Stage 4: Tier-3 Integrations (Baseline Helpers)

- [OK] di-effect-web request scope + header/ASGI/WSGI context helpers + framework adapters.
- [OK] di-effect-db session scope + transaction helpers + Postgres/MySQL/MSSQL/DolphinDB/Redis/DuckDB connectors.
- [OK] di-effect-cloud env credential + boto3 session/client/resource helpers.
- [OK] di-effect-stream message scope + header/message context helpers + Kafka/RabbitMQ adapters.

### Stage 5: Tier-4 Advanced Extensions (Foundational)

- [OK] di-effect-distributed Dask/Ray helpers + lifecycle scopes.
- [OK] di-effect-dataframe Pandas/Polars/Arrow helpers + CSV/Parquet/Feather IO.
- [OK] di-effect-reactive observable adapters + backpressure utilities.
- [OK] di-effect-events event envelopes + in-memory store + Kafka/Postgres adapters.
- [OK] di-effect-saga saga execution + compensation flow.

### Stage 6: Tier-5 Enterprise Scenarios

- [OK] di-effect-dataeng data assets + transforms + quality checks + platform IO connectors.
- [OK] di-effect-governance catalog + lineage primitives + DataHub/OpenLineage adapters.
- [OK] di-effect-ai prompt/tools + OpenAI adapter.
- [OK] di-effect-api gRPC context + channel helpers.
