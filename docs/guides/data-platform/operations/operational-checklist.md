# Data Platform - Operations Runbook - Operational Checklist

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

## Contents

- [Operational Checklist](#operational-checklist)
- [Data Product Acceptance Checklist (Minimal)](#data-product-acceptance-checklist-minimal)
- [Data Product Tier Change Checklist (Minimal)](#data-product-tier-change-checklist-minimal)
- [Data Product Retirement Checklist (Minimal)](#data-product-retirement-checklist-minimal)
- [Retirement Notice Windows (Minimal)](#retirement-notice-windows-minimal)
- [Data Map Operations Checklist](#data-map-operations-checklist)
- [Operational Reporting - Minimal](#operational-reporting---minimal)
- [Troubleshooting - Airflow MySQL Auth](#troubleshooting---airflow-mysql-auth)
- [Troubleshooting - Airflow Metadata DB](#troubleshooting---airflow-metadata-db)
- [Troubleshooting - Airflow DAG Serialization](#troubleshooting---airflow-dag-serialization)
- [Troubleshooting - Airflow Logical Date](#troubleshooting---airflow-logical-date)

______________________________________________________________________

## Operational Checklist

Key takeaways:

- Versioning and observability are non-optional.
- Compatibility must be preserved across adapters.
- Policy keys follow the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml));
  Policy DSL - Metadata Keys in
  [Policy DSL - Metadata Keys](../appendix.md#policy-dsl---metadata-keys) is the documentation
  mirror; signals are emitted by adapters and hooks.
- Hot path SLA handling is centralized in [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](hot-path-sla-5s.md).

Summary:

| Area                  | Must-have                          |
| --------------------- | ---------------------------------- |
| Code-as-config        | metadata in code + typed overrides |
| Versioning            | pinned releases and safe rollback  |
| Observability/Lineage | lineage + audit signals            |
| Adapter compatibility | parity and policy mapping          |

Detail checklist:

- **Code-as-config**: metadata in code -> PipelineSpec; env overrides via typed config;
  dynaconf/python-dotenv/pydantic v1.
- **Versioning**: `release.version` tagged; breaking schema => new version; backfills pinned to
  release; rollback via adapter runbooks.
- **Change window**: release freeze calendar; emergency override requires approval; log
  `change_window_id` + `freeze.override_id`.
- **Observability/Lineage**: Result metadata for tracing/audit; tags + `ownership.team` route
  signals; `inputs/outputs` export lineage; hooks/logs emitted by adapters; runtime context
  normalized.
- **Dependency map**: maintain critical dependency list + owners; drill annually; store evidence in
  the audit sink.
- **Adapter compatibility**: preserve order + edges; map retries/timeouts; preserve Result
  boundaries; DI stays inside task execution; runtime overrides allowed; local parity; stable export
  ids; respect parallelism/checkpoint; enforce resource/SLA; redaction/governance on outputs/logs.

______________________________________________________________________

## Data Product Acceptance Checklist (Minimal)

> **Goal**: Gate production data products with consistent evidence.

| Gate               | Threshold                             | Evidence                      |
| ------------------ | ------------------------------------- | ----------------------------- |
| L1 SLA coverage    | P99 \<= 5s for >= 95% trading windows | hot path dashboard            |
| Quality gates      | `quality.pass=true`, key checks pass  | quality report                |
| PIT reconcile      | `pit.gap.count=0`, diff \<= 0.5%      | PIT report                    |
| Lineage + audit    | lineage emitted + audit sink healthy  | lineage snapshot + audit logs |
| Rollback + degrade | drills recorded and approved          | drill record + runbook        |

Evidence bundle (minimum):

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`
- `release_notes.md`, `runbook.md`, `diff_report.md`

Notes:

- For non-L1 datasets, apply tier thresholds via [Tier-to-Threshold Matrix
  (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal).
- Any active P1 incident defaults to no-go.

______________________________________________________________________

## Data Product Tier Change Checklist (Minimal)

> **Goal**: Promote or demote tiers with consistent evidence.

Upgrade criteria (minimal):

| Requirement | Threshold          | Evidence         |
| ----------- | ------------------ | ---------------- |
| SLA         | >= 99% for 30 days | SLA dashboard    |
| Quality     | pass rate >= 99%   | quality report   |
| Lineage     | coverage >= 95%    | lineage snapshot |
| Support     | on-call coverage   | runbook          |

Downgrade triggers (minimal):

| Trigger          | Window             | Action          |
| ---------------- | ------------------ | --------------- |
| SLA breach       | 7 days             | demote tier     |
| Quality fail     | 3 consecutive runs | demote tier     |
| Cost over budget | 2 cycles           | review + demote |

Notes:

- Record tier changes in the data map with reasons and timestamps.
- Notify subscribers before tier changes.

______________________________________________________________________

## Data Product Retirement Checklist (Minimal)

> **Goal**: Retire datasets without breaking downstream consumers.

| Step       | Requirement                         | Evidence            |
| ---------- | ----------------------------------- | ------------------- |
| Deprecate  | set `deprecated=true` + replacement | change notice       |
| Transition | dual-run window                     | diff report         |
| Migrate    | downstream acknowledgements         | `subscriber_ack`    |
| Freeze     | read-only + archive                 | data map update     |
| Purge      | follow retention/legal hold         | `purge_report.json` |

Notes:

- Apply legal hold rules before purge.
- Tie retirement to `dataset_id` and `release.version`.

______________________________________________________________________

## Retirement Notice Windows (Minimal)

> **Goal**: Provide default notice windows by tier for deprecation and retirement.

| Tier   | Default notice window | Notes                    |
| ------ | --------------------- | ------------------------ |
| Gold   | >= 90 days            | external notice required |
| Silver | >= 60 days            | negotiable               |
| Bronze | >= 30 days            | minimal impact           |

Notes:

- Override by contract or regulatory obligations.
- Record approved overrides in change notices and the data map.

______________________________________________________________________

## Data Map Operations Checklist

Key takeaways:

- Data map freshness is an SLO, not a best-effort task.
- Ownership and lineage gaps block production for gold tier.

| Area                | Requirements                                                                                         |
| ------------------- | ---------------------------------------------------------------------------------------------------- |
| Refresh cadence     | catalog + lineage + index jobs scheduled; verify `catalog.refresh.lag_s` and `lineage.refresh.lag_s` |
| Coverage            | `lineage.coverage_pct` >= 0.99 for gold; gap count = 0                                               |
| Ownership integrity | `catalog.owner` and `ownership.team` present; drift resolved before prod                             |
| UI reliability      | `data.map.ui.p95_ms` \<= 800 and error rate \<= 1%                                                   |
| Audit trail         | snapshots stored in audit sink; data map updates are auditable                                       |

Notes:

- Fail prod promotion when gold-tier lineage coverage < 0.99.
- Ownership sync runs daily; rerun after registry changes.

______________________________________________________________________

## Operational Reporting - Minimal

Key takeaways:

- Reports are summary-only; no business logic exposure.
- Use stable signals and audit logs as the source.

Required report (weekly):

- freshness and quality summary
- PIT/CDC incidents and recovery actions
- data map health (`lineage.coverage_pct`, `data.map.index.lag_s`)
- release/promotion activity
- top cost drivers by `ownership.team`

Template: see Ops Report Template (Minimal) (Ops Report Template) in
[Ops Report Template (Minimal)](../appendix.md#ops-report-template-minimal).

______________________________________________________________________

## Troubleshooting - Airflow MySQL Auth

Key takeaways:

- Ensure the integration stack is up and MySQL users are provisioned.
- Align env vars with the bootstrap user (`admin` by default).

Checklist:

- Run [RUN-42](../../reference/runbook-registry.md) to recreate MySQL users if Airflow tasks log
  `Access denied for user 'app'@...`.
- Verify `DI_EFFECT_IT_MYSQL_USER`/`DI_EFFECT_IT_MYSQL_PASSWORD` against
  `.config/env/integration/.env.integration.local`.
- Switch to `DI_EFFECT_IT_MYSQL_USER=admin` when using the default integration stack.

______________________________________________________________________

## Troubleshooting - Airflow Metadata DB

Key takeaways:

- Airflow metadata is stored in Postgres; corruption or checksum errors require a reset.
- Bring up the integration stack before Airflow to ensure the DB is ready.

Checklist:

- Stop Airflow ([RUN-28](../../reference/runbook-registry.md) `down`), remove
  `var/tools/integration/postgres`, then restart [RUN-33](../../reference/runbook-registry.md) and
  [RUN-28](../../reference/runbook-registry.md).
- Recreate Airflow users if needed (`airflow users create` runs in the compose entrypoint).

______________________________________________________________________

## Troubleshooting - Airflow DAG Serialization

Key takeaways:

- Airflow 3 keeps multiple serialized DAG versions; CLI listing can show duplicates.
- Use `airflow dags list --local` to avoid serialized duplication in listings.

Checklist:

- Use [RUN-29](../../reference/runbook-registry.md) with `airflow dags list --local` when
  inspecting DAGs.
- Clear or replace old runs with [RUN-26](../../reference/runbook-registry.md) `--replace` if the
  logical date is already used.

______________________________________________________________________

## Troubleshooting - Airflow Logical Date

Key takeaways:

- Airflow treats logical dates as UTC when no offset is provided.
- Future logical dates stay queued and will not execute.

Checklist:

- Trigger with a UTC timestamp or explicit offset (example:
  `--logical-date 2026-02-10T01:58:03+00:00`).
- Clear stuck future-dated runs with [RUN-26](../../reference/runbook-registry.md)
  `clean --states queued,running` before re-triggering.
