# Data Platform Positioning

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_OVERVIEW.md](../02_OVERVIEW.md)

> **Goal**: Define the platform boundary, services, and operating model.

Key takeaways:

- The kernel stays thin; adapters carry integration complexity.
- Policy is centralized; execution is delegated.
- Services are optional and replaceable, not hard dependencies.
- BI/semantic layers are treated as consumption services, integrated via adapters.

Platform scope and boundary:

- The kernel stays thin: DI-Effect core + policy-driven pipeline DSL.
- Adapters provide orchestration, governance, observability, and compute integration.
- Scheduling, storage, and compute remain delegated to existing systems.

### Platform Service Map

| Layer         | Service        | Responsibility                    | Extension                                          |
| ------------- | -------------- | --------------------------------- | -------------------------------------------------- |
| Ingestion     | connectors     | RDBMS, file, ftp, s3/oss, api     | `di-effect-db`, `di-effect-cloud`, `di-effect-api` |
| Transform     | SQL/DolphinDB  | `.sql`/`.dos` execution           | `di-effect-db`                                     |
| Compute       | distributed    | Dask/Ray execution                | `di-effect-distributed`                            |
| Orchestration | adapters       | Airflow/Dagster/Prefect/DS        | `di-effect-orchestration`                          |
| Quality       | validation     | Great Expectations, Soda, Pandera | `di-effect-governance`                             |
| Catalog       | metadata       | DataHub, OpenMetadata             | `di-effect-governance`                             |
| Lineage       | graph export   | OpenLineage                       | `di-effect-governance`                             |
| Observability | metrics/traces | hooks + OTel                      | `di-effect-observability`                          |
| Governance    | policies       | RBAC/ABAC, redaction              | `di-effect-governance`                             |

Notes:

- The core stays vendor-agnostic.
- Services are optional, versioned, and replaceable.

### Platform Capabilities - North Star

| Capability     | Outcome           | Contract                    |
| -------------- | ----------------- | --------------------------- |
| Code-as-config | minimal app code  | DSL + metadata              |
| Determinism    | reproducible runs | `release.version` + hashes  |
| Quality        | explicit checks   | `quality.*`                 |
| Lineage        | dataset graph     | `inputs/outputs`            |
| Compliance     | auditability      | `governance.*` + audit logs |
| Interop        | pluggable stacks  | adapter contracts           |

### Platform Essentials (MECE)

> **Goal**: Provide a minimal, complete platform concern map without deep design.

Key takeaways:

- Each concern has a single home and clear boundary.
- Keep policy in metadata; keep execution in adapters and runtimes.

| Domain                  | Core question                          | Boundary                               |
| ----------------------- | -------------------------------------- | -------------------------------------- |
| Ingestion and IO        | how data enters the platform           | connectors/adapters                    |
| Storage and serving     | where data lands and is queried        | external engines/systems               |
| BI and consumption      | how data is modeled and used           | semantic layer + BI adapters           |
| Compute/orchestration   | how work is scheduled and run          | orchestrators + runtime                |
| Metadata and lineage    | how data is discovered and traced      | catalog/lineage adapters               |
| Quality and reliability | whether data is correct and replayable | checks + PIT/CDC + backfill            |
| Security and governance | who can access and what is visible     | RBAC/ABAC + redaction                  |
| Observability and ops   | how runs are monitored and audited     | hooks + audit sinks                    |
| Lifecycle and cost      | retention and spend control            | lifecycle policies + finops            |
| Developer experience    | how fast teams can build safely        | DSL + templates + CI gates             |
| Environment promotion   | how changes reach prod safely          | dev/test/prod gates + release/rollback |

---
