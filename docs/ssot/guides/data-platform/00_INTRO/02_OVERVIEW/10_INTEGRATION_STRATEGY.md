# Integration Strategy

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

Goal: integrate broadly without coupling core to vendor runtimes.

Key takeaways:

- Core stays untouched; adapters absorb vendor change.
- Integration is layered: providers, adapters, IO managers, hooks.
- Metadata is the contract that keeps integrations coherent.
- Data platform remains the reference scenario for the shared substrate.

### Integration Surface Matrix

| Domain              | Examples                                                                                           | Integration Surface             | Notes                       |
| ------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------- | --------------------------- |
| DataFrame/Arrow     | Pandas, Polars, PyArrow                                                                            | Step functions + IO managers    | Use datasets for lineage    |
| Distributed compute | Dask, Ray                                                                                          | Step adapters or remote runners | Keep Result boundary        |
| Orchestration       | Dagster, Airflow, Prefect, DolphinScheduler                                                        | OrchestrationAdapter            | Normalize runtime context   |
| Databases           | PostgreSQL, MySQL, MSSQL, DolphinDB, Redis (protocol-compatible engines such as Dragonfly), DuckDB | DI providers for clients        | Pooling via config          |
| Messaging           | Kafka, RabbitMQ                                                                                    | Source/sink steps + DI          | Ack policy at step boundary |
| ML/AI               | PyTorch                                                                                            | Training steps + artifacts      | Keep payloads small         |
| Quality             | Great Expectations, Soda, Pandera                                                                  | Quality adapters                | Fail or warn                |
| Catalog/Lineage     | DataHub, OpenMetadata, OpenLineage                                                                 | Catalog adapters                | Publish metadata            |
| Schema              | Pandera, PyArrow                                                                                   | Schema adapters                 | Versioned contracts         |
| Governance          | RBAC, PII redaction                                                                                | Governance adapters             | Policy enforcement          |

### Integration Patterns

Patterns:

- Providers for external clients (db/cache/queue).
- Step adapters for compute backends (Dask/Ray).
- Dataset IO managers for storage and lineage.
- Orchestrator adapters for scheduling and context binding.
- Hooks for metrics, tracing, and audit events.
- Quality adapters for validation and gating.
- Catalog adapters for data map registration.

**Continued**:

- Schema adapters for versioning and compatibility.
- Governance adapters for access control and redaction.

---
