# Multi-Tenancy and Access Control

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Ensure tenant isolation without over-fragmenting storage.

Baseline model:

- `tenant_id` and `dataset_id` exist on every table.
- Dataset and tenant access are enforced in view layers and APIs.
- Field-level redaction uses governance metadata (`governance.*` keys).

Options:

- Logical isolation: shared tables + row/column policies.
- Physical isolation: per-tenant databases for top-tier tenants.
- Hybrid: critical datasets get physical isolation; others are shared.

Enforcement points:

- Ingestion tags `tenant_id` and `dataset_id` on all rows.
- Serving views filter by `tenant_id` and apply `governance.redact_keys`.
- API layer enforces RBAC/ABAC using `ownership.team`, classification, and residency.

Access matrix (quant example):

| Role       | Gold (hot)              | Silver (core) | Bronze (experimental) | PII                  |
| ---------- | ----------------------- | ------------- | --------------------- | -------------------- |
| Research   | read                    | read          | read                  | deny unless approved |
| Mining     | read                    | read          | read/write            | deny unless approved |
| Trading    | read (latency-critical) | read          | deny                  | deny                 |
| Risk       | read                    | read          | read                  | masked               |
| Platform   | admin                   | admin         | admin                 | approved             |
| Ops        | infra only              | infra only    | infra only            | deny                 |
| Governance | audit                   | audit         | audit                 | approved             |

Notes:

- Align with RBAC/ABAC guidance in
  [Data Platform - Governance and Observability](../06_GOVERNANCE_OBSERVABILITY.md).
- Use `catalog.tier`, `governance.classification`, and `governance.region` as ABAC conditions.

Field-level redaction (example):

```text
select symbol, event_time,
  iif(hasAccess(user, "pii"), price, NULL) as price
from snapshot_ods
where tenant_id = $tenant_id
```
