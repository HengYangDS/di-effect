# Data Platform - Operations Runbook - Governance and Compliance

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Governance and
  Compliance](#data-platform---operations-runbook---governance-and-compliance)
- [Other Focus Areas - Governance and Compliance](#other-focus-areas---governance-and-compliance)

______________________________________________________________________

## Data Contract and Change Governance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Prevent silent breakage across producers and consumers.

Key takeaways:

- Contract changes are versioned and audited.
- Compatibility rules are enforced in CI and at run time.

| Aspect     | Policy                  | Metadata keys                            | Notes                                             |
| ---------- | ----------------------- | ---------------------------------------- | ------------------------------------------------- |
| Schema     | version + compatibility | `schema.version`, `schema.compatibility` | backward/forward rules                            |
| Validation | gate on release         | `quality.checks`, `quality.profile`      | fail fast in prod                                 |
| Ownership  | accountable owner       | `catalog.owner`, `ownership.team`        | routed alerts                                     |
| Release    | immutable tags          | `release.version`                        | deterministic rollback; script hash from registry |

Change workflow:

1. Propose new `schema.version` and compatibility.
1. Run shadow validation in test.
1. Promote with `release.version` pinned.
1. Deprecate old version after TTL.

Compatibility rules (minimal):

| Change type   | Allowed | Gate              | Notes                  |
| ------------- | ------- | ----------------- | ---------------------- |
| Add column    | yes     | shadow validation | default value required |
| Remove column | no      | block             | requires new version   |
| Type widen    | yes     | canary            | backward compatible    |
| Type narrow   | no      | block             | breaking change        |

______________________________________________________________________

## Dataset Identity and Rename Policy (Minimal)

Key takeaways:

- Dataset identity is stable; names can change only via aliases.
- Renames are governance events and require lineage and impact updates.

Rules (minimal):

| Case            | Rule                                   | Evidence                       | Notes                       |
| --------------- | -------------------------------------- | ------------------------------ | --------------------------- |
| Rename          | keep stable dataset id; add alias      | impact report + lineage update | dual publish for TTL window |
| Merge/split     | create new dataset ids                 | impact report + migration plan | old ids deprecated          |
| Namespace clash | resolve by namespace, no global rename | catalog owner approval         | avoids hidden collisions    |

Notes:

- Aliases live in the catalog layer, not in pipeline code.
- Renames must update the data map and downstream ownership records.

______________________________________________________________________

## Contract Change Flow - Approval -> Canary -> Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Provide a safe path for schema evolution.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Owner["Owner"]
 direction LR
 A["Propose Schema"]
 E["Revise Change"]
 end
 subgraph Platform["Platform/CI"]
 direction LR
 B["Shadow Validate"]
 C{Compat Check}
 end
 subgraph Runtime["Runtime"]
 direction LR
 D["Canary Run"]
 F["Monitor Signals"]
 G{Stable}
 H["Promote Release"]
 I["Rollback Version"]
 end

 A --> B --> C
 C -->|Pass| D
 C -->|Fail| E
 E --> A
 D --> F --> G
 G -->|Yes| H
 G -->|No| I

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,F,H,I,E step
 class C,G decision
```

Notes:

- Canary uses a bounded window and pinned `release.version`.
- Rollback re-pins to prior `schema.version` and the script registry hash (`script.hash`).

______________________________________________________________________

## Contract Test Suite and CI Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Validate schema, quality, and SLA before promotion.

Key takeaways:

- CI gates run on every contract change.
- Gold datasets fail fast on quality or SLA breaches.
- Evidence is stored alongside the data map snapshot.

| Test     | Scope                  | Output                | Gate                     |
| -------- | ---------------------- | --------------------- | ------------------------ |
| Schema   | compatibility + diff   | `schema_diff.json`    | block breaking changes   |
| Quality  | row/null/unique checks | `quality_report.json` | block on failure         |
| SLA      | freshness + latency    | `sla_metrics.csv`     | block on hot-path breach |
| Contract | API + field contract   | `contract_check.md`   | warn or block by tier    |

Notes:

- Bind results to `release.version` and `schema.version`.
- Store artifacts in the audit sink for traceability.

______________________________________________________________________

## End-to-End Reconciliation and Acceptance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Confirm data correctness after changes or recovery.

| Check       | Signal             | Tool            | Pass criteria    |
| ----------- | ------------------ | --------------- | ---------------- |
| Row count   | `data.volume.rows` | hooks + audit   | within bounds    |
| Checksums   | hash comparison    | snapshot diff   | match for window |
| As-of joins | PIT join counts    | query           | expected range   |
| Quality     | `quality.pass`     | quality adapter | true             |

Notes:

- Use the same `backfill.window` when reconciling.
- Record acceptance in audit logs.

Reconciliation strategy (minimal):

| Step    | Method                | Output          |
| ------- | --------------------- | --------------- |
| Profile | count + min/max       | baseline stats  |
| Hash    | checksum by partition | drift signal    |
| Join    | PIT as-of join        | integrity check |
| Diff    | sample + full         | report          |

Tolerance policy:

- `obs.volume.min/max` defines allowable row count delta.
- Checksum mismatch triggers a replay for the same window.
- Sample diff > threshold requires full diff.

______________________________________________________________________

## Quality Gate Checklist (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Standardize quality checks before promotion.

| Check          | Purpose                   | Failure action    |
| -------------- | ------------------------- | ----------------- |
| schema/version | enforce schema match      | block release     |
| row_count      | detect volume drift       | quarantine window |
| null_ratio     | guard critical fields     | warn or block     |
| key_uniqueness | enforce PK integrity      | block release     |
| time_order     | enforce time monotonicity | replay window     |
| pit_gap        | detect PIT gaps           | freeze + backfill |

Notes:

- Gold datasets default to strict mode; Silver/Bronze may warn.
- Sync results to the data map health snapshot.

______________________________________________________________________

## Reconciliation Pipeline (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Validate consistency across raw, clean, feature, and serving layers.

Scope (minimum):

- raw vs clean vs feature vs serving
- realtime vs replay (batch/stream parity)
- PIT vs base (as-of correctness)

Checks (example):

| Check            | Granularity | Pass threshold |
| ---------------- | ----------- | -------------- |
| `row_count_diff` | date+sym    | \<= 0.1%       |
| `checksum_diff`  | date        | 0              |
| `quantile_diff`  | date+sym    | \<= 0.5%       |

Notes:

- Write results to `quality_report.json` and data map snapshots.
- Failures route to replay + quarantine.

Report template (fields):

- `window`, `partition.key`, `partition.value`
- `row_count`, `row_delta_pct`
- `checksum_match`, `sample_mismatch_pct`
- `quality.pass`, `lineage.emitted`

Notes:

- Store reports in audit sink and catalog metadata.
- Use the same `release.version` as the recovery run.

______________________________________________________________________

## Security and Compliance Baseline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Provide minimum viable security posture.

| Control   | Mechanism                               | Evidence          |
| --------- | --------------------------------------- | ----------------- |
| Secrets   | vault + rotation                        | audit log entries |
| PII       | `governance.classification` + redaction | redaction reports |
| Access    | RBAC/ABAC                               | access reports    |
| Retention | `lifecycle.*`                           | archive logs      |

Notes:

- Never log raw PII; enforce `governance.redact_keys`.
- Audit logs are append-only.

Security baseline (minimal):

| Area    | Requirement          | Evidence           |
| ------- | -------------------- | ------------------ |
| Secrets | rotate every 90 days | rotation audit log |
| PII     | classify + redact    | redaction report   |
| Access  | least privilege      | access review      |
| Audit   | retain >= 365 days   | retention policy   |

Policy hooks:

- Block deployment if `governance.classification` is missing.
- Warn if `audit.sink` not configured in prod.
- Redaction required for `pii` or `confidential` tiers.

______________________________________________________________________

## Data Export Compliance Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Control external data exports with a consistent audit trail.

Minimum controls:

- Enforce `governance.classification` for export eligibility.
- Require approval and masking policy version.
- Record export events with `result_uri` and checksum.

Export event payload (example):

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- External exports must be tied to approval events.
- Attach checksum and snapshot version when possible.

______________________________________________________________________

## Data Retention, Deletion, and Legal Hold (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Ensure deletion is approved, auditable, and blocked by legal hold.

Lifecycle states (minimal):

| State         | Trigger            | Allowed actions | Evidence            |
| ------------- | ------------------ | --------------- | ------------------- |
| active        | normal production  | read/write      | catalog record      |
| archived      | retention reached  | read-only       | archive log         |
| legal_hold    | compliance request | read-only       | legal hold ticket   |
| purge_pending | approvals complete | read-only       | delete approval     |
| purged        | purge executed     | no access       | `purge_report.json` |

Deletion flow:

1. Submit delete request + approvals.
1. Check `governance.legal_hold` + downstream dependencies.
1. Execute purge and generate `purge_report.json`.
1. Update data map + emit audit event.

Notes:

- `lifecycle.retention_days` defines when archival begins.
- Legal hold overrides all purge requests.

______________________________________________________________________

## Data Leak and Compliance Incident Response (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Contain data leaks and preserve audit evidence.

| Stage     | Action                             | Evidence              |
| --------- | ---------------------------------- | --------------------- |
| Detect    | DLP/audit alert                    | incident ticket       |
| Contain   | revoke tokens + quarantine exports | `access.revoke` event |
| Notify    | compliance + stakeholders          | comms log             |
| Remediate | rotate secrets + patch             | change record         |

Notes:

- Link incidents to `export_event` and `audit_event` ids.
- Use the [incident template](incident-template.md) for postmortem and follow-ups.

______________________________________________________________________

## Credential Lifecycle Management (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Rotate credentials, enforce least privilege, and keep audit trails.

Key takeaways:

- Issue credentials through a central service, not manual sharing.
- Rotate every 90 days or on incident response.
- Record all changes in audit logs.

| Field           | Description           |
| --------------- | --------------------- |
| `credential_id` | unique id             |
| `subject`       | user/service identity |
| `issued_at`     | issue time (UTC)      |
| `expires_at`    | planned rotation      |
| `revoked_at`    | revoke time           |

Notes:

- Production credentials are never shared across teams.
- Bind credentials to `tenant_id` and `ownership.team`.

______________________________________________________________________

## Break-Glass Access (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Allow emergency access without losing auditability.

| Step    | Action                        | Evidence               |
| ------- | ----------------------------- | ---------------------- |
| Request | open incident + justification | `incident_id`          |
| Grant   | time-boxed minimal role       | `access.granted` event |
| Revoke  | auto-revoke at expiry         | `access.revoked` event |
| Review  | postmortem + follow-up        | review record          |

Notes:

- Full-access grants must trigger immediate alerts.
- Always attach `incident_id` to audit events.

______________________________________________________________________

## Compliance Evidence Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Provide a minimum evidence set for audits.

Checklist:

- Data classification registry entries for all datasets.
- Access logs for last 12 months.
- Audit sink health (`audit.degraded=0` in prod).
- Retention and deletion logs.

Notes:

- Evidence should be stored in immutable storage.
- Export in CSV or JSON for audit requests.

______________________________________________________________________

## Access Review - Minimal Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Provide a lightweight, repeatable access review format.

Required fields (minimal):

- review window (start/end)
- reviewers (owner + governance)
- datasets in scope
- roles and grants
- exceptions and expirations
- decision + follow-up actions

Template: see
[Access Review Template (Minimal)](../appendix.md#access-review-template-minimal).

______________________________________________________________________

## Governance Access Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Ensure access, redaction, and audit are applied consistently.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Requester["Requester"]
 direction LR
 A["Access Request"]
 end
 subgraph Governance["Governance"]
 direction LR
 B["RBAC/ABAC Check"]
 C{Allowed}
 D["Deny Log"]
 end
 subgraph Platform["Platform"]
 direction LR
 E["Classify Data"]
 F["Redact Keys"]
 G["Grant Access"]
 H["Audit Event"]
 end

 A --> B --> C
 C -->|No| D
 C -->|Yes| E --> F --> G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,E,F,G,H step
 class C decision
```

Access gates (minimal):

| Gate           | Policy                      | Signal            | Action     |
| -------------- | --------------------------- | ----------------- | ---------- |
| Role           | `ownership.team` + RBAC     | access report     | allow/deny |
| Classification | `governance.classification` | audit event       | redact     |
| Lineage        | `lineage.emit`              | `lineage.emitted` | register   |
| Audit          | `audit.sink`                | audit event       | record     |

Role visibility (minimal):

| Role      | See scripts | See logic | See orchestration |
| --------- | ----------- | --------- | ----------------- |
| Analyst   | yes         | yes       | no                |
| Developer | no          | no        | yes               |
| Owner     | yes         | yes       | yes               |
| Admin     | yes         | yes       | yes               |

Approval automation (minimal):

| Step      | Trigger           | Event                            | Owner     |
| --------- | ----------------- | -------------------------------- | --------- |
| Request   | user submits      | `access.requested`               | requester |
| Decision  | policy engine     | `access.granted`/`access.denied` | security  |
| Provision | provisioning hook | `access.provisioned`             | platform  |
| Audit     | emit event        | `access.audited`                 | platform  |

Field-level redaction (minimal):

| Classification | Policy | Example                | Notes                    |
| -------------- | ------ | ---------------------- | ------------------------ |
| `pii`          | mask   | email -> e\*\*\*@x.com | reversible only in vault |
| `confidential` | hash   | id -> sha256           | keep joinable            |
| `public`       | none   | n/a                    | no redaction             |

Audit event payload (minimal):

```json
{
  "event": "access.granted",
  "actor": "user:alice",
  "resource": "dataset:orders",
  "classification": "pii",
  "redact_keys": ["email", "ssn"],
  "run_id": "run_20250101_01",
  "env": "prod",
  "timestamp": "2026-01-27T00:00:00Z"
}
```

Audit event catalog (minimal):

| Event                 | When            | Key fields      |
| --------------------- | --------------- | --------------- |
| `access.requested`    | before approval | actor, resource |
| `access.granted`      | after approval  | actor, resource |
| `access.denied`       | deny            | actor, reason   |
| `lineage.emitted`     | post-run        | inputs, outputs |
| `quality.failed`      | check fail      | checks, window  |
| `checkpoint.advanced` | after write     | checkpoint.key  |
| `backfill.started`    | replay          | window, run_id  |
| `backfill.completed`  | replay done     | window, status  |
| `release.promoted`    | prod promote    | release.version |
| `release.rolled_back` | rollback        | release.version |

Audit payload required fields:

| Field       | Type | Purpose    | Notes            |
| ----------- | ---- | ---------- | ---------------- |
| `event`     | str  | event name | from catalog     |
| `timestamp` | str  | UTC time   | ISO-8601         |
| `actor`     | str  | identity   | user/service     |
| `resource`  | str  | target     | dataset/pipeline |
| `run_id`    | str  | trace id   | correlate        |
| `env`       | str  | stage      | dev/test/prod    |

Audit optional fields:

| Field             | Type | Purpose     | Notes        |
| ----------------- | ---- | ----------- | ------------ |
| `latency_ms`      | int  | performance | p95          |
| `row_count`       | int  | volume      | partition    |
| `checksum`        | str  | integrity   | window hash  |
| `quality.profile` | str  | policy      | profile name |
| `lineage.emitted` | bool | lineage     | emitted      |

Retention and archival (minimal):

| Item        | Policy      | Key                        | Action              |
| ----------- | ----------- | -------------------------- | ------------------- |
| Audit logs  | >= 365 days | `lifecycle.retention_days` | archive then delete |
| Lineage     | >= 365 days | `lifecycle.retention_days` | archive             |
| Checkpoints | >= 90 days  | `lifecycle.retention_days` | prune               |

Audit retention flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Ingest["Audit Sink"]
 direction LR
 A["Audit Event"]
 B["Append Store"]
 end
 subgraph Retain["Retention"]
 direction LR
 C["Retention Window"]
 D{Expire}
 end
 subgraph Archive["Archive"]
 direction LR
 E["Archive Storage"]
 F["Delete Primary"]
 end

 A --> B --> C --> D
 D -->|No| C
 D -->|Yes| E --> F

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class A,B,C,E,F step
class D decision
```

______________________________________________________________________

## Cross-Team Sharing Agreement (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](#other-focus-areas---governance-and-compliance)

> **Goal**: Define shared responsibility and support expectations.

Agreement fields (minimal):

| Field     | Description                   |
| --------- | ----------------------------- |
| `scope`   | shared datasets and use cases |
| `sla`     | targets + exceptions          |
| `cost`    | allocation and chargeback     |
| `support` | support window + on-call      |
| `exit`    | deprecation and offboarding   |

Notes:

- Attach agreements to `dataset_id` and `tenant_id`.
- Breaches trigger tier downgrade or access suspension.

______________________________________________________________________

## Other Focus Areas - Governance and Compliance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Governance and
  Compliance](#data-platform---operations-runbook---governance-and-compliance)

______________________________________________________________________

## Section Index

This document is split into focused sections:

- [Data Contract and Change
  Governance](#data-contract-and-change-governance)
- [Contract Change Flow - Approval -> Canary ->
  Rollback](#contract-change-flow---approval---canary---rollback)
- [Contract Test Suite and CI Gate
  (Minimal)](#contract-test-suite-and-ci-gate-minimal)
- [End-to-End Reconciliation and
  Acceptance](#end-to-end-reconciliation-and-acceptance)
- [Quality Gate Checklist
  (Minimal)](#quality-gate-checklist-minimal)
- [Reconciliation Pipeline
  (Minimal)](#reconciliation-pipeline-minimal)
- [Security and Compliance
  Baseline](#security-and-compliance-baseline)
- [Data Export Compliance Gate
  (Minimal)](#data-export-compliance-gate-minimal)
- [Data Retention, Deletion, and Legal Hold
  (Minimal)](#data-retention-deletion-and-legal-hold-minimal)
- [Data Leak and Compliance Incident Response
  (Minimal)](#data-leak-and-compliance-incident-response-minimal)
- [Credential Lifecycle Management
  (Minimal)](#credential-lifecycle-management-minimal)
- [Break-Glass Access
  (Minimal)](#break-glass-access-minimal)
- [Compliance Evidence
  Checklist](#compliance-evidence-checklist)
- [Access Review - Minimal
  Template](#access-review---minimal-template)
- [Governance Access
  Flow](#governance-access-flow)
- [Cross-Team Sharing Agreement
  (Minimal)](#cross-team-sharing-agreement-minimal)

For cross-links and navigation, use the section index above.
