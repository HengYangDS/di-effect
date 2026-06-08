# Data Platform - Appendix

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Section Index

This entry point keeps stable anchors and links to focused companion pages under the same-named
section folder:

- [Contents](#contents)
- [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys)
- [Policy Validation - Metadata Lint](#policy-validation---metadata-lint)
- [Policy Compatibility Matrix](#policy-compatibility-matrix)
- [Adapter Policy Implementation](#adapter-policy-implementation)
- [Metadata Example - Full ETL](#metadata-example---full-etl)
- [Policy Enforcement Flow](#policy-enforcement-flow)
- [Adapter Policy Snippets](#adapter-policy-snippets)
- [End-to-End Metadata Threading](#end-to-end-metadata-threading)
- [Policy Conflict Resolution](#policy-conflict-resolution)
- [Policy Validation Workflow](#policy-validation-workflow)
- [Policy Compliance Checklist](#policy-compliance-checklist)
- [Canonical Examples](#canonical-examples)
- [Data Map Exports and Examples](#data-map-exports-and-examples)
- [Impact Analysis Report Template](#impact-analysis-report-template)
- [Data Map Health Extension (Optional)](#data-map-health-extension-optional)
- [Access Review Template (Minimal)](#access-review-template-minimal)
- [Ops Report Template (Minimal)](#ops-report-template-minimal)
- [Integration Acceptance Checklist (Minimum)][guide-integration-acceptance-checklist-minimum]
- [Signal Dictionary (Minimal)](#signal-dictionary-minimal)
- [Default Thresholds (Minimal)](#default-thresholds-minimal)
- [Tier-to-Threshold Matrix (Minimal)](#tier-to-threshold-matrix-minimal)
- [Template-to-Acceptance Mapping (Minimal)](#template-to-acceptance-mapping-minimal)
- [Canary and Rollback Template (Minimal)](#canary-and-rollback-template-minimal)
- [Source Failover Audit Payload (Minimal)](#source-failover-audit-payload-minimal)
- [CSV Params (File/Object Store)](#csv-params-fileobject-store)
- [Unified Substrate Matrix](#unified-substrate-matrix)
- [Evolution Path Matrix](#evolution-path-matrix)

For cross-links and navigation, use the section index above.

---

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)
- [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys)
- [Policy Validation - Metadata Lint](#policy-validation---metadata-lint)
- [Policy Compatibility Matrix](#policy-compatibility-matrix)
- [Adapter Policy Implementation](#adapter-policy-implementation)
- [Metadata Example - Full ETL](#metadata-example---full-etl)
- [Policy Enforcement Flow](#policy-enforcement-flow)
- [Adapter Policy Snippets](#adapter-policy-snippets)

**Continued**:

- [End-to-End Metadata Threading](#end-to-end-metadata-threading)
- [Policy Conflict Resolution](#policy-conflict-resolution)
- [Policy Validation Workflow](#policy-validation-workflow)
- [Policy Compliance Checklist](#policy-compliance-checklist)
- [Canonical Examples](#canonical-examples)
- [Data Map Exports and Examples](#data-map-exports-and-examples)
- [Impact Analysis Report Template](#impact-analysis-report-template)

**Continued**:

- [Data Map Snapshot Schema (Minimal)](#data-map-snapshot-schema-minimal)
- [Data Map Health Extension (Optional)](#data-map-health-extension-optional)
- [Access Review Template (Minimal)](#access-review-template-minimal)
- [Ops Report Template (Minimal)](#ops-report-template-minimal)
- [Integration Acceptance Checklist (Minimum)][guide-integration-acceptance-checklist-minimum]
- [Signal Dictionary (Minimal)](#signal-dictionary-minimal)
- [Default Thresholds (Minimal)](#default-thresholds-minimal)
- [Tier-to-Threshold Matrix (Minimal)](#tier-to-threshold-matrix-minimal)

**Continued**:

- [Template-to-Acceptance Mapping (Minimal)](#template-to-acceptance-mapping-minimal)
- [Canary and Rollback Template (Minimal)](#canary-and-rollback-template-minimal)
- [Source Failover Audit Payload (Minimal)](#source-failover-audit-payload-minimal)
- [CSV Params (File/Object Store)](#csv-params-fileobject-store)
- [Unified Substrate Matrix](#unified-substrate-matrix)
- [Evolution Path Matrix](#evolution-path-matrix)

---

## Policy DSL - Metadata Keys

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Standardize metadata keys across adapters and extensions.
>
> **SSOT**: The policy registry
> ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config])
> defines the approved metadata keys; [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys) is
> the documentation mirror. **Derived export**: Machine-readable JSON exports are optional and
> extension-owned; when present they are derived from the policy registry.

Key takeaways:

- Keys are stable, lower-case, and dot-separated.
- Unknown keys are preserved but not enforced by default.
- Registry parsing is fail-fast: wrong shapes raise TypeError; content issues raise ValueError.

---

## Naming Conventions - Events vs Metrics vs Metadata

> **Goal**: Keep names unambiguous across policies, signals, and logs.

| Type          | Prefix          | Examples                                              | Rule        |
| ------------- | --------------- | ----------------------------------------------------- | ----------- |
| Metadata key  | `domain.*`      | `quality.profile`, `audit.sink`                       | config only |
| Metric/signal | `domain.*`      | `data.cdc.lag_s`, `pit.coverage_pct`, `pit.gap.count` | runtime     |
| Audit event   | `domain.action` | `access.granted`, `lineage.emitted`                   | append-only |

Notes:

- Do not reuse metric names as metadata keys.
- Audit events must include `event`, `actor`, `resource`, `timestamp`.
- Registry format: TOML is the policy registry SSOT;
  [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys) is the documentation mirror; JSON
  exports are optional; YAML is config-only.

### Pipeline and Step Keys - Compact

Do not edit derived exports by hand. Update the policy registry
([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config])
and regenerate [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys) and optional exports.

<!-- REGISTRY:BEGIN -->

| Scope    | Key                                         | Type      | Purpose                                                                  | Example                                                                         |
| -------- | ------------------------------------------- | --------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| Pipeline | `audit.sink`                                | str       | Audit sink identifier (adapter-specific).                                | `openlineage`                                                                   |
| Pipeline | `ownership.team`                            | str       | Pipeline operational owner team.                                         | `data-platform`                                                                 |
| Pipeline | `ownership.contact`                         | str       | Operational contact (email, slack, pager, etc.).                         | `#oncall-data`                                                                  |
| Pipeline | `catalog.name`                              | str       | Catalog name.                                                            | `orders_core`                                                                   |
| Pipeline | `catalog.owner`                             | str       | Data product/catalog owner (not the pipeline ops owner).                 | `data-platform`                                                                 |
| Pipeline | `catalog.tier`                              | str       | Data tier.                                                               | `gold`                                                                          |
| Pipeline | `dataset.id`                                | str       | Canonical dataset identifier.                                            | `ds://gold/orders_detail`                                                       |
| Pipeline | `dataset.owner`                             | str       | Dataset owner (data product owner).                                      | `data-platform`                                                                 |
| Pipeline | `dataset.tier`                              | str       | Dataset tier.                                                            | `gold`                                                                          |
| Pipeline | `dataset.classification`                    | str       | Dataset classification.                                                  | `pii`                                                                           |
| Pipeline | `bi.model`                                  | str       | BI semantic model identifier.                                            | `a_share_factor_mart`                                                           |
| Pipeline | `bi.metrics`                                | list[str] | BI metric identifiers.                                                   | `['ret', 'zscore']`                                                             |
| Pipeline | `bi.workspace`                              | str       | BI workspace or domain.                                                  | `quant-research`                                                                |
| Pipeline | `lineage.emit`                              | bool      | Emit lineage events.                                                     | `true`                                                                          |
| Pipeline | `quality.profile`                           | str       | Quality profile name.                                                    | `standard`                                                                      |
| Pipeline | `run.context.required`                      | bool      | Require RunContext for PIT or multi-market runs.                         | `true`                                                                          |
| Pipeline | `trigger.type`                              | enum      | Trigger type.                                                            | `event`                                                                         |
| Pipeline | `trigger.source`                            | enum      | Trigger source.                                                          | `dataset`                                                                       |
| Pipeline | `trigger.event`                             | str       | Trigger event identifier.                                                | `ds://orders_raw`                                                               |
| Pipeline | `event.id`                                  | str       | Unique event identifier used for deterministic event run keys.           | `evt_01HYZ`                                                                     |
| Pipeline | `event.partition`                           | str       | Optional event partition value appended to deterministic event run keys. | `2026-01-02`                                                                    |
| Pipeline | `obs.freshness_sla_s`                       | int       | Freshness SLA in seconds.                                                | `7200`                                                                          |
| Pipeline | `backfill.window`                           | str       | Backfill window range (for example, 2024-01-01/2024-01-31).              | `2024-01-01/2024-01-31`                                                         |
| Pipeline | `backfill.event_window`                     | str       | Event backfill window duration (ISO-8601).                               | `PT6H`                                                                          |
| Pipeline | `backfill.max_runs`                         | int       | Maximum backfill runs.                                                   | `24`                                                                            |
| Pipeline | `backfill.dedup_key`                        | str       | Backfill deduplication key.                                              | `event_id`                                                                      |
| Pipeline | `backfill.late_policy`                      | enum      | Late data policy.                                                        | `quarantine`                                                                    |
| Pipeline | `partition.key`                             | str       | Partition key.                                                           | `ds`                                                                            |
| Pipeline | `partition.granularity`                     | enum      | Partition granularity.                                                   | `day`                                                                           |
| Pipeline | `partition.strategy`                        | enum      | Partition strategy.                                                      | `time`                                                                          |
| Pipeline | `partition.timezone`                        | str       | Partition timezone.                                                      | `UTC`                                                                           |
| Pipeline | `governance.classification`                 | str       | Data classification (for example, pii).                                  | `pii`                                                                           |
| Pipeline | `governance.legal_hold`                     | bool      | Legal hold flag to block purge/deletion.                                 | `false`                                                                         |
| Pipeline | `governance.region`                         | str       | Primary data residency region.                                           | `cn-hk`                                                                         |
| Pipeline | `access.role`                               | str       | Access role for governed datasets.                                       | `viewer`                                                                        |
| Pipeline | `access.actor`                              | str       | Access actor or persona.                                                 | `analyst`                                                                       |
| Pipeline | `access.env`                                | str       | Access environment label.                                                | `prod`                                                                          |
| Pipeline | `lifecycle.retention_days`                  | int       | Retention days.                                                          | `90`                                                                            |
| Pipeline | `lifecycle.archive_uri`                     | str       | Archive URI.                                                             | `s3://archive/orders`                                                           |
| Pipeline | `release.version`                           | str       | Release version.                                                         | `2.1.0`                                                                         |
| Pipeline | `canary.percent`                            | float     | Canary traffic share percentage (0-100).                                 | `10.0`                                                                          |
| Pipeline | `canary.window`                             | str       | Canary evaluation window (trading days or time window).                  | `2d`                                                                            |
| Pipeline | `rollback.trigger`                          | str       | Rollback trigger condition.                                              | `p99_latency_regression`                                                        |
| Pipeline | `rollback.target`                           | str       | Rollback target or version.                                              | `2.0.1`                                                                         |
| Pipeline | `workload.class`                            | enum      | Workload class for scheduling.                                           | `hot`                                                                           |
| Pipeline | `sla.max_duration_s`                        | int       | Pipeline SLA max duration in seconds.                                    | `3600`                                                                          |
| Step     | `quality.checks`                            | list[str] | Quality checks list.                                                     | `['row_count', 'schema']`                                                       |
| Step     | `quality.severity`                          | str       | Quality severity (for example, fail or warn).                            | `fail`                                                                          |
| Step     | `checkpoint.key`                            | str       | Checkpoint key.                                                          | `orders:extract`                                                                |
| Step     | `checkpoint.store.type`                     | enum      | Checkpoint store type.                                                   | `redis`                                                                         |
| Step     | `checkpoint.store.uri`                      | str       | Checkpoint store URI.                                                    | `redis://checkpoint:6379/0`                                                     |
| Step     | `checkpoint.interval`                       | int       | Checkpoint interval.                                                     | `1000`                                                                          |
| Step     | `cache.enabled`                             | bool      | Enable cache.                                                            | `true`                                                                          |
| Step     | `cache.key`                                 | str       | Cache key.                                                               | `orders:transform:2024-01-01`                                                   |
| Step     | `cache.store`                               | str       | Cache store identifier.                                                  | `redis`                                                                         |
| Step     | `cache.ttl_s`                               | int       | Cache TTL in seconds.                                                    | `3600`                                                                          |
| Step     | `source.type`                               | enum      | Source type.                                                             | `rdbms`                                                                         |
| Step     | `source.path`                               | str       | Source path.                                                             | `/data/orders.csv`                                                              |
| Step     | `source.uri`                                | str       | Source URI.                                                              | `s3://raw/orders`                                                               |
| Step     | `source.table`                              | str       | Source table.                                                            | `orders`                                                                        |
| Step     | `source.url`                                | str       | Source URL.                                                              | `https://api.example.com/orders`                                                |
| Step     | `source.format`                             | enum      | Source format.                                                           | `parquet`                                                                       |
| Step     | `source.mysql.database`                     | str       | Origin MySQL database for binlog-backed sources.                         | `market_ods`                                                                    |
| Step     | `source.mysql.table`                        | str       | Origin MySQL table or table-set descriptor for binlog-backed sources.    | `daily_bars`                                                                    |
| Step     | `source.mysql.server_id`                    | int       | Origin MySQL server identifier for binlog-backed sources.                | `11`                                                                            |
| Step     | `memmap.dtype`                              | str       | Memmap dtype (NumPy dtype string).                                       | `float32`                                                                       |
| Step     | `memmap.shape`                              | str       | Memmap shape as comma-separated dimensions.                              | `2048,128`                                                                      |
| Step     | `memmap.mode`                               | enum      | Memmap open mode.                                                        | `r`                                                                             |
| Step     | `memmap.order`                              | enum      | Memmap storage order.                                                    | `C`                                                                             |
| Step     | `memmap.offset`                             | int       | Memmap byte offset.                                                      | `0`                                                                             |
| Step     | `memmap.layout`                             | enum      | Memmap layout (single file or directory of shards).                      | `file`                                                                          |
| Step     | `memmap.manifest`                           | str       | Memmap directory manifest filename.                                      | `memmap.manifest.json`                                                          |
| Step     | `memmap.shard.rows`                         | int       | Rows per memmap shard when layout is dir.                                | `2048`                                                                          |
| Step     | `memmap.files`                              | list[str] | Memmap shard filenames for dir layout.                                   | `['part-0000.dat', 'part-0001.dat']`                                            |
| Step     | `source.params`                             | dict      | Source params.                                                           | `{'limit': 1000}`                                                               |
| Step     | `source.retry.attempts`                     | int       | API retry attempts.                                                      | `3`                                                                             |
| Step     | `source.retry.wait_s`                       | float     | Base wait (seconds) between API retries.                                 | `1.0`                                                                           |
| Step     | `source.retry.backoff`                      | float     | Retry backoff multiplier.                                                | `2.0`                                                                           |
| Step     | `source.retry.max_wait_s`                   | float     | Max wait (seconds) between API retries.                                  | `10.0`                                                                          |
| Step     | `source.retry.jitter_s`                     | float     | Jitter (seconds) added to retry sleeps.                                  | `0.2`                                                                           |
| Step     | `source.retry.on_status`                    | str       | Comma-separated HTTP status codes to retry.                              | `429,500,502,503,504`                                                           |
| Step     | `source.pk`                                 | dict      | Source primary key mapping (table -> pk field).                          | `{'customers': 'customer_id', 'orders': 'order_id'}`                            |
| Step     | `sql.dialect`                               | enum      | SQL dialect.                                                             | `postgres`                                                                      |
| Step     | `sql.mode`                                  | enum      | SQL mode.                                                                | `extract`                                                                       |
| Step     | `sql.params`                                | dict      | SQL params.                                                              | `{'ds': '2024-01-01'}`                                                          |
| Step     | `resource.uri`                              | str       | Logical resource URI (primary script reference).                         | `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1` |
| Step     | `resource.type`                             | str       | Resolved resource type.                                                  | `sql`                                                                           |
| Step     | `resource.pack`                             | str       | Resolved resource pack name.                                             | `examples`                                                                      |
| Step     | `resource.cid`                              | str       | Resolved resource content id (sha256).                                   | `sha256:...`                                                                    |
| Step     | `sink.type`                                 | enum      | Sink type.                                                               | `file`                                                                          |
| Step     | `sink.path`                                 | str       | Sink path.                                                               | `/data/orders_snapshot.parquet`                                                 |
| Step     | `sink.uri`                                  | str       | Sink URI.                                                                | `s3://curated/orders_snapshot.parquet`                                          |
| Step     | `sink.format`                               | enum      | Sink format.                                                             | `parquet`                                                                       |
| Step     | `sink.table`                                | str       | Sink table.                                                              | `orders_detail`                                                                 |
| Step     | `sink.database`                             | str       | Sink database.                                                           | `analytics.duckdb`                                                              |
| Step     | `sink.mode`                                 | enum      | Sink write mode.                                                         | `append`                                                                        |
| Step     | `sink.params`                               | dict      | Sink params.                                                             | `{'batch_size': 1000}`                                                          |
| Step     | `sink.schema`                               | str       | Sink schema hint for adapter-specific routing.                           | `zipper`                                                                        |
| Step     | `ddb.database`                              | str       | DolphinDB database.                                                      | `dfs://dwd`                                                                     |
| Step     | `ddb.target.table`                          | str       | DolphinDB target table.                                                  | `orders_detail`                                                                 |
| Step     | `ddb.params`                                | dict      | DolphinDB params.                                                        | `{'src_table': 'orders'}`                                                       |
| Step     | `ddb.table.type`                            | enum      | DolphinDB table type.                                                    | `tsdb`                                                                          |
| Step     | `ddb.table.partition`                       | dict      | DolphinDB partition spec.                                                | `{'buckets': 32, 'columns': ['symbol'], 'type': 'hash'}`                        |
| Step     | `ddb.table.options`                         | dict      | DolphinDB engine/table options.                                          | `{'compression': 'lz4', 'sort_cols': ['symbol', 'trade_date']}`                 |
| Step     | `ddb.plugin.name`                           | str       | DolphinDB plugin name (for plugin-backed tables).                        | `textdb`                                                                        |
| Step     | `obs.volume.min`                            | int       | Minimum volume.                                                          | `1000`                                                                          |
| Step     | `obs.volume.max`                            | int       | Maximum volume.                                                          | `1000000`                                                                       |
| Step     | `obs.drift.method`                          | enum      | Drift method.                                                            | `psi`                                                                           |
| Step     | `obs.drift.threshold`                       | float     | Drift threshold.                                                         | `0.2`                                                                           |
| Step     | `resource.cpu`                              | float     | CPU units.                                                               | `2.0`                                                                           |
| Step     | `resource.gpu`                              | float     | GPU units.                                                               | `1.0`                                                                           |
| Step     | `resource.memory_mb`                        | int       | Memory in MB.                                                            | `4096`                                                                          |
| Step     | `resource.queue`                            | str       | Execution queue.                                                         | `etl-heavy`                                                                     |
| Step     | `resource.concurrency`                      | int       | Concurrency limit.                                                       | `8`                                                                             |
| Step     | `schema.name`                               | str       | Schema name.                                                             | `orders_v2`                                                                     |
| Step     | `schema.version`                            | str       | Schema version.                                                          | `2.1.0`                                                                         |
| Step     | `schema.compatibility`                      | enum      | Schema compatibility.                                                    | `backward`                                                                      |
| Step     | `schema.format`                             | enum      | Schema format.                                                           | `arrow`                                                                         |
| Step     | `schema.registry`                           | str       | Schema registry.                                                         | `datahub`                                                                       |
| Step     | `governance.redact_keys`                    | list[str] | PII keys to redact.                                                      | `['ssn', 'email']`                                                              |
| Pipeline | `policy.capacity.headroom_pct`              | float     | Capacity forecast headroom percentage (0-100).                           | `20.0`                                                                          |
| Pipeline | `policy.drift.psi_threshold`                | float     | PSI drift threshold.                                                     | `0.2`                                                                           |
| Pipeline | `policy.drift.ks_threshold`                 | float     | KS drift threshold.                                                      | `0.1`                                                                           |
| Pipeline | `policy.drift.quantile_multiplier`          | float     | Quantile drift multiplier threshold.                                     | `2.0`                                                                           |
| Pipeline | `policy.drill.delta_s`                      | int       | Chaos drill latency delta in seconds.                                    | `2`                                                                             |
| Pipeline | `policy.drill.rto_s_target`                 | int       | Chaos drill RTO target in seconds.                                       | `60`                                                                            |
| Pipeline | `policy.feature.parity_diff_threshold_gold` | float     | Feature parity diff threshold for gold tier (0-100).                     | `1.0`                                                                           |
| Pipeline | `policy.feature.ttl_default`                | str       | Default feature TTL window.                                              | `30d`                                                                           |
| Pipeline | `policy.feature.window_default`             | str       | Default feature window size.                                             | `1m`                                                                            |
| Pipeline | `policy.job.retry_default`                  | int       | Default job retry count.                                                 | `2`                                                                             |
| Pipeline | `policy.job.timeout_s_default`              | int       | Default job timeout in seconds.                                          | `3600`                                                                          |
| Pipeline | `policy.kpi.target.gold_sla_pass_pct`       | float     | Gold tier SLA pass rate target (0-100).                                  | `99.0`                                                                          |
| Pipeline | `policy.kpi.target.quality_pass_pct`        | float     | Quality gate pass rate target (0-100).                                   | `98.0`                                                                          |
| Pipeline | `policy.kpi.target.replay_success_pct`      | float     | Replay success rate target (0-100).                                      | `95.0`                                                                          |
| Pipeline | `policy.kpi.target.incident_mttr`           | int       | Incident MTTR target in minutes.                                         | `30`                                                                            |
| Pipeline | `policy.metric.window.default`              | str       | Default metric aggregation window.                                       | `1m`                                                                            |
| Pipeline | `policy.metric.window.fast`                 | str       | Fast metric aggregation window.                                          | `5m`                                                                            |
| Pipeline | `policy.metric.window.hourly`               | str       | Hourly metric aggregation window.                                        | `1h`                                                                            |
| Pipeline | `policy.metric.window.daily`                | str       | Daily metric aggregation window.                                         | `1d`                                                                            |
| Pipeline | `policy.roll.days_before_expiry`            | int       | Contract roll days before expiry.                                        | `5`                                                                             |
| Pipeline | `policy.roll.volume_share_pct`              | float     | Contract roll volume share threshold (0-100).                            | `60.0`                                                                          |
| Pipeline | `policy.sla.availability_pct`               | float     | Availability SLA target percentage (0-100).                              | `99.9`                                                                          |
| Pipeline | `policy.sla.l1.budget.ingest_pct`           | float     | L1 SLA budget share for ingest/backhaul (0-100).                         | `30.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.normalize_pct`        | float     | L1 SLA budget share for normalize/dedupe (0-100).                        | `15.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.aggregate_pct`        | float     | L1 SLA budget share for aggregate/write (0-100).                         | `40.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.publish_pct`          | float     | L1 SLA budget share for publish (0-100).                                 | `15.0`                                                                          |
| Pipeline | `policy.sla.l1.baseline_s`                  | int       | L1 SLA baseline in seconds.                                              | `5`                                                                             |
| Pipeline | `policy.sla.l1.baseline_ms`                 | int       | L1 SLA baseline in milliseconds.                                         | `5000`                                                                          |
| Pipeline | `policy.sla.l2.baseline_s`                  | int       | L2 SLA baseline in seconds.                                              | `900`                                                                           |
| Pipeline | `policy.sla.l3.baseline_s`                  | int       | L3 SLA baseline in seconds.                                              | `86400`                                                                         |
| Pipeline | `policy.tier.l1.api.burst_qps`              | float     | L1 tier API burst QPS.                                                   | `400.0`                                                                         |
| Pipeline | `policy.tier.l1.api.concurrency`            | int       | L1 tier API concurrency limit.                                           | `50`                                                                            |
| Pipeline | `policy.tier.l1.api.qps`                    | float     | L1 tier API sustained QPS.                                               | `200.0`                                                                         |
| Pipeline | `policy.tier.l1.query.concurrency`          | int       | L1 tier query concurrency limit.                                         | `20`                                                                            |
| Pipeline | `policy.tier.l1.query.scan_gb`              | float     | L1 tier query max scan in GB.                                            | `2.0`                                                                           |
| Pipeline | `policy.tier.l1.query.timeout_s`            | int       | L1 tier query timeout in seconds.                                        | `5`                                                                             |
| Pipeline | `policy.tier.l2.api.burst_qps`              | float     | L2 tier API burst QPS.                                                   | `100.0`                                                                         |
| Pipeline | `policy.tier.l2.api.concurrency`            | int       | L2 tier API concurrency limit.                                           | `20`                                                                            |
| Pipeline | `policy.tier.l2.api.qps`                    | float     | L2 tier API sustained QPS.                                               | `50.0`                                                                          |
| Pipeline | `policy.tier.l2.query.concurrency`          | int       | L2 tier query concurrency limit.                                         | `10`                                                                            |
| Pipeline | `policy.tier.l2.query.scan_gb`              | float     | L2 tier query max scan in GB.                                            | `20.0`                                                                          |
| Pipeline | `policy.tier.l2.query.timeout_s`            | int       | L2 tier query timeout in seconds.                                        | `60`                                                                            |
| Pipeline | `policy.tier.external.api.burst_qps`        | float     | External tier API burst QPS.                                             | `40.0`                                                                          |
| Pipeline | `policy.tier.external.api.concurrency`      | int       | External tier API concurrency limit.                                     | `10`                                                                            |
| Pipeline | `policy.tier.external.api.qps`              | float     | External tier API sustained QPS.                                         | `20.0`                                                                          |
| Pipeline | `policy.tier.external.query.concurrency`    | int       | External tier query concurrency limit.                                   | `5`                                                                             |
| Pipeline | `policy.tier.external.query.scan_gb`        | float     | External tier query max scan in GB.                                      | `1.0`                                                                           |
| Pipeline | `policy.tier.external.query.timeout_s`      | int       | External tier query timeout in seconds.                                  | `10`                                                                            |

<!-- REGISTRY:END -->

Notes:

- `catalog.owner` is the data product/catalog owner; `ownership.team` is the pipeline operational
  owner. They may match, but they are not interchangeable.
- `bi.*` keys are consumption metadata; they do not change execution and are emitted by
  adapters/catalogs.

### Mapping and Key Rules

- **Core mappings**: `partition.*`, `quality.*`, `checkpoint.*`, `resource.*`, `schema.*`.
- **Also mapped**: `governance.*`, `audit.*`, `ownership.*`, `sla.*`, `backfill.*`, `sql.*`,
  `ddb.*`.
- **Additional mappings**: `trigger.*`, `lifecycle.*`, `cache.*`, `release.version`, `obs.*`.
  Reserved key rules:
- Keys are dot-separated and lower-case.
- Unknown keys are preserved even if ignored.
- Adapters must not mutate metadata (derive new fields instead).
- Governance profile requires `ownership.team` and `audit.sink`; `ownership.contact` is strongly
  recommended.

Key enums and constraints:

| Category          | Keys                                                                                                      | Allowed/Notes                                                                                                                                                                                                                                                                           |
| ----------------- | --------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Partition         | `partition.strategy`, `partition.granularity`                                                             | `time`/`hash`; `hour`/`day`/`week`/`month`                                                                                                                                                                                                                                              |
| Storage           | `checkpoint.store.type`, `schema.format`, `schema.compatibility`                                          | `redis`/`postgres`/`object`/`file`; `arrow`/`pandas`/`json`; `backward`/`forward`/`full`                                                                                                                                                                                                |
| Runtime           | `trigger.type`, `trigger.source`, `cache.ttl_s`, `lifecycle.retention_days`                               | `schedule`/`event`/`manual`; `dataset`/`kafka`/`http`/`custom`; ttl positive int or omitted; retention positive int                                                                                                                                                                     |
| Observability     | `obs.freshness_sla_s`, `obs.volume.min` / `obs.volume.max`, `obs.drift.method`, `obs.drift.threshold`     | SLA seconds; row bounds; `psi`/`ks` + numeric threshold                                                                                                                                                                                                                                 |
| Backfill          | `backfill.event_window`, `backfill.max_runs`, `backfill.dedup_key`, `backfill.late_policy`                | ISO-8601 duration or range; max replays; dedup field; `drop`/`reprocess`/`quarantine`                                                                                                                                                                                                   |
| SQL               | `RESOURCE_URI`, `SQL_DIALECT`, `SQL_MODE`, `SQL_PARAMS`                                                   | resource URI; `postgres`/`mysql`/`mssql`; `extract`/`execute`; params mapping                                                                                                                                                                                                           |
| DolphinDB         | `RESOURCE_URI`, `DDB_DATABASE`, `DDB_TARGET_TABLE`, `DDB_PARAMS`                                          | script URI; database path; target table; params mapping                                                                                                                                                                                                                                 |
| Source/Sink       | `source.type`, `source.format`, `source.params`, `sink.type`, `sink.format`, `sink.mode`, `sink.database` | `rdbms`/`duckdb`/`file`/`ftp`/`s3`/`oss`/`api`/`redis`/`binlog`/`kafka`/`memmap`/`dolphindb`; `csv`/`parquet`/`feather`/`json`/`jsonl`/`binlog-jsonl`; params for API/Kafka; `file`/`s3`/`oss`/`ftp`/`duckdb`/`dolphindb`/`rdbms`/`memmap`; `append`/`overwrite`/`merge`; database path |
| Source resilience | `source.candidates`, `source.failover.mode`, `source.degrade.policy`, `source.degrade.max_staleness_s`    | ordered list; `none`/`auto`/`manual`; `stop`/`last_success`; positive int                                                                                                                                                                                                               |

Notes:

- `s3` URIs cover S3-compatible object stores (including Aliyun OSS).
- `redis` store types cover Redis protocol-compatible engines (for example, Dragonfly); keep
  `checkpoint.store.type` and `cache.store` as `redis` for portability.

---

## Policy Validation - Metadata Lint

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Validate metadata keys and types without blocking evolution.

Key takeaways:

- Type/key validation is strict in CI; runtime warns and preserves unknown keys.
- Semantic rules prevent invalid combinations.

---

## Type/Key Validation and Workflow - SSOT

The policy registry is the schema SSOT for allowed keys and types (pipeline and step); Policy DSL -
Metadata Keys is the documentation mirror. Unknown keys are warnings by default and errors in strict
mode.

```text
load_policy_keys(source): parse policy registry (SSOT) or optional JSON export (derived) -> {profiles, keys}
validate_policy_metadata(meta, schema, strict): unknown key -> error only if strict; type mismatch -> error
validate_with_policy(pipeline_meta, step_meta, strict): load_policy_keys(source); run type checks + semantic checks (Semantic Validation Rules - Summary); return errors
policy_mode(env): strict+fail in ('ci'); warn and preserve in runtime
```

Notes:

- Use strict mode in CI for fast feedback; runtime warns and preserves unknown keys for
  availability.
- `validate_policy_semantics` follows
  [Semantic Validation Rules - Summary](#semantic-validation-rules---summary).
- Include semantic lint for `trigger.*` and `backfill.*` during registration.
- CI should lint the policy registry ([SSOT-11](../reference/runbook-registry.md) in
  [Runbook Registry](../reference/runbook-registry.md)).
- Verify [Policy DSL - Metadata Keys](#policy-dsl---metadata-keys) mirror alignment. Optional JSON
  export generation uses [SSOT-12](../reference/runbook-registry.md) in
  [Runbook Registry](../reference/runbook-registry.md).

### Semantic Validation Rules - Summary

Summary:

- `trigger.*`: event trigger requires `trigger.source` + `trigger.event`; non-event must not set
  `trigger.event`.
- `backfill.*`: require `backfill.window` or `backfill.event_window`; event window only for event
  triggers.
- `SQL_*`: `RESOURCE_URI` required for SQL steps; `SQL_MODE` requires `RESOURCE_URI`; allow listed
  dialects/modes.
- `DDB_*`: `RESOURCE_URI` + `DDB_TARGET_TABLE` together.
- `source.*`: required fields vary by source type; failover/degrade rules apply when
  `source.candidates` or `source.degrade.*` are set.
- `sink.*`: required fields vary by sink type; `sink.mode` restricted to allowed values.

Notes:

- Run semantic checks in CI or at pipeline registration time.
- Keep semantic lint in adapters to avoid core coupling.
- Validate `source.*` and `sink.*` completeness for connector steps.

### Semantic Validation Rules - Detail

#### `trigger.*`

- `trigger.type` in {schedule,event,manual}.
- `trigger.source` in {dataset,kafka,http,custom}.
- If `trigger.type=event`, require `trigger.event` + `trigger.source`.
- If `trigger.type!=event`, `trigger.event` must be empty.

#### `backfill.*`

- If any of `backfill.max_runs`, `backfill.dedup_key`, `backfill.late_policy` set, require
  `backfill.window` or `backfill.event_window`.
- `backfill.event_window` requires `trigger.type=event`.
- `backfill.dedup_key` requires `backfill.event_window`.
- `backfill.late_policy` in {drop,reprocess,quarantine}.
- `backfill.max_runs` must be positive.

#### `SQL_*`

- `RESOURCE_URI` required for SQL steps.
- `SQL_MODE` requires `RESOURCE_URI`.
- `SQL_DIALECT` in {postgres,mysql,mssql}.
- `SQL_MODE` in {extract,execute}.
- When `RESOURCE_URI` is a `res://` SQL URI, `SQL_DIALECT` should match the URI dialect when set.

#### `DDB_*`

- `RESOURCE_URI` and `DDB_TARGET_TABLE` required together.
- `ddb.table.type`/`ddb.table.partition`/`ddb.table.options` are optional descriptors for table
  intent.

#### `source.*`

- `source.type` in {rdbms,duckdb,file,ftp,s3,oss,api,redis,binlog,kafka,memmap,dolphindb}.

  - `rdbms` requires `RESOURCE_URI` or `source.table`.
  - `file` requires `source.path`.
  - `ftp`/`s3`/`oss` require `source.uri`.
  - `file`/`ftp`/`s3`/`oss` require `source.format`.
  - `kafka` requires `source.params` or `source.uri`.
  - `api` requires `source.url`.
  - `memmap` requires `source.path` + `memmap.dtype` + `memmap.shape`.
  - `dolphindb` requires `RESOURCE_URI` and `DDB_TARGET_TABLE`.
  - `duckdb` requires `source.table` or `RESOURCE_URI` (database via `source.params.database` or
    `source.path`).

**Continued**:

- `source.candidates` must be a list of URIs/paths compatible with `source.type`.
- `source.failover.mode` in {none,auto,manual}.
- `source.degrade.policy` in {stop,last_success}.
- If `source.degrade.policy` is set, require `source.degrade.max_staleness_s`.

#### `sink.*`

- `sink.type` in {file,s3,oss,ftp,duckdb,dolphindb,rdbms,memmap}.
- `file` requires `sink.path` and `sink.format`.
- `s3`/`oss`/`ftp` require `sink.uri` and `sink.format`.
- `duckdb`/`dolphindb`/`rdbms` require `sink.table`.
- `memmap` requires `sink.path` + `memmap.dtype` + `memmap.shape`.
- `sink.mode` in {append,overwrite,merge}.

---

## Policy Compatibility Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Show which policies are native, mapped, or external per orchestrator.

Key takeaways:

- Native support varies by orchestrator.
- External policies are enforced by adapters or services.

Legend: **Native** = built-in orchestrator support; **Mapped** = via adapter mapping; **External** =
via extension services.

---

## Orchestrator Policies

| Policy            | Airflow  | Dagster  | Prefect  | DolphinScheduler |
| ----------------- | -------- | -------- | -------- | ---------------- |
| `partition.*`     | Native   | Native   | Mapped   | Mapped           |
| `backfill.*`      | Native   | Native   | Mapped   | Mapped           |
| `trigger.*`       | Mapped   | Native   | Native   | Mapped           |
| `resource.*`      | Native   | Mapped   | Native   | Native           |
| `sla.*`           | Native   | Mapped   | Native   | Mapped           |
| `release.version` | Mapped   | Mapped   | Mapped   | Mapped           |
| `checkpoint.*`    | External | External | External | External         |

### Data Policies

Data policies are External across all orchestrators for `quality.*`, `schema.*`, `catalog.*`,
`bi.*`, `lifecycle.*`, `cache.*`, `obs.*`. Also External: `sql.*`, `ddb.*`, `source.*`, `sink.*`,
`governance.*`. `lineage.emit` is Mapped across all.

Notes:

- External policies are handled by adapters or integration services.
- Mapped policies translate to native constructs where available.

---

## Adapter Policy Implementation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Show how policy keys map to each orchestrator.

Key takeaways:

- Mappings are adapter responsibilities.
- Core semantics remain unchanged.

| Policy Key                 | Airflow                   | Dagster                   | Prefect                   | DolphinScheduler          |
| -------------------------- | ------------------------- | ------------------------- | ------------------------- | ------------------------- |
| `resource.queue`           | `pool`                    | `run_tags`                | `work_pool`               | `worker_group`            |
| `resource.concurrency`     | `pool_slots`              | `max_concurrency`         | `concurrency_limit`       | `max_running`             |
| `sla.max_duration_s`       | SLA callback              | run alerts                | task/flow alerts          | timeout rule              |
| `partition.key`            | data interval             | partition key             | parameters                | complement                |
| `partition.granularity`    | schedule                  | partition definition      | schedule                  | schedule                  |
| `backfill.window`          | catchup range             | backfill partitions       | deployment run            | complement range          |
| `backfill.event_window`    | dataset window            | partition range           | deployment run            | complement range          |
| `backfill.max_runs`        | max active runs           | max concurrency           | concurrency limit         | max running               |
| `quality.profile`          | external operator         | external check            | external task             | external task             |
| `schema.*`                 | external registry         | external registry         | external registry         | external registry         |
| `trigger.type`             | dataset trigger or sensor | sensor                    | automation                | schedule or event         |
| `trigger.event`            | dataset or sensor id      | sensor name               | automation id             | event name                |
| `cache.*`                  | external cache wrapper    | external cache wrapper    | external cache wrapper    | external cache wrapper    |
| `lifecycle.retention_days` | external retention job    | external retention job    | external retention job    | external retention job    |
| `release.version`          | tags                      | run tags                  | tags                      | labels                    |
| `obs.freshness_sla_s`      | external monitor          | external monitor          | external monitor          | external monitor          |
| `obs.volume.*`             | external monitor          | external monitor          | external monitor          | external monitor          |
| `obs.drift.*`              | external monitor          | external monitor          | external monitor          | external monitor          |
| `sql.*`                    | external SQL runner       | external SQL runner       | external SQL runner       | external SQL runner       |
| `ddb.*`                    | external DolphinDB runner | external DolphinDB runner | external DolphinDB runner | external DolphinDB runner |
| `source.*`                 | external connector        | external connector        | external connector        | external connector        |
| `sink.*`                   | external connector        | external connector        | external connector        | external connector        |

Notes:

- Mappings are adapter responsibilities; core remains unchanged.
- External policies can be implemented via separate tasks or hooks.
- `backfill.dedup_key` and `backfill.late_policy` are enforced in adapter logic.

---

## Metadata Example - Full ETL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Provide a complete metadata example for enterprise ETL.

Note: Canonical PipelineSpec and AdapterContext templates live in Canonical Examples; this appendix
is an extended metadata example.

Key takeaways:

- One metadata set works across adapters.
- Fields cover governance, quality, and runtime policy.

```python
from typing import Dict, List, Any

from di_effect_data.pipeline.dsl.steps import pipeline, step
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source


class AppConfig:
    pass


Rows = List[Dict[str, object]]

pipeline_meta = {
    "audit.sink": "openlineage",
    "ownership.team": "data-platform",
}

step_meta = {
    "resource.cpu": 2,
    "resource.memory_mb": 4096,
}


@step(metadata=step_meta)
def extract(configuration: AppConfig) -> Rows:
    _ = configuration
    return [{"order_id": 1, "amount": 10.0}]


etl = (
    pipeline("orders_etl", metadata=pipeline_meta)
    .steps(extract)
    .schedule("0 2 * * *")
    .build()
)
compiled = compile_orchestration_source(etl, None)
dag_payload: Any = AirflowAdapter(export_format="dict").export(compiled)
```

Notes:

- The same metadata works across adapters.
- Adapters map fields into native constructs or external services.
- DolphinDB fields can live in the same step metadata or a separate `ddb_step_meta`.

---

## Policy Enforcement Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Show where quality, schema, and governance checks run.

Key takeaways:

- Governance runs before execution.
- Quality runs after execution by default.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Build["Build Phase"]
 direction LR
 P1["Validate Metadata"]
 P2["Attach Policies"]
 end
 subgraph Run["Run Phase"]
 direction LR
 R1["Resolve Deps"]
 R2["Apply Governance"]
 R3["Run Step"]
 R4["Run Quality Checks"]
 R5["Emit Lineage"]
 end

 P1 --> P2 --> R1 --> R2 --> R3 --> R4 --> R5

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 class P1,P2,R1,R2,R3,R4,R5 step
```

Notes:

- Governance runs before step execution to avoid PII exposure.
- Quality checks may run after execution and write audit artifacts.

---

## Adapter Policy Snippets

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Demonstrate how adapters apply metadata keys.

Key takeaways:

- Examples are illustrative, not exhaustive.
- Mapping logic stays in adapter packages.

Examples:

- Airflow maps `resource.queue`/`resource.concurrency` to `task.pool`/`task.pool_slots`.
- Prefect maps `sla.max_duration_s` to `task.timeout_seconds`.
- Dagster maps `partition.key`/`partition.granularity` to
  `job.tags['partition'] = f'{key}:{granularity}'`.

Notes:

- The mapping logic belongs in adapter packages.
- Keep core and PipelineSpec immutable.

---

## End-to-End Metadata Threading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Show how metadata is passed from DSL to adapters.

Key takeaways:

- Metadata is defined in DSL and preserved in export.
- Adapters map policies during build, not in core.

```python
from typing import Dict, List, Any

from di_effect_data.pipeline.dsl.steps import pipeline, step
from di_effect_orchestration.platforms.airflow import AirflowAdapter
from di_effect_orchestration.runtime.compilation import compile_orchestration_source


class AppConfig:
    pass


Rows = List[Dict[str, object]]

pipeline_meta = {
    "audit.sink": "openlineage",
    "ownership.team": "data-platform",
}

step_meta = {
    "resource.cpu": 2,
    "resource.memory_mb": 4096,
}


@step(metadata=step_meta)
def extract(configuration: AppConfig) -> Rows:
    _ = configuration
    return [{"order_id": 1, "amount": 10.0}]


etl = (
    pipeline("orders_etl", metadata=pipeline_meta)
    .steps(extract)
    .schedule("0 2 * * *")
    .build()
)
compiled = compile_orchestration_source(etl, None)
dag_payload: Any = AirflowAdapter(export_format="dict").export(compiled)
```

Notes:

- `pipeline_meta` and `step_meta` follow Metadata Example - Full ETL.
- Adapters map policies during build or export.

---

## Policy Conflict Resolution

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Define deterministic precedence when policies collide.

Key takeaways:

- Step metadata overrides pipeline metadata.
- Conflicts are surfaced as warnings or errors.

Canonical example (precedence + conflict):

```yaml
pipeline_meta:
  resource.concurrency: 8
  sla.max_duration_s: 3600
  trigger.type: event
  trigger.event: ds://orders_raw
step_meta:
  resource.concurrency: 2
  sla.max_duration_s: 900
```

Effective result:

- `resource.concurrency` -> 2 (lower bound)
- `sla.max_duration_s` -> 900 (lower bound)
- `trigger.*` -> inherited from pipeline (step omitted)
- No deep-merge of complex values; key-level replacement only

Precedence:

- Step metadata overrides pipeline metadata for the same key.
- Adapter defaults apply only when metadata is missing.
- Runtime overrides are explicit and should be logged.

| Conflict                                      | Resolution                                    |
| --------------------------------------------- | --------------------------------------------- |
| `resource.concurrency` vs pool limit          | Take lower value                              |
| `sla.max_duration_s` vs task timeout          | Take lower value                              |
| `quality.severity` vs pipeline profile        | Step severity wins                            |
| `partition.granularity` vs schedule           | Schedule must match or fail fast              |
| `schedule` vs `trigger.type=event`            | Fail fast; remove schedule or change trigger  |
| `backfill.window` vs `backfill.event_window`  | Prefer event window when `trigger.type=event` |
| `backfill.max_runs` vs `resource.concurrency` | Take lower value                              |

Notes:

- Conflicts should be visible in validation errors or warnings.
- Prefer fail-fast in CI and warn in runtime.
- Schedule granularity inference uses `croniter` when available (baseline 2020-01-01 UTC), with a
  heuristic fallback when it is not installed.

---

## Policy Validation Workflow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

See Type/Key Validation and Workflow - SSOT for the combined type/key + semantic validation flow and
`policy_mode` example.

---

## Policy Compliance Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Provide a minimal production readiness checklist.

Key takeaways:

- Governance, quality, and lineage are mandatory for prod.
- Runtime policies must be explicit.

Checklist:

- Metadata keys pass CI validation.
- `quality.profile` is set for all pipelines; `trigger.*` is set for event-driven pipelines.
- `schema.*` is set for external datasets; `sql.*`/`ddb.*` are set for DB-native steps.
- `checkpoint.*` is set for streaming/long-running runs; `backfill.*` is set for replay.
- `resource.*` + `sla.*` are set for critical workloads.
- `obs.*` is set for tier-1 datasets.
- `source.*` + `sink.*` are set for external IO; `governance.*` is set when PII is processed.

---

## Canonical Examples

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](appendix.md)

> **Goal**: Provide a single-source set of DSL and adapter examples.

Reader guide: Use these as the canonical reference for contract examples; other snippets are
illustrative only.

---

## PipelineSpec + StepSpec - Minimal

```python
from typing import Dict, List

from di_effect_data.pipeline.dsl.steps import pipeline, step


class Config:
    def __init__(self, source: str = "orders.csv") -> None:
        self.source = source


Rows = List[Dict[str, object]]


@step(metadata={"resource.concurrency": 2})
def extract(configuration: Config) -> Rows:
    return [{"order_id": 1, "source": configuration.source}]


etl = (
    pipeline("orders_etl", metadata={"resource.concurrency": 8})
    .steps(extract)
    .schedule("0 2 * * *")
)
```

### AdapterContext - Minimal

```python
from di_effect_data.runtime.context import AdapterContext

ctx = AdapterContext(
    run_id="run-2026-01-27T00:00:00Z",
    task_id="extract",
    schedule_time="2026-01-27T00:00:00Z",
    attempt=1,
    upstream_tasks=("seed",),
)
```

### Export Artifact - Minimal Shape

```python
export = {
    "pipeline": "orders_etl",
    "steps": ["extract"],
    "edges": [],
    "metadata": {"resource.concurrency": 8},
}
```

Notes:

- Precedence and conflict examples live in Policy Conflict Resolution.
- Runtime context normalization rules live in the Adapter contract (ADR-035).

---

## Data Map Exports and Examples

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-data-map-exports-and-examples].

---

## Impact Analysis Report Template

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-impact-analysis-report-template].

---

## Data Map Snapshot Schema (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-data-map-snapshot-schema-minimal].

---

## Data Map Health Extension (Optional)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-data-map-health-extension-optional].

---

## Access Review Template (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-access-review-template-minimal].

---

## Ops Report Template (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-ops-report-template-minimal].

---

## Data Map Health Panel (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-data-map-health-panel-minimal].

---

## Integration Acceptance Checklist (Minimum)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-integration-acceptance-checklist-minimum].

---

## Signal Dictionary (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-signal-dictionary-minimal].

---

## Default Thresholds (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-default-thresholds-minimal].

---

## Data-Type Quality Thresholds (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-data-type-quality-thresholds-minimal].

---

## Tier-to-Threshold Matrix (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-tier-to-threshold-matrix-minimal].

---

## Template-to-Acceptance Mapping (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-template-to-acceptance-mapping-minimal].

---

## Operational Evidence Mapping (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-operational-evidence-mapping-minimal].

---

## Canary and Rollback Template (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-canary-and-rollback-template-minimal].

---

## Source Failover Audit Payload (Minimal)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-source-failover-audit-payload-minimal].

---

## CSV Params (File/Object Store)

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-csv-params-fileobject-store].

---

## Unified Substrate Matrix

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-unified-substrate-matrix].

---

## Evolution Path Matrix

Complete section:
[Data Platform - Appendix - Operational Templates and
Matrices][guide-operational-templates-and-matrices-evolution-path-matrix].

[guide-integration-acceptance-checklist-minimum]: #integration-acceptance-checklist-minimum
[guide-operational-templates-and-matrices-access-review-template-minimal]: #access-review-template-minimal
[guide-operational-templates-and-matrices-canary-and-rollback-template-minimal]: #canary-and-rollback-template-minimal
[guide-operational-templates-and-matrices-csv-params-fileobject-store]: #csv-params-fileobject-store
[guide-operational-templates-and-matrices-data-map-exports-and-examples]: #data-map-exports-and-examples
[guide-operational-templates-and-matrices-data-map-health-extension-optional]: #data-map-health-extension-optional
[guide-operational-templates-and-matrices-data-map-health-panel-minimal]: #data-map-health-panel-minimal
[guide-operational-templates-and-matrices-data-map-snapshot-schema-minimal]: #data-map-snapshot-schema-minimal
[guide-operational-templates-and-matrices-data-type-quality-thresholds-minimal]: #data-type-quality-thresholds-minimal
[guide-operational-templates-and-matrices-default-thresholds-minimal]: #default-thresholds-minimal
[guide-operational-templates-and-matrices-evolution-path-matrix]: #evolution-path-matrix
[guide-operational-templates-and-matrices-impact-analysis-report-template]: #impact-analysis-report-template
[guide-operational-templates-and-matrices-integration-acceptance-checklist-minimum]: #integration-acceptance-checklist-minimum
[guide-operational-templates-and-matrices-operational-evidence-mapping-minimal]: #operational-evidence-mapping-minimal
[guide-operational-templates-and-matrices-ops-report-template-minimal]: #ops-report-template-minimal
[guide-operational-templates-and-matrices-signal-dictionary-minimal]: #signal-dictionary-minimal
[guide-operational-templates-and-matrices-source-failover-audit-payload-minimal]: #source-failover-audit-payload-minimal
[guide-operational-templates-and-matrices-template-to-acceptance-mapping-minimal]: #template-to-acceptance-mapping-minimal
[guide-operational-templates-and-matrices-tier-to-threshold-matrix-minimal]: #tier-to-threshold-matrix-minimal
[guide-operational-templates-and-matrices-unified-substrate-matrix]: #unified-substrate-matrix
[registry-policy-registry-config]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
