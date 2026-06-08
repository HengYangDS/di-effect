# Data Platform - Governance and Observability

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Section Index

This document is split into focused sections:

- [Contents](#contents)
- [Observability Metric Names - Minimal](#observability-metric-names---minimal)
- [Signals Registry and Naming - Minimal](#signals-registry-and-naming---minimal)
- [Hot Path Signal Names - Minimal](#hot-path-signal-names---minimal)
- [Data Quality Profiling and Drift Monitoring -
  Minimal][guide-data-quality-profiling-and-drift-monitoring-minimal]
- [Multi-Tenant Isolation - Minimal](#multi-tenant-isolation---minimal)
- [Cross-Tenant Audit and Reporting](#cross-tenant-audit-and-reporting)
- [Access Control and Visibility - RBAC](#access-control-and-visibility---rbac)
- [Data Map Access Control Matrix](#data-map-access-control-matrix)
- [Access Control Model - RBAC + ABAC](#access-control-model---rbac--abac)
- [Audit and Compliance - Events, Schema,
  Retention][guide-audit-and-compliance-events-schema-retention]
- [Data Access Control - Dataset-Level](#data-access-control---dataset-level)
- [Field-Level Masking Template (Minimal)](#field-level-masking-template-minimal)
- [Access Request and Policy Lifecycle (Minimal)][guide-access-request-and-policy-lifecycle-minimal]
- [Audit Failure Handling](#audit-failure-handling)
- [Audit Query Keys - Minimal Indexes](#audit-query-keys---minimal-indexes)
- [Data Quality, Observability, Catalog, Lineage][guide-data-quality-observability-catalog-lineage]
- [Data Map and Lineage Visualization](#data-map-and-lineage-visualization)
- [Reference Services (Local)](#reference-services-local)
- [Data Map Quality Checks - Minimal](#data-map-quality-checks---minimal)
- [Data Map Health Extensions - Hot Path](#data-map-health-extensions---hot-path)
- [Impact Analysis and Change Blast Radius](#impact-analysis-and-change-blast-radius)
- [Evidence Bundle](#evidence-bundle)

For cross-links and navigation, use the section index above.

---

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)
- [Observability Metric Names - Minimal](#observability-metric-names---minimal)
- [Signals Registry and Naming - Minimal](#signals-registry-and-naming---minimal)
- [Hot Path Signal Names - Minimal](#hot-path-signal-names---minimal)
- [Data Quality Profiling and Drift Monitoring -
  Minimal][guide-data-quality-profiling-and-drift-monitoring-minimal]
- [Multi-Tenant Isolation - Minimal](#multi-tenant-isolation---minimal)
- [Cross-Tenant Audit and Reporting](#cross-tenant-audit-and-reporting)
- [Access Control and Visibility - RBAC](#access-control-and-visibility---rbac)
- [Access Control Model - RBAC + ABAC](#access-control-model---rbac--abac)
- [Audit and Compliance - Events, Schema,
  Retention][guide-audit-and-compliance-events-schema-retention]

**Continued**:

- [Data Access Control - Dataset-Level](#data-access-control---dataset-level)
- [Field-Level Masking Template (Minimal)](#field-level-masking-template-minimal)
- [Access Request and Policy Lifecycle (Minimal)][guide-access-request-and-policy-lifecycle-minimal]
- [Audit Failure Handling](#audit-failure-handling)
- [Audit Query Keys - Minimal Indexes](#audit-query-keys---minimal-indexes)
- [Data Quality, Observability, Catalog, Lineage][guide-data-quality-observability-catalog-lineage]
- [Data Map and Lineage Visualization](#data-map-and-lineage-visualization)
- [Data Map Quality Checks - Minimal](#data-map-quality-checks---minimal)
- [Data Map Health Extensions - Hot Path](#data-map-health-extensions---hot-path)
- [Impact Analysis and Change Blast Radius](#impact-analysis-and-change-blast-radius)

---

## Observability Metric Names - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Keep cross-system metrics queryable with stable names.

Key takeaways:

- Metric names are stable across systems.
- High-cardinality tags are intentionally limited.
- Hooks emit metrics; adapters map to local systems.
- Governance and observability stay anchored to the same reference substrate.

| Metric               | Source          | Notes                       |
| -------------------- | --------------- | --------------------------- |
| `pipeline.run.count` | orchestrator    | tagged by `release.version` |
| `step.duration_ms`   | runtime         | per step                    |
| `data.volume.rows`   | IO manager      | per dataset                 |
| `data.freshness.s`   | scheduler       | SLA check                   |
| `data.cdc.lag_s`     | CDC adapter     | lag in seconds              |
| `pit.gap.count`      | PIT runtime     | gaps in history             |
| `quality.pass`       | quality adapter | boolean                     |
| `audit.degraded`     | audit sink      | audit pipeline health       |
| `resource.pool.util` | provider        | connections in use          |

Notes:

- Emit through hooks.
- Avoid high-cardinality tags beyond `run_id` and `step.name`.
- Metric names are emitted signals (not metadata keys) and do not require registry entries.

---

## Signals Registry and Naming - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Keep signals discoverable without mixing them with metadata keys.

Key takeaways:

- Metadata keys are validated by the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config]);
  signals are emitted by hooks/adapters. Policy DSL - Metadata Keys in
  [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys) is the documentation mirror.
- Signals should be stable, versioned by dashboards and runbooks, not by schema rules.
- A lightweight signal registry is recommended as documentation only (no runtime enforcement).

Signal families (minimal):

| Type    | Prefix       | Examples                                  | Owner      |
| ------- | ------------ | ----------------------------------------- | ---------- |
| Metrics | `pipeline.*` | `pipeline.run.count`, `step.duration_ms`  | platform   |
| Metrics | `data.*`     | `data.volume.rows`, `data.freshness.s`    | owners     |
| Metrics | `quality.*`  | `quality.pass`, `quality.fail.count`      | quality    |
| Events  | `lineage.*`  | `lineage.emitted`, `lineage.diffed`       | governance |
| Events  | `release.*`  | `release.promoted`, `release.rolled_back` | platform   |

Rules:

- Signals are not metadata keys; do not add them to the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config]).
- Always include `release.version` and `run_id` when available.
- Keep signal names short and scoped to a clear owner.

---

## Hot Path Signal Names - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Keep hot path signals aligned with the SLA runbook.

Key takeaways:

- Use the same signal names across dashboards and audits.
- Thresholds are driven by the hot path runbook.

| Signal                        | Meaning                      | Notes                    |
| ----------------------------- | ---------------------------- | ------------------------ |
| `hot.e2e_latency_ms`          | end-to-end latency (p95/p99) | event_time -> publish    |
| `hot.minute_publish_delay_ms` | minute publish delay         | minute_end -> publish    |
| `patch.backlog_rows`          | patch backlog size           | align to tier thresholds |
| `stream.watermark_lag_ms`     | stream watermark lag         | short-term buffer        |
| `quality.pass`                | quality gate result          | false blocks publish     |
| `pit.gap.count`               | PIT gap count                | must be 0                |

Notes:

- Signals are emitted, not metadata keys.
- Keep thresholds consistent with
  [Data Platform - Operations Runbook - Hot Path SLA
  (5s)][guide-operations-data-platform-operations-runbook-hot-path-sla-5s].

---

## Data Quality Profiling and Drift Monitoring - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Track distribution changes beyond rule-based checks.

Key takeaways:

- Profile completeness, consistency, latency, and distribution drift.
- Drift checks are attached via `obs.drift.method` and `obs.drift.threshold`.

Profile signals (minimum):

- completeness: `null_ratio`, `missing_rate`
- consistency: `key_uniqueness`, `referential_integrity`
- timeliness: `data.freshness.s`, `hot.e2e_latency_ms`
- distribution: mean/std/quantiles + `psi`/`ks`

Drift triggers (example):

| Metric             | Threshold     | Action            |
| ------------------ | ------------- | ----------------- |
| PSI                | > 0.2         | alert + observe   |
| KS                 | > 0.1         | replay comparison |
| key quantile shift | > 2x baseline | quarantine window |

Notes:

- Compute drift by trading day or session.
- Gold datasets route drift breaches into the hot path runbook.

---

## Multi-Tenant Isolation - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Provide safe defaults for multi-team environments.

Key takeaways:

- Namespaces and tiers are the primary fences.
- Secrets are scoped by tenant.
- Cross-tenant access is deny-by-default.

| Dimension | Mechanism                    | Policy                   |
| --------- | ---------------------------- | ------------------------ |
| Namespace | `resource.queue` / namespace | isolate per team         |
| Data tier | `catalog.tier`               | access gating            |
| Env       | `env`                        | dev/test/prod separation |
| Secrets   | vault path                   | per-namespace            |

Notes:

- Use `resource.queue` and `catalog.tier` as primary fences.
- Deny cross-namespace access by default.

---

## Cross-Tenant Audit and Reporting

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Provide governance reporting without exposing business logic.

Key takeaways:

- Audit data is sufficient for governance reporting.
- Sensitive logic remains hidden by design.
- Reports are role-scoped.

| Report        | Scope    | Fields                                                |
| ------------- | -------- | ----------------------------------------------------- |
| Access report | tenant   | `principal`, `resource`, `decision`, `time`           |
| Change report | pipeline | `release.version`, `code.hash` (registry), `approver` |
| SLA report    | tenant   | `sla.max_duration_s`, `breach_count`                  |

Notes:

- Reports use audit logs only.
- No code artifact content access required.

---

## Access Control and Visibility - RBAC

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Separate business logic from orchestration and limit visibility by role.

Key takeaways:

- Analysts own code artifacts; developers own orchestration.
- Secrets are platform-managed and never embedded in code.
- Audit visibility is role-scoped and redacted.

| Entity                      | Analyst        | Developer       | Platform   | Runtime                  |
| --------------------------- | -------------- | --------------- | ---------- | ------------------------ |
| Code artifact body          | read/write own | no              | read       | read via service         |
| Code artifact params schema | read           | read            | read/write | read                     |
| Pipeline graph              | read           | read/write      | read/write | read                     |
| Runtime config              | none           | read non-secret | read/write | read                     |
| Secrets                     | none           | none            | manage     | fetch via secret manager |
| Data outputs                | read (own)     | no              | read       | read via service         |
| Audit logs                  | read (own)     | read (masked)   | read/write | write                    |

Audit fields (minimum):

- `run_id`, `task_id`, `release.version`, `code.hash` (registry)
- `trigger.type`, `schedule_time`, `partition.key`
- `source.type`, `sink.type`, `quality.profile`
- `resource.queue`, `resource.concurrency`, `sla.max_duration_s`

Notes:

- The code artifact registry enforces row-level ACL.
- Pipeline code stores only code artifact ids/paths; the code artifact registry stores hashes.
- Logs are redacted by governance policy.
- Lineage and observability export do not require code artifact content access.
- `code.hash` is emitted from the code artifact registry/audit payloads, not the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config]).
- Audit fields are safe-encoded; PII is redacted per `governance.redact_keys`.

---

## Data Map Access Control Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Define who can see what in the data map UI.

Key takeaways:

- Visibility is role-scoped and dataset-centric.
- Code artifact content is never exposed through the data map.
- PII is redacted consistently by governance policy.

| Role    | Visible fields                                      | Actions                   | Redaction policy                         |
| ------- | --------------------------------------------------- | ------------------------- | ---------------------------------------- |
| Viewer  | `catalog.*`, `schema.*`, lineage edges              | search, view              | PII redacted, no code artifact hashes    |
| Owner   | viewer + `quality.pass`, `obs.*`, `release.version` | annotate, request refresh | PII redacted, code artifact hash visible |
| Auditor | viewer + `ownership.*`, approvals, impact reports   | export report             | PII redacted, no code artifact content   |

Notes:

- Access is gated by `catalog.tier` and `governance.classification`.
- All data map access is logged and auditable.

---

## Access Control Model - RBAC + ABAC

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Enforce least-privilege for code artifacts, pipelines, data, and secrets.

Key takeaways:

- RBAC defines roles; ABAC defines conditions.
- Enforcement happens at registry, pipeline, and runtime.
- Break-glass access is explicit and audited.

Policy fields:

- `principal` (examples: `user:alice`, `role:analyst`)
- `action` (examples: `read`, `write`, `execute`, `approve`)
- `resource` (examples: `code-artifact:*`, `pipeline:orders_etl`)
- `condition` (examples: `env=prod`, `catalog.owner=self`, `governance.region=cn-hk`)

Minimum policies:

| Resource        | Analyst        | Developer  | Platform           |
| --------------- | -------------- | ---------- | ------------------ |
| `code artifact` | read/write own | none       | read/write/approve |
| `pipeline`      | read           | read/write | read/write         |
| `dataset`       | read own       | none       | read/write         |
| `secret`        | none           | none       | manage             |

Enforcement points:

- Code artifact registry (authoring/read/approval/promotion)
- Pipeline registry (publish/update/deploy)
- Runtime (step execution/data access/secret fetch)
- Observability (log redaction/masked views)

Notes:

- ABAC conditions should include `env`, `catalog.owner`, `catalog.tier`,
  `governance.classification`, and `governance.region`.
- Break-glass access is logged with approval metadata.

---

## Audit and Compliance - Events, Schema, Retention

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Standardize event emission and make logs tamper-evident and queryable.

Key takeaways:

- Audit events are consistent across adapters.
- Retention is explicit and append-only by default.
- Safe encoding and redaction are mandatory.

| Event                    | Emitted By         | When         | Payload Keys                                          |
| ------------------------ | ------------------ | ------------ | ----------------------------------------------------- |
| `pipeline.registered`    | adapter            | build/export | `release.version`, `ownership.team`, `tags`           |
| `code_artifact.resolved` | registry/adapter   | pre-run      | `code.id`, `code.hash`                                |
| `step.started`           | runtime            | run start    | `run_id`, `task_id`, `step.name`                      |
| `step.completed`         | runtime            | run end      | `run_id`, `task_id`, `status`                         |
| `quality.checked`        | quality adapter    | post-run     | `quality.profile`, `status`                           |
| `lineage.emitted`        | lineage adapter    | post-run     | `inputs`, `outputs`                                   |
| `governance.applied`     | governance adapter | pre-run      | `governance.classification`, `governance.redact_keys` |

Notes:

- Event names are emitted signals; payload keys should align with registry namespaces when
  applicable.
- `code.hash` is sourced from the code artifact registry and included in audit payloads.

| Field             | Type | Notes                                    |
| ----------------- | ---- | ---------------------------------------- |
| `time`            | str  | ISO-8601 UTC                             |
| `event`           | str  | `step.started`, `code_artifact.resolved` |
| `principal`       | str  | user or service account                  |
| `action`          | str  | `execute`, `approve`                     |
| `resource`        | str  | `code.id`, `pipeline.name`               |
| `decision`        | str  | `allow` or `deny`                        |
| `run_id`          | str  | Runtime correlation                      |
| `code.hash`       | str  | Integrity pin (code artifact registry)   |
| `release.version` | str  | Deployment version                       |

Retention:

- `lifecycle.retention_days` applies to audit artifacts.
- Store append-only (WORM or immutable storage).
- Optional hash chain for tamper evidence.

Notes:

- Emit via hooks (ADR-027) or adapter callbacks.
- Payloads use safe encoding (ADR-026).
- Redact PII and keep audit exports separate from business data storage.

---

## Data Access Control - Dataset-Level

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Restrict dataset access by environment, tier, and classification.

Key takeaways:

- `governance.classification`, `governance.region`, and `catalog.tier` drive access.
- Dev access is scoped and read-only by default.
- Unknown `governance.classification` denies by default.

| Rule           | Condition                                | Decision                             | Notes                   |
| -------------- | ---------------------------------------- | ------------------------------------ | ----------------------- |
| Tier gate      | `catalog.tier=gold` and `env=prod`       | only `role:platform`                 | Protect critical assets |
| PII gate       | `governance.classification=pii`          | `role:platform` or `role:governance` | Require approval        |
| Residency gate | `governance.region=cn-hk` and `env=prod` | only `role:platform`                 | Keep data in-region     |
| Dev access     | `env=dev`                                | allow `role:developer`               | Read-only by default    |
| Analyst access | `catalog.owner=self`                     | allow `role:analyst`                 | Own datasets only       |

Notes:

- Use `governance.classification`, `governance.region`, and `catalog.tier`.
- Enforce at IO manager and registry; deny by default when unknown.

---

## Field-Level Masking Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Define field-level redaction without exposing raw tables.

Key takeaways:

- Apply masking at view/API layers.
- Audit field-level access and policy versions.

| Role            | allow_fields          | mask_fields     | Notes             |
| --------------- | --------------------- | --------------- | ----------------- |
| `role:research` | `*`                   | -               | internal research |
| `role:trading`  | `ts,sym,price,volume` | -               | read-only         |
| `role:external` | `ts,sym,close`        | `close:round_2` | external access   |

Example policy (minimal):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "rules": [
    {"role": "role:research", "allow": ["*"], "mask": []},
    {"role": "role:external", "allow": ["ts", "sym", "close"], "mask": ["close:round_2"]}
  ]
}
```

Notes:

- Masking policies are stored in governance services, not in pipeline metadata.
- Audit must record `principal`, `dataset_id`, `fields`, and policy version.

---

## Access Request and Policy Lifecycle (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Make permission changes explicit and auditable.

Lifecycle (minimum):

1. Request access with `tenant_id`, `role`, and `dataset_id`.
1. Approve and emit a policy version.
1. Enforce in view/API layer with allow/mask rules.
1. Review periodically and revoke when expired.

Audit events (minimum):

| Event              | Required fields                                     |
| ------------------ | --------------------------------------------------- |
| `access.requested` | `tenant_id`, `role`, `dataset_id`, `principal`      |
| `access.granted`   | `tenant_id`, `role`, `dataset_id`, `policy_version` |
| `access.revoked`   | `tenant_id`, `role`, `dataset_id`, `policy_version` |

Notes:

- Avoid writing field-level policies into raw tables.
- Use the same audit sink as other governance events.

---

## Audit Failure Handling

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Ensure audit events never block critical runs without visibility.

Key takeaways:

- Audit failures degrade with traceability.
- Governance failures are fail-fast in prod.
- Observability failures should not block execution.

| Scenario                 | Policy            | Rationale             |
| ------------------------ | ----------------- | --------------------- |
| Audit sink down          | buffer + retry    | preserve traceability |
| Governance hook fails    | fail fast in prod | compliance            |
| Observability hook fails | warn + continue   | availability          |

Notes:

- Buffer size and retry policy are adapter settings.
- Emit `audit.degraded` signal (metric + event) on fallback.

---

## Audit Query Keys - Minimal Indexes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Make audit search fast and reliable across systems.

Key takeaways:

- Keys are stable across adapters.
- Indexing focuses on provenance and traceability.
- Storage-specific indexes can extend these.

| Key               | Purpose                                             |
| ----------------- | --------------------------------------------------- |
| `run_id`          | trace a full execution                              |
| `code.hash`       | code artifact registry integrity and rollback audit |
| `release.version` | deployment provenance                               |
| `principal`       | access and approval                                 |
| `resource`        | dataset or code artifact                            |
| `event`           | lifecycle stage                                     |
| `time`            | time window queries                                 |

Notes:

- Index keys are storage-specific.
- Keep canonical names in logs for portability.

---

## Data Quality, Observability, Catalog, Lineage

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Make quality/SLIs/metadata first-class without coupling core.

Key takeaways:

- Quality checks are policy-driven and adapter-executed.
- Lineage is dataset-based via `inputs/outputs`.
- Observability uses stable metric names and hooks.

Recommended integrations:

| Area       | Options                                      | Notes                            |
| ---------- | -------------------------------------------- | -------------------------------- |
| Validation | Repo quality checks, optional GX/Soda probes | quality meaning stays repo-owned |
| Contracts  | Pydantic 2, marshmallow                      | schema validation                |
| Catalog    | DataHub, OpenMetadata, Amundsen              | metadata registry                |
| Lineage    | OpenLineage                                  | dataset lineage                  |

PoC (data map + lineage + quality engines):

- Script:
  [`examples/data_platform/governance/quality_lineage.py`][example-quality-lineage-implementation]
- Outputs: `data_map_snapshot.json`, `lineage_graph.json`, `quality_reports.json`
- Engines:

  - Built-in checks: `di_effect_data.quality`
  - Optional probes: Great Expectations + Soda Core (`di_effect_data.quality.engines`)
  - Optional engines are only executed when installed; the PoC reports availability.
  - Install extras ([ENV-05](../reference/runbook-registry.md),
    [ENV-06](../reference/runbook-registry.md)).

DataHub emit PoC (catalog payloads):

- Script:
  [`examples/data_platform/governance/datahub_integration.py`][example-datahub-integration-implementation]
- Outputs: `datahub_payloads.json`, `datahub_emit_result.json`
- Emit toggle: `DI_EFFECT_DATAHUB_EMIT=1` (default is build-only)
- Target: `DI_EFFECT_DATAHUB_URL=http://localhost:8086` (DataHub GMS)
- Install adapter ([ENV-07](../reference/runbook-registry.md)).

Quality + SLI policy keys:

| Policy                              | Meaning           | Notes                                      |
| ----------------------------------- | ----------------- | ------------------------------------------ |
| `quality.checks`                    | list of checks    | attach via metadata or `step.quality(...)` |
| `quality.severity`                  | `fail` or `warn`  | `warn` is non-blocking                     |
| `quality.profile`                   | profile name      | gate by policy                             |
| `obs.freshness_sla_s`               | freshness SLA     | emit in adapters or hooks                  |
| `obs.volume.min` / `obs.volume.max` | volume bounds     | enforce on IO                              |
| `obs.drift.method`                  | `psi`, `ks`, etc. | compute outside core                       |
| `obs.drift.threshold`               | threshold         | alert on breach                            |

Rules:

- Run checks in order.
- If a check fails with `severity='fail'`, stop and return failure; otherwise continue.
- Route failed data to quarantine datasets via output metadata.

Catalog + lineage surface:

| Surface         | Contract                                                                          | Notes                                               |
| --------------- | --------------------------------------------------------------------------------- | --------------------------------------------------- |
| Catalog adapter | `register_dataset(name, meta)`; `register_pipeline(spec)`                         | use `PipelineSpec.metadata` and `StepSpec.metadata` |
| Lineage export  | dataset lineage via `inputs/outputs`                                              | separate from task edges                            |
| Graph view      | `export_mermaid(spec)` => `graph LR` + nodes from steps + edges from `spec.edges` | human view                                          |
| OpenLineage     | emit events                                                                       | cross-platform lineage                              |

---

## Data Map and Lineage Visualization

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Provide a human-facing data map without exposing business logic.

Key takeaways:

- Data map is a catalog + lineage UI built from metadata and dataset edges.
- Visualization uses exported lineage graphs; no step code access required.
- Ownership and policy tags drive search, filters, and access.

| Surface          | Source                                | Adapter                       | Notes                                    |
| ---------------- | ------------------------------------- | ----------------------------- | ---------------------------------------- |
| Data map UI      | catalog + lineage events              | DataHub/OpenMetadata/Amundsen | dataset-centric, no code artifact access |
| Lineage graph    | `inputs/outputs` + `spec.edges`       | OpenLineage + graph export    | render dataset + step DAG                |
| Search/ownership | `catalog.*` + `ownership.*`           | catalog adapter               | team ownership + discoverability         |
| Policy filtering | `catalog.tier`, `governance.*`, `env` | governance adapter            | gated visibility by role and policy      |

Notes:

- Keep dataset identifiers stable (namespace + name + version).
- Publish both dataset lineage and step DAG for faster debugging.
- Provide read-only views for auditors and reviewers.

Implementation anchor (minimal):

```python
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot

snapshot = build_data_map_snapshot([pipeline_spec], release_version="v1")
```

---

## Reference Services (Local)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Provide runnable stacks for lineage, data map, and monitoring.

Key takeaways:

- Lineage + data map services are optional and decoupled.
- Monitoring is adapter-driven; these stacks are demo defaults.

| Capability  | Service          | Compose                                                                                                                                                  | URL                     | Default            |
| ----------- | ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- | ------------------ |
| Lineage API | Marquez          | [`tools/lineage/docker-compose.marquez.yml`](../../../tools/lineage/docker-compose.marquez.yml) ([RUN-33](../reference/runbook-registry.md))             | `http://localhost:5000` | no auth (local)    |
| Lineage UI  | Marquez Web      | [`tools/lineage/docker-compose.marquez.yml`](../../../tools/lineage/docker-compose.marquez.yml) ([RUN-33](../reference/runbook-registry.md))             | `http://localhost:3001` | no auth (local)    |
| Catalog API | DataHub GMS      | [`tools/datahub/docker-compose.datahub.yml`](../../../tools/datahub/docker-compose.datahub.yml) ([RUN-33](../reference/runbook-registry.md))             | `http://localhost:8086` | no auth (local)    |
| Catalog UI  | DataHub UI       | [`tools/datahub/docker-compose.datahub.yml`](../../../tools/datahub/docker-compose.datahub.yml) ([RUN-33](../reference/runbook-registry.md))             | `http://localhost:9002` | `admin/__SET_ME__` |
| Data map    | FastAPI data map | [`tools/data_map/docker-compose.data-map.yml`](../../../tools/data_map/docker-compose.data-map.yml) ([RUN-33](../reference/runbook-registry.md))         | `http://localhost:8000` | no auth (local)    |
| Monitoring  | Prometheus       | [`tools/monitoring/docker-compose.monitoring.yml`](../../../tools/monitoring/docker-compose.monitoring.yml) ([RUN-33](../reference/runbook-registry.md)) | `http://localhost:9090` | no auth (local)    |
| Monitoring  | Grafana          | [`tools/monitoring/docker-compose.monitoring.yml`](../../../tools/monitoring/docker-compose.monitoring.yml) ([RUN-33](../reference/runbook-registry.md)) | `http://localhost:3003` | `admin/__SET_ME__` |

Notes:

- Most compose files share the external network `tools_default`.
- Create the network once if missing ([RUN-27](../reference/runbook-registry.md)).
- DataHub quickstart uses its own `di_effect_datahub_network` and internal Kafka/MySQL/Elasticsearch
  with port offsets.
- DataHub images default to the Huawei mirror; override `DATAHUB_*_IMAGE` vars to use upstream
  registries.
- UI credentials are sourced from [tools/datahub/user.props](../../../tools/datahub/user.props).

---

## Data Map Quality Checks - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Keep the data map accurate with lightweight, policy-aligned checks.

Key takeaways:

- Checks are dataset-centric and do not require code artifact access.
- Gold tier gates are strict; lower tiers can warn.

| Check             | Signal                  | Threshold      | Action        |
| ----------------- | ----------------------- | -------------- | ------------- |
| Coverage          | `lineage.coverage_pct`  | >= 0.99 (gold) | block prod    |
| Gap count         | `lineage.gap.count`     | == 0           | replay/resync |
| Lineage freshness | `lineage.refresh.lag_s` | \<= SLA        | resync job    |
| Catalog freshness | `catalog.refresh.lag_s` | \<= SLA        | resync job    |
| Index freshness   | `data.map.index.lag_s`  | \<= SLA        | rebuild index |
| Ownership         | `catalog.owner.missing` | == 0           | block prod    |

Notes:

- Signal names are metrics/events, not metadata keys.
- Use the same thresholds as the data map SLOs in the runbook.

---

## Data Map Health Extensions - Hot Path

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Add hot path SLA health signals to the data map without changing policy keys.

Key takeaways:

- These fields extend the data map snapshot and do not belong to the policy registry.
- `health_score` and `health_status` are derived from the hot path runbook.
- The data map stores the latest snapshot only; raw time-series live in monitoring.

Suggested extension fields:

| Field                         | Meaning                                                       | Source                           |
| ----------------------------- | ------------------------------------------------------------- | -------------------------------- |
| `health_score`                | 0-100 composite score                                         | runbook calculation              |
| `health_status`               | green/yellow/red                                              | tier thresholds                  |
| `health_components`           | component scores (latency/freshness/quality/backlog/coverage) | runbook calculation              |
| `hot_e2e_latency_p99_ms`      | p99 end-to-end latency                                        | monitoring                       |
| `minute_publish_delay_p99_ms` | p99 minute publish delay                                      | monitoring                       |
| `patch_backlog_rows`          | patch backlog size                                            | monitoring                       |
| `backlog_limit_rows`          | dataset backlog cap                                           | catalog config                   |
| `freshness_sla_s`             | dataset SLA                                                   | metadata (`obs.freshness_sla_s`) |
| `last_degradation_step`       | last applied degrade step                                     | audit events                     |
| `last_backfill_window`        | most recent backfill window                                   | audit events                     |

Example (data map snapshot extension):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "health_score": 92,
  "health_status": "green",
  "health_components": {
    "latency": 0.96,
    "freshness": 0.94,
    "quality": 1.0,
    "backlog": 0.88,
    "coverage": 0.98
  },
  "hot_e2e_latency_p99_ms": 3800,
  "minute_publish_delay_p99_ms": 4200,
  "patch_backlog_rows": 12000,
  "backlog_limit_rows": 100000,
  "freshness_sla_s": 5,
  "last_degradation_step": "watermark_increase",
  "last_backfill_window": "2026-02-10T03:00:00Z/2026-02-10T03:10:00Z"
}
```

Update rules (minimum):

- Update on P1/P2 incidents, degradation changes, backfill completion, and daily close.
- Keep `health_status` aligned with `catalog.status` in the data map.
- Store raw time-series in monitoring; keep only the latest snapshot in the data map.

---

## Catalog/Data Map Config Example (Minimal)

> **Goal**: Show where `backlog_limit_rows` and optional health weight overrides live.

Example (data map settings store):

```json
{
  "datasets": {
    "ds://market/minute_rt": {
      "backlog_limit_rows": 100000,
      "health_weights": {
        "latency": 0.30,
        "freshness": 0.25,
        "quality": 0.25,
        "backlog": 0.10,
        "coverage": 0.10
      }
    },
    "ds://market/minute_enriched": {
      "backlog_limit_rows": 300000
    }
  }
}
```

Notes:

- If `health_weights` is omitted, use the runbook defaults.
- Changes are owned by platform/governance and audited like SLO overrides.
- Local tooling can merge health overrides via `DI_EFFECT_DATA_MAP_HEALTH_PATH` through
  `di-effect tools stacks up data_map` (JSON/TOML supported).
- Sample overrides:
  [`examples/data_platform/governance/data_map_health_overrides.sample.toml`][example-data-map-health-overrides-sample-config].
- Generator surface: `di-effect tools stacks up data_map`.

Operational anchor:
[Data Platform - Operations Runbook - Hot Path SLA
(5s)][guide-operations-data-platform-operations-runbook-hot-path-sla-5s].
Schema guide:
[Data Map Health Extension (Optional)](appendix.md#data-map-health-extension-optional).

---

## Impact Analysis and Change Blast Radius

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)

> **Goal**: Make change risk explicit and block unsafe promotions.

Key takeaways:

- Impact is derived from metadata diffs and lineage graph, not code.
- Changes are classified as low/medium/high with explicit gates.
- Blast radius is based on downstream count, tier, and SLA scope.

| Change type                 | Detection                             | Impact | Gate                        | Notes                    |
| --------------------------- | ------------------------------------- | ------ | --------------------------- | ------------------------ |
| Schema compatibility change | `schema.compatibility` != `backward`  | High   | approval + migration plan   | requires replay/backfill |
| Schema version major bump   | `schema.version` major increment      | High   | approval + replay window    | update consumers         |
| Lineage edge change         | `inputs/outputs` diff                 | High   | lineage diff + validation   | update data map          |
| Quality profile downgrade   | `quality.profile` relax               | Medium | governance approval         | document risk            |
| Retention reduction         | `lifecycle.retention_days` decrease   | High   | governance + legal approval | data loss risk           |
| Resource reduction          | `resource.*` decrease > 20%           | Medium | capacity test               | performance risk         |
| Owner/team change           | `catalog.owner`/`ownership.team` diff | Medium | owner approval              | audit accountability     |
| New sink type               | `sink.type` change                    | High   | integration test + replay   | new system boundary      |

Blast radius scoring (example):

```text
impact_score = downstream_count * tier_weight + sla_criticality
tier_weight: bronze=1, silver=3, gold=5
sla_criticality: 0 (none), 3 (non-critical), 6 (critical)
```

Gates by score:

- `impact_score` < 10: owner approval + standard CI.
- `impact_score` 10-24: platform approval + replay window.
- `impact_score` >= 25: platform + governance approval, canary + rollback plan.

Required artifacts for high impact:

- lineage diff report (`inputs/outputs` changes)
- consumer impact list (downstream datasets)
- replay plan + validation window
- updated data map snapshot

Notes:

- Impact analysis does not require code artifact content access.
- Store impact reports in the audit sink for traceability.

---

## Evidence Bundle

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and Observability](governance-observability.md)
- Example file:
  [`examples/data_platform/observability/pipeline_monitoring.py`][example-pipeline-monitoring-implementation]
- Example file:
  [`examples/data_platform/governance/catalog_access.py`][example-catalog-access-implementation]
- Example file:
  [`examples/data_platform/observability/hot_path_health.py`][example-hot-path-health-implementation]
- Example file:
  [`examples/data_platform/governance/compliance.py`][example-compliance-implementation]

  - Stage 4 emits audit events for access checks, redaction, and budget decisions.

- Smoke test (stage2): `tests/integration/data_platform`
  `test_data_platform_examples.py::test_stage2_governance_example`
  ([proof][proof-test-data-platform-examples-implementation])
- Smoke test (hot path health): `tests/integration/data_platform`
  `test_data_platform_examples.py::test_data_map_hot_path_health_example`
  ([proof][proof-test-data-platform-examples-implementation])
- Smoke test (stage4): `tests/integration/data_platform`
  `test_data_platform_examples.py::test_stage4_compliance_example`
  ([proof][proof-test-data-platform-examples-implementation])

[example-catalog-access-implementation]: ../../../examples/data_platform/governance/catalog_access.py
[example-compliance-implementation]: ../../../examples/data_platform/governance/compliance.py
[example-data-map-health-overrides-sample-config]: ../../../examples/data_platform/governance/data_map_health_overrides.sample.toml
[example-datahub-integration-implementation]: ../../../examples/data_platform/governance/datahub_integration.py
[example-hot-path-health-implementation]: ../../../examples/data_platform/observability/hot_path_health.py
[example-pipeline-monitoring-implementation]: ../../../examples/data_platform/observability/pipeline_monitoring.py
[example-quality-lineage-implementation]: ../../../examples/data_platform/governance/quality_lineage.py
[guide-access-request-and-policy-lifecycle-minimal]: #access-request-and-policy-lifecycle-minimal
[guide-audit-and-compliance-events-schema-retention]: #audit-and-compliance---events-schema-retention
[guide-data-quality-observability-catalog-lineage]: #data-quality-observability-catalog-lineage
[guide-data-quality-profiling-and-drift-monitoring-minimal]: #data-quality-profiling-and-drift-monitoring---minimal
[guide-operations-data-platform-operations-runbook-hot-path-sla-5s]: operations.md#data-platform---operations-runbook---hot-path-sla-5s
[proof-test-data-platform-examples-implementation]: ../../../tests/integration/data_platform/test_data_platform_examples.py
[registry-policy-registry-config]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
