# Tier-Based Overrides (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide tier-specific defaults without expanding policy surface.

| Tier   | Freshness SLA (`obs.freshness_sla_s`) | Quality profile | Volume bounds (`obs.volume.*`) | Notes                |
| ------ | ------------------------------------- | --------------- | ------------------------------ | -------------------- |
| Gold   | `3600` (1 hour)                       | `strict`        | tighter bounds                 | customer-facing KPIs |
| Silver | `14400` (4 hours)                     | `standard`      | normal bounds                  | internal analytics   |
| Bronze | `86400` (24 hours)                    | `basic`         | loose bounds                   | exploratory/low risk |

Notes:

- Apply overrides by `catalog.tier`.
- Defaults align with Default Thresholds (Minimal) (see
  [Default Thresholds (Minimal)](../../90_APPENDIX/21_DEFAULT_THRESHOLDS_MINIMAL.md)).
- Tier-to-signal mapping lives in Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../../90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)).

---

## SLO Exceptions and Escalation

| Exception                  | Approval              | TTL     | Requirements              |
| -------------------------- | --------------------- | ------- | ------------------------- |
| New pipeline               | platform              | 30 days | rollout plan              |
| External dependency outage | platform              | 7 days  | incident ticket           |
| Backfill campaign          | platform + governance | 14 days | limited to defined window |

Escalation:

- A metric breach raises an alert and triggers triage.
- Minor issues are fixed in dev/test; major issues trigger an incident with rollback or patch.
- Exceptions and incidents are logged with `release.version` and `ownership.team`.
- Expired exceptions fail fast in prod.

---

## Quality and Lineage Closed Loop

> **Goal**: Guarantee that quality and lineage form a minimal closed loop.

Key takeaways:

- Quality results are emitted as signals and used for promotion gates.
- Lineage is derived from `inputs/outputs` plus catalog metadata.

| Stage    | Input          | Metadata keys                 | Output            |
| -------- | -------------- | ----------------------------- | ----------------- |
| Declare  | dataset ids    | `inputs/outputs`, `catalog.*` | lineage edges     |
| Validate | step outputs   | `quality.*`, `schema.*`       | `quality.pass`    |
| Emit     | hooks/adapters | `lineage.emit`, `audit.sink`  | `lineage.emitted` |
| Gate     | CI or runtime  | `quality.profile`, `sla.*`    | promote or block  |

Notes:

- Minimal lineage contract: `inputs/outputs`, `catalog.name`, `catalog.owner`.
- Minimal quality contract: `quality.checks`, `quality.severity`, `quality.profile`.
- `quality.*` refers to metadata keys; `quality.pass` is a signal emitted by the quality adapter.
- Data maps consume lineage events; no script content required.
- `lineage.emitted` is emitted only when `lineage.emit=true`.

---

## Data Map SLA and Refresh Cadence

> **Goal**: Keep the data map trustworthy, fresh, and usable for operations.

Key takeaways:

- Refresh cadences scale by tier; gold is near-real-time.
- Staleness is measured as signals, not metadata keys.
- UI performance is an SLO, not a best-effort.

Cadence by tier:

| Tier   | Catalog refresh target | Lineage refresh target | Search index target | Notes             |
| ------ | ---------------------- | ---------------------- | ------------------- | ----------------- |
| Bronze | \<= 24h                | \<= 24h                | daily               | best-effort       |
| Silver | \<= 6h                 | \<= 6h                 | \<= 6h              | alerts on breach  |
| Gold   | \<= 2h                 | \<= 2h                 | \<= 2h              | SLO-gated in prod |

Signals (metrics, not metadata):

| Signal                  | Source           | Target (prod) | Notes                   |
| ----------------------- | ---------------- | ------------- | ----------------------- |
| `catalog.refresh.lag_s` | catalog adapter  | \<= tier SLA  | staleness from registry |
| `lineage.refresh.lag_s` | lineage adapter  | \<= tier SLA  | staleness from events   |
| `data.map.index.lag_s`  | search/index job | \<= tier SLA  | UI index freshness      |

UI SLOs (prod):

| Metric                   | Target   | Notes                  |
| ------------------------ | -------- | ---------------------- |
| `data.map.ui.p95_ms`     | \<= 800  | catalog + lineage view |
| `data.map.ui.error_rate` | \<= 1%   | exclude 4xx            |
| `data.map.availability`  | >= 99.9% | monthly                |

Notes:

- Tier targets are policy defaults; governance can raise them.
- Staleness > 2x SLA triggers incident and re-sync.

---

## Data Map SLA Exceptions

> **Goal**: Allow controlled exceptions without breaking trust.

Key takeaways:

- Exceptions are time-bound and auditable.
- Gold tier exceptions require platform + governance approval.
- Expired exceptions block prod promotion.

| Exception type          | Approval              | TTL     | Requirements                 | Notes                     |
| ----------------------- | --------------------- | ------- | ---------------------------- | ------------------------- |
| New data product        | platform              | 30 days | rollout plan + owners set    | gold tier requires review |
| External catalog outage | platform              | 7 days  | incident ticket + workaround | resync after recovery     |
| Large backfill campaign | platform + governance | 14 days | scoped window + replay plan  | log `backfill.window`     |
| Ownership transition    | platform + data owner | 14 days | ownership sync plan          | update data map snapshot  |

Notes:

- Log exceptions with `release.version` and `ownership.team`.
- Include data map staleness metrics in the exception record.

---

## Lifecycle and Deprecation Policy

| Item          | Stage/Cadence  | Window/Support        | Notes                                          |
| ------------- | -------------- | --------------------- | ---------------------------------------------- |
| Adapter API   | warn -> remove | 2 minor -> next major | docs first; migration required                 |
| Schema change | warn -> remove | 1 minor -> next major | backward compatible only; new `schema.version` |
| Release patch | monthly        | support 90 days       | bug fixes only                                 |
| Release minor | quarterly      | support 12 months     | feature additions                              |
| Release major | yearly         | support 24 months     | breaking changes                               |

Deprecations are tied to `release.version`; adapters stay backward compatible during warn windows.
Support windows define security and critical bug fix eligibility.

---

## Governance, Risk, and Onboarding

| Type    | Item           | Impact/Policy               | Mitigation/Enforcement                 |
| ------- | -------------- | --------------------------- | -------------------------------------- |
| Risk    | Adapter drift  | integration failures        | parity tests + compatibility matrix    |
| Risk    | Script leakage | compliance breach           | RBAC/ABAC + redaction                  |
| Risk    | Data loss      | integrity issues            | idempotent sinks + backfill            |
| Risk    | SLA breach     | trust erosion               | SLA alerts + rollback                  |
| Risk    | Audit gaps     | regulatory risk             | `audit.degraded` fail-fast in prod     |
| Control | PII handling   | `governance.classification` | governance adapter; redaction required |
| Control | Retention      | `lifecycle.retention_days`  | storage adapter; archive before delete |
| Control | Audit          | `audit.sink`                | audit sink; append-only                |
| Control | Access         | RBAC/ABAC                   | registry + runtime; deny by default    |

Review quarterly and map mitigations to owners in RACI. Controls are validated in CI and enforced in
runtime adapters.

Onboarding checklist:

- Register team namespace and default `resource.queue`.
- Set `catalog.owner` and `catalog.tier`.
- Configure vault secrets.
- Enable audit export and lineage emission.
- Run a dev pipeline and validate `quality.*`.

Completion requires a clean policy lint and visible audit logs.
