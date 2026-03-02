# Audit and Compliance - Events, Schema, Retention

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Standardize event emission and make logs tamper-evident and queryable.

Key takeaways:

- Audit events are consistent across adapters.
- Retention is explicit and append-only by default.
- Safe encoding and redaction are mandatory.

| Event                 | Emitted By         | When         | Payload Keys                                          |
| --------------------- | ------------------ | ------------ | ----------------------------------------------------- |
| `pipeline.registered` | adapter            | build/export | `release.version`, `ownership.team`, `tags`           |
| `script.resolved`     | registry/adapter   | pre-run      | `script.id`, `script.hash`                            |
| `step.started`        | runtime            | run start    | `run_id`, `task_id`, `step.name`                      |
| `step.completed`      | runtime            | run end      | `run_id`, `task_id`, `status`                         |
| `quality.checked`     | quality adapter    | post-run     | `quality.profile`, `status`                           |
| `lineage.emitted`     | lineage adapter    | post-run     | `inputs`, `outputs`                                   |
| `governance.applied`  | governance adapter | pre-run      | `governance.classification`, `governance.redact_keys` |

Notes:

- Event names are emitted signals; payload keys should align with registry namespaces when
  applicable.
- `script.hash` is sourced from the script registry and included in audit payloads.

| Field             | Type | Notes                             |
| ----------------- | ---- | --------------------------------- |
| `time`            | str  | ISO-8601 UTC                      |
| `event`           | str  | `step.started`, `script.resolved` |
| `principal`       | str  | user or service account           |
| `action`          | str  | `execute`, `approve`              |
| `resource`        | str  | `script.id`, `pipeline.name`      |
| `decision`        | str  | `allow` or `deny`                 |
| `run_id`          | str  | Runtime correlation               |
| `script.hash`     | str  | Integrity pin (script registry)   |
| `release.version` | str  | Deployment version                |

Retention:

- `lifecycle.retention_days` applies to audit artifacts.
- Store append-only (WORM or immutable storage).
- Optional hash chain for tamper evidence.

Notes:

- Emit via hooks (ADR-027) or adapter callbacks.
- Payloads use safe encoding (ADR-026).
- Redact PII and keep audit exports separate from business data storage.
