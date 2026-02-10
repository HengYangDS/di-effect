# 08 ML and Research Governance

## 8.1 Feature Store and Model Monitoring Loop

Goal: maintain online/offline feature consistency and model stability.

Feature metadata:

| Field | Meaning | Example |
| --- | --- | --- |
| feature_id | feature id | feat_vwap_1m |
| expr | expression | vwap(price, size) |
| window | window | 1m |
| owner | owner | team:alpha |
| version | version | 2.1.0 |
| ttl | online retention | 30d |
| inputs | upstream deps | ds://market/tick_rt |

Monitoring dimensions:

- online/offline parity.
- training/serving skew.
- label delay.

Drift thresholds (example):

| Metric | Threshold | Action |
| --- | --- | --- |
| PSI | > 0.2 | alert |
| KS | > 0.1 | replay comparison |
| parity_diff | > 1% | block publish |

Notes:

- Feature version binds to `schema.version` for reproducibility.
- Online backfills must record `feature_run_id`.

## 8.2 Backtest Traceability and Experiment Management

Goal: make research results reproducible, auditable, and rollback-safe.

Experiment metadata:

| Field | Meaning | Example |
| --- | --- | --- |
| experiment_id | experiment id | exp_20260210_001 |
| dataset_version | data version | minute_rt_v1@1.0.0 |
| feature_version | feature set | feat_set_v3 |
| code_commit | code version | git:abcd123 |
| as_of_time | backtest anchor | 2026-02-10 20:00 |
| result_uri | result location | oss://exp/exp_001 |

Deliverables:

- `metrics.json` (returns/drawdown/win rate).
- `positions.parquet`.
- `signals.parquet`.
- `data_lineage.json`.

Notes:

- Bind results to `schema.version` and `as_of_time`.
- High-impact strategies require reproducible experiments.

## 8.3 Cross-Market Calendars and Contract Rolls

Goal: unify trading days and continuous contract semantics.

Suggested tables:

- `calendar`(trade_date, exch, tz, session_start, session_end).
- `contract_roll`(underlying, roll_date, front, next, rule).

Roll rules (example):

| Asset | Rule | Notes |
| --- | --- | --- |
| IF | roll N days before expiry | N=5 |
| CU | volume-based switch | volume share > 60% |
| FX | no roll | continuous quotes |

Notes:

- `roll_date` follows `calendar`.
- Continuous contracts retain original contract fields for traceability.

## 8.4 Event-Driven Governance Orchestration

Goal: automate governance actions with events.

Event types:

- `quality_fail`, `sla_breach`, `schema_change`, `backfill_done`.
- `access_grant`, `access_revoke`, `data_export`.

Rule examples:

| Event | Condition | Action |
| --- | --- | --- |
| quality_fail | Gold dataset | block publish + notify |
| sla_breach | P0 | degrade + replay |
| schema_change | major | freeze publish + rollback |

Action template (JSON):

```json
{
  "event_type": "quality_fail",
  "dataset_id": "ds://market/minute_rt",
  "action": ["block_publish", "notify:oncall", "start_backfill"],
  "runbook_id": "rbk_l1_hotpath_001",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Rules must align with gates, runbooks, and SLA definitions.
- Automated actions require audit trails and rollback paths.

## 8.5 Tenant Onboarding and Access Provisioning

Process:

1. Register tenant: `tenant_id`, `cost_center`, `owner`.
2. Request datasets with use cases.
3. Approve roles and field-level policies.
4. Validate access with sample queries and SLA checks.
5. Log compliance events.

Required materials:

- `access_request.md` (purpose, scope, duration).
- `role_matrix.csv` (roles and fields).
- `approval_record.json` (approval chain).

Notes:

- Requests and approvals must be traceable.
- Access unused for 90 days is auto-revoked.
