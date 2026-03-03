# Governance Access Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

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
