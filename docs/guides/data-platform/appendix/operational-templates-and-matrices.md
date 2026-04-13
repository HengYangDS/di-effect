# Data Platform - Appendix - Operational Templates and Matrices

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Index**: [Data Platform Guide](../README.md)
- **Back**: [Data Platform - Appendix](../appendix.md)
- **Reference map**: [Data Platform - Appendix](../appendix.md)

## Section Index

- [Data Map Exports and Examples](#data-map-exports-and-examples)
- [Impact Analysis Report Template](#impact-analysis-report-template)
- [Data Map Snapshot Schema (Minimal)](#data-map-snapshot-schema-minimal)
- [Data Map Health Extension (Optional)](#data-map-health-extension-optional)
- [Access Review Template (Minimal)](#access-review-template-minimal)
- [Ops Report Template (Minimal)](#ops-report-template-minimal)
- [Data Map Health Panel (Minimal)](#data-map-health-panel-minimal)
- [Integration Acceptance Checklist (Minimum)](#integration-acceptance-checklist-minimum)
- [Signal Dictionary (Minimal)](#signal-dictionary-minimal)
- [Default Thresholds (Minimal)](#default-thresholds-minimal)
- [Data-Type Quality Thresholds (Minimal)](#data-type-quality-thresholds-minimal)
- [Tier-to-Threshold Matrix (Minimal)](#tier-to-threshold-matrix-minimal)
- [Template-to-Acceptance Mapping (Minimal)](#template-to-acceptance-mapping-minimal)
- [Operational Evidence Mapping (Minimal)](#operational-evidence-mapping-minimal)
- [Canary and Rollback Template (Minimal)](#canary-and-rollback-template-minimal)
- [Source Failover Audit Payload (Minimal)](#source-failover-audit-payload-minimal)
- [CSV Params (File/Object Store)](#csv-params-fileobject-store)
- [Unified Substrate Matrix](#unified-substrate-matrix)
- [Evolution Path Matrix](#evolution-path-matrix)

______________________________________________________________________

## Data Map Exports and Examples

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide minimal, portable export formats for data map and lineage.

Key takeaways:

- Export formats are adapter-owned; the core stays unchanged.
- Data map snapshots are dataset-centric, not code-centric.
- Minimal fields are sufficient for search, ownership, and lineage.

Export formats (minimal):

| Format            | Producer        | Consumer             | Use               | Notes                         |
| ----------------- | --------------- | -------------------- | ----------------- | ----------------------------- |
| JSON snapshot     | catalog adapter | UI/search/index      | data map snapshot | portable, diff-friendly       |
| OpenLineage event | lineage adapter | OpenLineage/DataHub  | run lineage       | dataset + job + run model     |
| Catalog ingest    | catalog adapter | OpenMetadata/DataHub | metadata registry | map `catalog.*` + `schema.*`  |
| Mermaid export    | graph exporter  | doc reviews          | human review      | derived from `inputs/outputs` |

Minimum fields (dataset-centric):

| Field                    | Source                      | Purpose                |
| ------------------------ | --------------------------- | ---------------------- |
| `dataset.id`             | `catalog.name` + namespace  | stable identifier      |
| `dataset.owner`          | `catalog.owner`             | data product ownership |
| `dataset.tier`           | `catalog.tier`              | access and SLO tiering |
| `dataset.classification` | `governance.classification` | privacy controls       |
| `schema.name`            | `schema.name`               | schema identity        |
| `schema.version`         | `schema.version`            | change tracking        |
| `inputs`/`outputs`       | `inputs/outputs`            | lineage edges          |
| `release.version`        | `release.version`           | provenance             |

Example: JSON data map snapshot (minimal)

```json
{
  "snapshot_time": "2026-01-28T00:00:00Z",
  "datasets": [
    {
      "id": "ds://gold/orders_detail",
      "owner": "data-platform",
      "tier": "gold",
      "region": "cn-hk",
      "classification": "pii",
      "schema": {"name": "orders_v2", "version": "2.1.0"},
      "inputs": ["ds://raw/orders"],
      "outputs": []
    }
  ],
  "lineage": [
    {
      "from": "ds://raw/orders",
      "to": "ds://gold/orders_detail",
      "pipeline": "orders_etl",
      "step": "transform",
      "release_version": "2.1.0"
    }
  ]
}
```

Notes:

- Keep dataset ids stable across releases.
- If code integrity is needed, capture `script.hash` via the script registry/audit events; keep data
  map snapshots dataset-centric.
- Store snapshots in the audit sink for reproducible governance queries.

______________________________________________________________________

## Impact Analysis Report Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a minimal, auditable template for change impact reviews.

Key takeaways:

- Reports are metadata-driven; no script content required.
- Store reports in the audit sink for traceability.
- Use the same format across environments.

Impact report fields (minimal):

| Field                 | Type              | Purpose                         |
| --------------------- | ----------------- | ------------------------------- |
| `change_id`           | str               | unique change reference         |
| `pipeline`            | str               | pipeline name                   |
| `release.version`     | str               | release being promoted          |
| `impact_score`        | int               | blast radius score              |
| `risk_level`          | enum              | low/medium/high                 |
| `schema_change`       | bool              | schema compatibility impact     |
| `lineage_delta`       | Dict[str, object] | added/removed edges             |
| `downstream_datasets` | List[str]         | impacted datasets               |
| `approval.required`   | List[str]         | owners/roles to approve         |
| `replay.window`       | str               | replay window if needed         |
| `evidence`            | List[str]         | links to diffs, checks, reports |

Example (JSON):

```json
{
  "change_id": "chg-2026-01-28-001",
  "pipeline": "orders_etl",
  "release.version": "2.2.0",
  "impact_score": 18,
  "risk_level": "medium",
  "schema_change": true,
  "lineage_delta": {"added": ["ds://gold/orders_detail"], "removed": []},
  "downstream_datasets": ["ds://gold/orders_report"],
  "approval.required": ["role:platform"],
  "replay.window": "2026-01-01/2026-01-07",
  "evidence": ["lineage-diff-2026-01-28.json", "quality-report-2026-01-28.json"]
}
```

Automation flow (minimal):

| Input            | Source                   | Output                | Notes             |
| ---------------- | ------------------------ | --------------------- | ----------------- |
| metadata diff    | registry + pipeline      | normalized diff       | key-level changes |
| lineage snapshot | catalog + lineage export | downstream graph      | dataset-centric   |
| SLA/tier profile | `catalog.tier` + policy  | risk thresholds       | per tier rules    |
| impact rules     | governance policy        | approval requirements | roles + owners    |

Pseudo workflow:

```text
diff = load_metadata_diff(before.json, after.json)
lineage = load_lineage_snapshot(lineage.json)
score = compute_impact_score(diff, lineage, tier_profile)
report = build_impact_report(diff, lineage, score)
store(report, audit_sink)
```

Notes:

- `impact_score` thresholds align with the governance section in
  [governance-observability.md](../governance-observability.md).
- Use `release.version` plus the script registry hash (`script.hash`) in audit payloads to pin
  reproducibility.

______________________________________________________________________

## Data Map Snapshot Schema (Minimal)

> **Goal**: Provide a minimal JSON schema for data map snapshots.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DataMapSnapshot",
  "type": "object",
  "required": ["snapshot_time", "datasets", "lineage"],
  "properties": {
    "snapshot_time": {"type": "string", "format": "date-time"},
    "release_version": {"type": "string"},
    "datasets": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "owner", "tier", "schema", "inputs", "outputs"],
        "properties": {
          "id": {"type": "string"},
          "owner": {"type": "string"},
          "tier": {"type": "string"},
          "region": {"type": "string"},
          "classification": {"type": "string"},
          "schema": {
            "type": "object",
            "required": ["name", "version"],
            "properties": {
              "name": {"type": "string"},
              "version": {"type": "string"}
            }
          },
          "inputs": {"type": "array", "items": {"type": "string"}},
          "outputs": {"type": "array", "items": {"type": "string"}}
        }
      }
    },
    "lineage": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["from", "to", "pipeline", "step"],
        "properties": {
          "from": {"type": "string"},
          "to": {"type": "string"},
          "pipeline": {"type": "string"},
          "step": {"type": "string"},
          "release_version": {"type": "string"}
        }
      }
    }
  }
}
```

Notes:

- Schema is intentionally minimal; extensions add fields without breaking compatibility.

Recommended dataset fields (minimal):

- `region` (data residency, for example, `cn-hk`)
- `partition` (for example, `date+sym`)
- `sla.freshness_s` (mirrors `obs.freshness_sla_s`)
- `lifecycle.retention_days`
- `lineage.inputs`/`lineage.outputs`

Notes:

- Missing required fields in production should block promotion.
- `health.*` fields are computed and should not be manually edited.

______________________________________________________________________

## Data Map Health Extension (Optional)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide an optional health extension for hot path datasets.

Key takeaways:

- This extension lives in data map snapshots, not the policy registry.
- Use it for the latest status only; time series remain in monitoring.
- Align with the hot path SLA runbook scoring model.

Extension schema (dataset fields):

```json
{
  "health_score": {"type": "integer", "minimum": 0, "maximum": 100},
  "health_status": {"type": "string", "enum": ["green", "yellow", "red"]},
  "health_components": {
    "type": "object",
    "properties": {
      "latency": {"type": "number", "minimum": 0, "maximum": 1},
      "freshness": {"type": "number", "minimum": 0, "maximum": 1},
      "quality": {"type": "number", "minimum": 0, "maximum": 1},
      "backlog": {"type": "number", "minimum": 0, "maximum": 1},
      "coverage": {"type": "number", "minimum": 0, "maximum": 1}
    }
  },
  "hot_e2e_latency_p99_ms": {"type": "integer", "minimum": 0},
  "minute_publish_delay_p99_ms": {"type": "integer", "minimum": 0},
  "patch_backlog_rows": {"type": "integer", "minimum": 0},
  "backlog_limit_rows": {"type": "integer", "minimum": 0},
  "freshness_sla_s": {"type": "integer", "minimum": 0},
  "last_degradation_step": {"type": "string"},
  "last_backfill_window": {"type": "string"}
}
```

Notes:

- `freshness_sla_s` mirrors `obs.freshness_sla_s` for convenience in the data map UI.
- `backlog_limit_rows` should be defined in catalog config or data map settings, not metadata keys.
- For hot path guidance, see
  [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../operations.md#data-platform---operations-runbook---hot-path-sla-5s).

______________________________________________________________________

## Access Review Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a compact, repeatable access review record.

Required fields:

| Field            | Type | Notes                 |
| ---------------- | ---- | --------------------- |
| `review_id`      | str  | unique id             |
| `window.start`   | date | review start date     |
| `window.end`     | date | review end date       |
| `reviewers`      | list | owner + governance    |
| `datasets`       | list | dataset ids in scope  |
| `roles`          | list | roles reviewed        |
| `exceptions`     | list | time-bound grants     |
| `decision`       | str  | approve/modify/revoke |
| `follow_up`      | list | remediation actions   |
| `next_review_at` | date | schedule              |

Minimal record example:

```json
{
  "review_id": "access_rev_2026_01",
  "window": {"start": "2026-01-01", "end": "2026-01-31"},
  "reviewers": ["owner:team_data", "role:governance"],
  "datasets": ["ds://orders_gold", "ds://inventory_silver"],
  "roles": ["role:analyst", "role:platform"],
  "exceptions": [{"principal": "user:alice", "expires_at": "2026-02-15"}],
  "decision": "approve_with_changes",
  "follow_up": ["remove expired grants", "update owner tags"],
  "next_review_at": "2026-04-30"
}
```

Notes:

- Store review records in the audit sink.
- Keep the review scope dataset-centric; no script content required.

______________________________________________________________________

## Ops Report Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a lightweight weekly ops summary without deep detail.

Required sections:

| Section               | Content (minimal)                             |
| --------------------- | --------------------------------------------- |
| Window                | start/end dates                               |
| Run summary           | run counts, success rate, top failures        |
| Quality and freshness | `quality.pass` rate, `data.freshness.s` trend |
| PIT/CDC               | incidents, replay windows, recovery status    |
| Data map              | coverage %, gap count, index lag              |
| Releases              | promoted/rolled back versions                 |
| Cost highlights       | top 3 cost drivers by `ownership.team`        |
| Actions               | open items and owners                         |

Notes:

- Use signals and audit logs as the data source.
- Keep report access scoped by role.

______________________________________________________________________

## Data Map Health Panel (Minimal)

> **Goal**: Summarize health status in the weekly ops report.

Minimum fields:

- `health_status`, `health_score`, `hot_e2e_latency_p99_ms`, `patch_backlog_rows`

Example panel snippet (Grafana-style, illustrative):

```json
{
  "title": "Data Map Health Status",
  "type": "table",
  "targets": [
    {
      "expr": "latest_by(dataset_id, health_status, health_score, hot_e2e_latency_p99_ms, patch_backlog_rows)"
    }
  ]
}
```

Notes:

- Align thresholds with the hot path runbook.
- Use the data map snapshot as the source of truth.

### Governance KPIs (Minimal)

> **Goal**: Track platform health with a small, stable KPI set.

| KPI                   | Meaning                   | Target           |
| --------------------- | ------------------------- | ---------------- |
| `gold_sla_pass_rate`  | gold datasets meeting SLA | >= 99%           |
| `quality_gate_pass`   | quality gate pass rate    | >= 98%           |
| `replay_success_rate` | replay/patch success rate | >= 95%           |
| `cost_per_dataset`    | monthly unit cost         | decreasing trend |
| `incident_mttr`       | mean time to recover      | \<= 30 min       |

Notes:

- KPIs should be derived from audit + data map snapshots.
- Leadership views stay aggregated; ops views retain drill-down.

______________________________________________________________________

## Integration Acceptance Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a single acceptance checklist across platform integrations.

| Capability        | Minimum deliverables                               | Verification signal        |
| ----------------- | -------------------------------------------------- | -------------------------- |
| Lineage           | dataset ids + lineage emit + adapter export        | lineage graph renders      |
| Catalog/data map  | catalog ingest + ownership + schema version        | dataset searchable         |
| BI/semantic layer | curated datasets + `bi.*` metadata + access policy | dashboard connects         |
| Streaming         | checkpoint store + lag metrics + PIT fallback      | replay succeeds            |
| Feature store/ML  | feature registry + PIT training view               | leakage tests pass         |
| Data quality      | checks + thresholds + gating policy                | quality pass/fail signal   |
| API/sharing       | access control + audit events + SLA metadata       | audit log entries          |
| Source resilience | ordered candidates + failover + staleness bound    | audit event + freshness ok |

Notes:

- Keep acceptance evidence in CI artifacts and audit sinks.
- Use the same dataset ids across catalog, lineage, BI, and APIs.
- Source resilience evidence is required only when `source.candidates` is configured.

______________________________________________________________________

## Signal Dictionary (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Standardize canary and acceptance signals with minimal scope.

| Signal                  | Meaning                | Source            | Typical use             |
| ----------------------- | ---------------------- | ----------------- | ----------------------- |
| `quality.pass`          | quality gate success   | quality adapter   | promotion gate          |
| `data.freshness.s`      | freshness lag seconds  | scheduler/adapter | canary/rollback guard   |
| `data.cdc.lag_s`        | CDC lag seconds        | CDC adapter       | canary/rollback guard   |
| `pit.gap.count`         | PIT gap count          | PIT runtime       | freeze + replay trigger |
| `source.failover.count` | number of failovers    | source adapter    | resilience tracking     |
| `source.degraded`       | degraded output flag   | source adapter    | alert + audit           |
| `data.volume.rows`      | row count              | IO manager        | drift detection         |
| `lineage.coverage_pct`  | lineage coverage ratio | lineage adapter   | catalog readiness       |
| `audit.degraded`        | audit pipeline health  | audit sink        | block promotion         |

Notes:

- Signals are emitted metrics, not metadata keys.
- Thresholds live in metadata (`obs.*`, `sla.*`) and in runbooks.

______________________________________________________________________

## Default Thresholds (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a minimal default threshold map for common signals.

| Signal                  | Default threshold key            | Suggested default  | Notes                          |
| ----------------------- | -------------------------------- | ------------------ | ------------------------------ |
| `data.freshness.s`      | `obs.freshness_sla_s`            | `3600`             | 1 hour, override per tier      |
| `data.cdc.lag_s`        | `obs.freshness_sla_s`            | `3600`             | align with freshness SLA       |
| `pit.gap.count`         | runbook threshold                | `0`                | block or freeze if > 0         |
| `source.failover.count` | runbook threshold                | `0`                | alert if > 0 in prod           |
| `source.degraded`       | `source.degrade.max_staleness_s` | `86400`            | only when degradation enabled  |
| `quality.pass`          | `quality.profile`                | `standard`         | profile controls threshold set |
| `data.volume.rows`      | `obs.volume.min/max`             | `min=1000,max=1e6` | adjust per dataset             |
| `lineage.coverage_pct`  | runbook threshold                | `0.95`             | gold tier default              |

Notes:

- These defaults are intentionally conservative.
- Use `catalog.tier` to override thresholds by tier.
- Treat any `source.failover.count > 0` as warn in dev/test and page in prod for gold tier datasets.

______________________________________________________________________

## Data-Type Quality Thresholds (Minimal)

> **Goal**: Provide starting thresholds by data type.

| Data type     | Primary check           | Suggested threshold   | Failure action     |
| ------------- | ----------------------- | --------------------- | ------------------ |
| tick/snapshot | dedupe ratio            | \<= 0.5%              | block publish      |
| tick/snapshot | time order              | \<= 0.1% out-of-order | replay window      |
| minute        | gap rate                | \<= 0.2%              | patch backfill     |
| daily         | row count drift         | \<= 2%                | quarantine window  |
| fundamentals  | null ratio (key fields) | \<= 0.5%              | block publish      |
| news          | dedupe ratio            | \<= 2%                | warn or quarantine |

Notes:

- Apply via `quality.profile`; avoid ad-hoc, per-pipeline overrides.
- Tighten thresholds for gold datasets; relax only with approval.

______________________________________________________________________

## Tier-to-Threshold Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a single view from tier to signals and evidence.

| Tier   | Signal focus                  | Threshold hint                  | Evidence artifact       | Acceptance reference           |
| ------ | ----------------------------- | ------------------------------- | ----------------------- | ------------------------------ |
| Gold   | freshness + quality + lineage | `obs.freshness_sla_s` \<= 3600  | lineage export snapshot | Q: Lineage + Catalog + Quality |
| Silver | freshness + quality           | `obs.freshness_sla_s` \<= 14400 | quality report          | Q: Catalog + Quality           |
| Bronze | freshness (best-effort)       | `obs.freshness_sla_s` \<= 86400 | audit log entry         | Q: Audit                       |

Notes:

- Use [Integration Acceptance Checklist (Minimum)](#integration-acceptance-checklist-minimum) for
  acceptance evidence.
- Use [Canary and Rollback Template (Minimal)](#canary-and-rollback-template-minimal) for
  canary/rollback decisions.
- This matrix ties tier to acceptance gates; adjust per org policy.
- Template checklist mapping is in [Template-to-Acceptance Mapping
  (Minimal)](#template-to-acceptance-mapping-minimal).

______________________________________________________________________

## Template-to-Acceptance Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Map template checklist items to [Integration Acceptance Checklist
> (Minimum)](#integration-acceptance-checklist-minimum) acceptance items.

| Template checklist item                                           | Acceptance item (Integration Acceptance Checklist (Minimum)) |
| ----------------------------------------------------------------- | ------------------------------------------------------------ |
| `catalog.name` + `tier`                                           | Catalog/data map                                             |
| `schema.name/version`                                             | Catalog/data map                                             |
| `lineage.emit`                                                    | Lineage                                                      |
| `quality.profile`                                                 | Data quality                                                 |
| `obs.freshness_sla_s`                                             | Data quality + freshness                                     |
| `audit.sink`                                                      | API/sharing or Audit                                         |
| `source.candidates` + `source.failover.mode` + `source.degrade.*` | Source resilience                                            |

Notes:

- This mapping is minimal; expand per org policy.
- Use [Signal Dictionary (Minimal)](#signal-dictionary-minimal) signals as the verification
  mechanism.

______________________________________________________________________

## Operational Evidence Mapping (Minimal)

> **Goal**: Tie acceptance artifacts to [Integration Acceptance Checklist
> (Minimum)](#integration-acceptance-checklist-minimum) checks.

| Evidence artifact       | Acceptance item (Integration Acceptance Checklist (Minimum)) |
| ----------------------- | ------------------------------------------------------------ |
| `sla_metrics.csv`       | Data quality + freshness                                     |
| `quality_report.json`   | Data quality                                                 |
| `lineage_snapshot.json` | Lineage                                                      |
| `diff_report.md`        | Consistency                                                  |
| `runbook.md`            | Operations                                                   |
| `release_notes.md`      | Releases                                                     |

Notes:

- Store artifacts in the audit sink or CI evidence bucket.
- Keep dataset ids and `release.version` in filenames where possible.

______________________________________________________________________

## Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a simple, consistent release pattern for integrations.

| Field              | Description                         | Example                |
| ------------------ | ----------------------------------- | ---------------------- |
| `release.version`  | new release identifier              | `2.1.0`                |
| `canary.percent`   | % of runs to route to canary        | `10`                   |
| `canary.window`    | observation window (cycles or time) | `3 cycles`             |
| `success.signals`  | must stay green during canary       | `quality.pass=true`    |
| `rollback.trigger` | signal that triggers rollback       | `data.cdc.lag_s` > SLA |
| `rollback.target`  | previous release version            | `2.0.9`                |

Minimal record example:

```yaml
release.version: 2.1.0
canary.percent: 10
canary.window: 3 cycles
success.signals:
  - quality.pass=true
  - data.freshness.s <= obs.freshness_sla_s
rollback.trigger:
  - quality.pass=false
  - data.cdc.lag_s > obs.freshness_sla_s
rollback.target: 2.0.9
```

Notes:

- Use `release.version` for every promotion and rollback.
- Prefer `obs.freshness_sla_s` and `sla.*` thresholds for signals.
- Keep canary aligned with `obs.freshness_sla_s` and `sla.*`.
- Store canary decisions in the audit sink.

______________________________________________________________________

## Source Failover Audit Payload (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Provide a consistent audit payload for source failover and degradation.

Minimal payload:

```json
{
  "event": "source.failover",
  "run_id": "run_20260127_01",
  "dataset": "ds://raw/orders",
  "primary": "rdbms://orders",
  "fallback": "s3://raw/orders_backup",
  "mode": "auto",
  "degraded": false,
  "staleness_s": 0,
  "ownership.team": "data-platform",
  "timestamp": "2026-01-27T00:00:00Z"
}
```

Degraded payload example:

```json
{
  "event": "source.degraded",
  "run_id": "run_20260127_02",
  "dataset": "ds://raw/orders",
  "primary": "rdbms://orders",
  "fallback": null,
  "mode": "auto",
  "degraded": true,
  "staleness_s": 7200,
  "degrade.max_staleness_s": 86400,
  "ownership.team": "data-platform",
  "timestamp": "2026-01-27T01:00:00Z"
}
```

Notes:

- Always include `run_id`, dataset id, and chosen source (or `null` when degraded).
- Emit `source.failover.count` and `source.degraded` signals alongside the audit event.
- Store payloads in append-only audit sinks.
- Source resilience overview: see
  [Data Platform - Source Resilience
  Cheatsheet](../connectors.md#data-platform---source-resilience-cheatsheet).

______________________________________________________________________

## CSV Params (File/Object Store)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Make CSV read/write behavior explicit and consistent across file and object store
> connectors.

Key takeaways:

- Defaults are `csv.quoting=none` and `csv.escapechar=\\` (handles embedded commas without quoting).
- Use `source.params` / `sink.params` to override CSV behavior for file/ftp/s3/oss connectors.
- For quoted CSV sources, set `csv.quoting=minimal` and `csv.quotechar="`.

Common params:

| Key                    | Type | Default | Notes                                  |
| ---------------------- | ---- | ------- | -------------------------------------- |
| `csv.quoting`          | enum | `none`  | `none`, `minimal`, `all`, `nonnumeric` |
| `csv.escapechar`       | str  | `\\`    | Required when quoting is none          |
| `csv.delimiter`        | str  | `,`     | Single-character delimiter             |
| `csv.quotechar`        | str  | `"`     | Single-character quote marker          |
| `csv.doublequote`      | bool | `true`  | Only used when quoting is enabled      |
| `csv.skipinitialspace` | bool | `false` | Skip spaces after delimiter            |
| `csv.strict`           | bool | `false` | Reader strict mode                     |
| `csv.lineterminator`   | str  | `\\n`   | Writer line terminator                 |
| `csv.extrasaction`     | enum | `raise` | Writer behavior for extra keys         |
| `csv.restval`          | any  | `''`    | Writer fill value for missing keys     |
| `csv.fieldnames`       | list | auto    | Provide explicit field order           |

Notes:

- `csv.fieldnames` overrides header inference; when provided and rows are empty, the header is still
  emitted.
- If the source CSV uses quoting, set `csv.quoting` and `csv.quotechar` accordingly and omit
  `csv.escapechar` unless required.

______________________________________________________________________

## Unified Substrate Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Show the shared contracts across data, ML, research, BI, and AI.

Key takeaways:

- All scenarios share the same spec/plan/runtime substrate.
- Scenario-specific keys are additive (for example, `feature.*`, `bi.*`, `rag.*`).

| Contract                                         | Data platform | ML platform              | Strategy research  | BI/analytics             | AI integration        |
| ------------------------------------------------ | ------------- | ------------------------ | ------------------ | ------------------------ | --------------------- |
| Spec/Plan (PipelineSpec/StepSpec)                | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Metadata policy registry                         | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Runtime context (run_id, schedule_time, attempt) | Shared        | Shared                   | Shared             | Shared                   | Shared                |
| Dataset identity + lineage                       | Shared        | Shared (features/labels) | Shared (backtests) | Shared (semantic models) | Shared (RAG datasets) |
| Adapter parity + Result boundary                 | Shared        | Shared                   | Shared             | Shared                   | Shared                |

Notes:

- Use `feature.*` and `training.*` for ML, `universe.*`/`signal.*` for research, `bi.*` for BI, and
  `rag.*`/`prompt.*` for AI.

______________________________________________________________________

## Evolution Path Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../appendix.md)

> **Goal**: Summarize the phased evolution from data platform baseline to multi-scenario fabric.

| Phase | Focus                                                               | Anchor                                                                                                                                                          |
| ----- | ------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | Kernel stabilization (core + policy registry)                       | core docs + [ADR-034](../../../adr/accepted/adr-034-pipeline-dsl-specification.md) / [ADR-035](../../../adr/accepted/adr-035-orchestration-adapter-contract.md) |
| 2     | Data platform baseline (ingestion + PIT/CDC + deterministic export) | [README.md#data-platform---overview](../README.md#data-platform---overview) + [pit-cdc.md](../pit-cdc.md)                                                       |
| 3     | Governance hardening (lineage + catalog + audit sinks)              | [governance-observability.md](../governance-observability.md)                                                                                                   |
| 4     | Scenario expansion (ML/BI/AI/research overlays)                     | [feature-store-ml.md](../feature-store-ml.md) + [bi-consumption.md](../bi-consumption.md) + [data-apis-sharing.md](../data-apis-sharing.md)                     |
| 5     | Fabric convergence (cross-domain workflows)                         | [integration-recommendations.md](../integration-recommendations.md) + [spec-plan-runner.md](../spec-plan-runner.md)                                             |
