# 10 Cross-Region and Lifecycle

## 10.1 Cross-Cluster and Data Sovereignty Strategy

Goal: meet sovereignty and multi-region availability needs.

- Single writer, multi-reader: primary writes, regional clusters subscribe read-only.
- Asynchronous replication for critical tables to avoid dual-write conflicts.
- Region isolation: sensitive data must not cross borders.
- DR promotion: read-only becomes write only during failover.

Sync modes (example):

| Scenario | Method | Notes |
| --- | --- | --- |
| Low latency | cross-cluster subscription | stream consistency |
| Historical sync | batch export/import | nightly window |
| Compliance isolation | masked sync | view-layer output |

Notes:

- Sovereignty driven by `governance.classification` and `governance.region`.
- Cross-region sync logs `export_event` and `replication_log`.

## 10.2 Platform Value and ROI

Goal: quantify platform investment and returns.

Core metrics:

- Research efficiency: backtest cycle time, experiment concurrency.
- Production stability: SLA pass rate, MTTR.
- Cost control: cost per dataset, compression ratio.
- Business output: factor launches, strategy contribution.

Example formula:

- `roi = (incremental_gain - platform_cost) / platform_cost`.

Cadence:

- Monthly: SLA/cost/usage.
- Quarterly: research efficiency and business contribution.

Notes:

- ROI ties to `ownership.team` and product tier.
- Low-ROI datasets enter downgrade/archival review.

## 10.3 Platform Productization and Self-Service Portal

Goal: lower onboarding cost and improve consumption efficiency.

Portal capabilities:

- Dataset search with tier labels (gold/silver/bronze).
- Self-service access request and approvals.
- SLA/quality/lineage visualization.
- Usage and cost visibility.

Self-service flow:

1. Search `dataset_id` and review contract.
2. Submit access request with role selection.
3. Generate API/subscription credentials after approval.
4. Retrieve sample queries and rate limits.

Notes:

- Portal must sync with data map and access control.
- Access and consumption events feed audit and billing.

## 10.4 Retention, Deletion, and Legal Hold

Lifecycle states:

| State | Trigger | Allowed actions | Notes |
| --- | --- | --- | --- |
| active | normal production | read/write | default |
| archived | archive complete | read-only | cold storage |
| legal_hold | legal hold | read-only | deletion blocked |
| purge_pending | deletion approved | read-only | waiting |
| purged | deletion done | no access | audit only |

Deletion flow:

1. Submit deletion request and compliance approval.
2. Validate legal_hold and dependencies.
3. Execute deletion and generate `purge_report.json`.
4. Update data map and audit events.

Notes:

- Legal hold overrides all actions.
- Deletions run in low-traffic windows with rollback plans.

## 10.5 Data Leak and Compliance Incident Response

Flow:

1. Detect: anomalous access/export/share alerts.
2. Contain: revoke access and freeze exports.
3. Assess: scope, classification, tenant impact.
4. Notify: compliance/legal/business owners.
5. Review: root cause and remediation plan.

Required evidence:

- `access_log.csv`, `export_event.json`, `incident_timeline.md`.

Notes:

- High-sensitivity data requires initial reporting within 24h.
- All actions recorded under `incident_id`.

## 10.6 Change Freeze Windows

| Window | Description | Allowed changes |
| --- | --- | --- |
| pre-market | 30m before open | emergency fixes only |
| trading hours | during session | no production changes |
| post-market | 30m after close | standard releases |
| weekends | non-trading | major upgrades |

Emergency changes:

- Require `incident_id` and rollback window.
- Limited to L1 hot path fixes.

## 10.7 Critical Dependency List and Drills

Dependency fields:

| Field | Meaning |
| --- | --- |
| dataset_id | critical dataset |
| upstream | upstream deps |
| downstream | key consumers |
| tier | gold/silver/bronze |
| rto/rpo | recovery targets |

Drills:

- Quarterly dependency failure drills.
- Results recorded in runbooks and audit.

Notes:

- Critical paths default to gold datasets.
- Dependency changes update data map lineage.

## 10.8 Contract Test Suite and CI Gates

Goal: verify contracts, quality, and compatibility before release.

Test scope:

| Type | Content | Output |
| --- | --- | --- |
| schema | field diff/compatibility | `schema_diff.json` |
| quality | row/null/uniqueness | `quality_report.json` |
| sla | freshness/latency | `sla_metrics.csv` |
| contract | API/field contract | `contract_check.md` |

Gate rules:

- `schema.version` change must pass compatibility checks.
- Gold dataset quality failure blocks release.
- SLA evidence must include peak trading windows.

Notes:

- Test suite aligns with runbook thresholds.
- Results update data map version history.
- Evidence artifacts align with the 4.7 acceptance deliverables.

## 10.9 Data Product Retirement and Replacement

Retirement flow:

1. Mark `deprecated=true` with announcement and alternatives.
2. Keep dual-write/compat period during transition.
3. Freeze writes and shut down external access at end of grace period.
4. Archive/delete and update data map and audit events.

Grace period guidance:

| Tier | Grace period | Notes |
| --- | --- | --- |
| Gold | >= 90 days | external notice required |
| Silver | >= 60 days | negotiable |
| Bronze | >= 30 days | minimal impact |

## 10.10 Access Credentials and Key Lifecycle

- Rotate credentials and keys on schedule.
- Revoke keys on role changes or incident response.
- Track key versions in audit logs.
- Automate expiration warnings and renewal workflows.
