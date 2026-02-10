# 09 Observability and Contracts

## 9.1 SLA/SLI Metrics and Dashboards

Metric list:

| Metric | Collection point | Window | Meaning |
| --- | --- | --- | --- |
| e2e_latency_ms_p99 | publish | 5m | L1 end-to-end |
| freshness_s | data map | 5m | freshness |
| quality_pass | gate | 1h | quality gate |
| patch_backlog_rows | patch | 5m | patch backlog |
| pit_gap_count | audit | 1d | PIT gaps |

Dashboard partitions:

- L1 hot path: latency/freshness/patch.
- L2/L3: quality/cost/usage.
- Tenant view: QPS/cost/over-limit counts.

Notes:

- Metrics use unified naming across systems.
- Dashboards are read-only; edits require approval.
- Alert thresholds align with the baselines in 6.7 and runbook rules.

## 9.2 Schema Registry and Contract Validation

Flow:

1. Submit `schema.json` and contract change notes.
2. Auto-check backward/forward compatibility.
3. Generate `schema.version` and register.
4. Pre-release contract diff and sample query checks.

Contract example (JSON):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.1.0"},
  "fields": ["ts", "sym", "open", "high", "low", "close", "volume"],
  "compatibility": "backward"
}
```

Notes:

- Incompatible changes must bump `schema.version` major.
- Contract validation failure blocks release.

## 9.3 Data Map Sync and Lineage Updates

Triggers:

- Dataset release refreshes data map.
- Replay/revise tasks update lineage.
- Access changes refresh scope.

Sync cadence:

| Type | Frequency | Notes |
| --- | --- | --- |
| metadata | real-time/near-real-time | event-driven |
| lineage | daily | backfill-friendly |
| health | 5m | monitoring-driven |

Notes:

- Data map updates keep version history.
- Lineage changes reference `event_id`.

## 9.4 Fault Injection and Chaos Drills

Goal: verify HA, replay, degradation, and recovery in controlled conditions.

Scenarios (examples):

| Scenario | Impact | Acceptance |
| --- | --- | --- |
| compute node down | query jitter | RTO <= 60s |
| stream disconnect | L1 latency rise | auto reconnect + patch |
| DFS disk full | write failures | alert + fast expansion |
| network jitter | watermark delay | stable degraded output |
| schema mismatch | publish failure | gate blocks |

Drill record (JSON):

```json
{
  "drill_id": "chaos_20260210_001",
  "scenario": "stream_disconnect",
  "start_ts": "2026-02-10T10:00:00Z",
  "end_ts": "2026-02-10T10:12:00Z",
  "impact": "e2e_latency_p99 +1.8s",
  "rto_s": 55,
  "result": "pass",
  "notes": "auto_reconnect ok, patch backlog cleared"
}
```

Notes:

- Cover both peak and off-peak windows.
- Drill results go into runbooks and audit stores.

## 9.5 Data Service Caching and Nearline Compute

Goal: offload hot queries from realtime paths.

Cache layers:

- L1 hot cache: in-memory tables or local compute.
- L2 nearline cache: materialized views or pre-aggregates.
- L3 cold cache: parquet/object storage.

Cache strategy (example):

| Dataset | cache_ttl_s | cache_key | Invalidation |
| --- | --- | --- | --- |
| minute_rt | 60 | date+sym | periodic refresh |
| snapshot_rt | 5 | sym | write-triggered |
| factor_daily | 3600 | date+sym | batch refresh |

Notes:

- Cache policy belongs in data product contracts.
- Cache hit rate and SLA feed KPIs.

## 9.6 Security Baseline and Audit Automation

Security baseline:

- SSO + MFA enforced.
- least privilege with role tiers.
- TLS and encrypted storage.
- key rotation and cert expiry alerts.

Audit automation:

- Daily export of `access_grant/access_revoke` summaries.
- High-privilege changes require secondary approval.
- External exports must log `export_event`.

Checklist:

| Check | Cadence | Action |
| --- | --- | --- |
| privileged role changes | daily | approval review |
| stale permissions | weekly | auto revoke |
| external exports | daily | audit archive |

Notes:

- Security baseline maps to `governance.classification`.
- Audit scripts integrate with orchestration and gates.

## 9.7 Anomaly Detection and Self-Healing

Goal: reduce MTTR through automation.

Signals:

- `e2e_latency_ms_p99`, `backlog_rows`, `write_error_rate`.
- `quality_pass`, `pit_gap_count`, `sub_error_rate`.

Self-healing actions (example):

| Trigger | Action | Guard |
| --- | --- | --- |
| backlog spike | pause publish + patch | audit event |
| subscription drop | auto reconnect | max retries 3 |
| write failures | switch node | alert within 5 min |

Notes:

- All actions generate `incident_log` events.
- Failed self-healing escalates to on-call.
