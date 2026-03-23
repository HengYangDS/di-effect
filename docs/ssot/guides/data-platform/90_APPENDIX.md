# Data Platform - Appendix

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](00_INTRO/02_OVERVIEW.md)

---

## Section Index

This document is split into focused sections:

- [Contents](90_APPENDIX/01_CONTENTS.md)
- [Policy DSL - Metadata Keys](90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)
- [Policy Validation - Metadata Lint](90_APPENDIX/03_POLICY_VALIDATION_METADATA_LINT.md)
- [Policy Compatibility Matrix](90_APPENDIX/04_POLICY_COMPATIBILITY_MATRIX.md)
- [Adapter Policy Implementation](90_APPENDIX/05_ADAPTER_POLICY_IMPLEMENTATION.md)
- [Metadata Example - Full ETL](90_APPENDIX/06_METADATA_EXAMPLE_FULL_ETL.md)
- [Policy Enforcement Flow](90_APPENDIX/07_POLICY_ENFORCEMENT_FLOW.md)
- [Adapter Policy Snippets](90_APPENDIX/08_ADAPTER_POLICY_SNIPPETS.md)
- [End-to-End Metadata Threading](90_APPENDIX/09_END_TO_END_METADATA_THREADING.md)
- [Policy Conflict Resolution](90_APPENDIX/10_POLICY_CONFLICT_RESOLUTION.md)
- [Policy Validation Workflow](90_APPENDIX/11_POLICY_VALIDATION_WORKFLOW.md)
- [Policy Compliance Checklist](90_APPENDIX/12_POLICY_COMPLIANCE_CHECKLIST.md)
- [Canonical Examples](90_APPENDIX/13_CANONICAL_EXAMPLES.md)
- [Data Map Exports and Examples](90_APPENDIX/14_DATA_MAP_EXPORTS_AND_EXAMPLES.md)
- [Impact Analysis Report Template](90_APPENDIX/15_IMPACT_ANALYSIS_REPORT_TEMPLATE.md)
- [Data Map Health Extension (Optional)](90_APPENDIX/16_DATA_MAP_HEALTH_EXTENSION_OPTIONAL.md)
- [Access Review Template (Minimal)](90_APPENDIX/17_ACCESS_REVIEW_TEMPLATE_MINIMAL.md)
- [Ops Report Template (Minimal)](90_APPENDIX/18_OPS_REPORT_TEMPLATE_MINIMAL.md)
- [Integration Acceptance Checklist
  (Minimum)](90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)
- [Signal Dictionary (Minimal)](90_APPENDIX/20_SIGNAL_DICTIONARY_MINIMAL.md)
- [Default Thresholds (Minimal)](90_APPENDIX/21_DEFAULT_THRESHOLDS_MINIMAL.md)
- [Tier-to-Threshold Matrix (Minimal)](90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)
- [Template-to-Acceptance Mapping
  (Minimal)](90_APPENDIX/23_TEMPLATE_TO_ACCEPTANCE_MAPPING_MINIMAL.md)
- [Canary and Rollback Template (Minimal)](90_APPENDIX/24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)
- [Source Failover Audit Payload (Minimal)](90_APPENDIX/25_SOURCE_FAILOVER_AUDIT_PAYLOAD_MINIMAL.md)
- [CSV Params (File/Object Store)](90_APPENDIX/26_CSV_PARAMS_FILE_OBJECT_STORE.md)
- [Unified Substrate Matrix](90_APPENDIX/27_UNIFIED_SUBSTRATE_MATRIX.md)
- [Evolution Path Matrix](90_APPENDIX/28_EVOLUTION_PATH_MATRIX.md)

For cross-links and navigation, use the section index above.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

- [Policy DSL - Metadata Keys](02_POLICY_DSL_METADATA_KEYS.md)

- [Policy Validation - Metadata Lint](03_POLICY_VALIDATION_METADATA_LINT.md)

- [Policy Compatibility Matrix](04_POLICY_COMPATIBILITY_MATRIX.md)

- [Adapter Policy Implementation](05_ADAPTER_POLICY_IMPLEMENTATION.md)

- [Metadata Example - Full ETL](06_METADATA_EXAMPLE_FULL_ETL.md)

- [Policy Enforcement Flow](07_POLICY_ENFORCEMENT_FLOW.md)

- [Adapter Policy Snippets](08_ADAPTER_POLICY_SNIPPETS.md)

**Continued**:

- [End-to-End Metadata Threading](09_END_TO_END_METADATA_THREADING.md)
- [Policy Conflict Resolution](10_POLICY_CONFLICT_RESOLUTION.md)
- [Policy Validation Workflow](11_POLICY_VALIDATION_WORKFLOW.md)
- [Policy Compliance Checklist](12_POLICY_COMPLIANCE_CHECKLIST.md)
- [Canonical Examples](13_CANONICAL_EXAMPLES.md)
- [Data Map Exports and Examples](14_DATA_MAP_EXPORTS_AND_EXAMPLES.md)
- [Impact Analysis Report Template](15_IMPACT_ANALYSIS_REPORT_TEMPLATE.md)

**Continued**:

- [Data Map Snapshot Schema
  (Minimal)](15_IMPACT_ANALYSIS_REPORT_TEMPLATE.md#data-map-snapshot-schema-minimal)
- [Data Map Health Extension (Optional)](16_DATA_MAP_HEALTH_EXTENSION_OPTIONAL.md)
- [Access Review Template (Minimal)](17_ACCESS_REVIEW_TEMPLATE_MINIMAL.md)
- [Ops Report Template (Minimal)](18_OPS_REPORT_TEMPLATE_MINIMAL.md)
- [Integration Acceptance Checklist (Minimum)](19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)
- [Signal Dictionary (Minimal)](20_SIGNAL_DICTIONARY_MINIMAL.md)
- [Default Thresholds (Minimal)](21_DEFAULT_THRESHOLDS_MINIMAL.md)
- [Tier-to-Threshold Matrix (Minimal)](22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)

**Continued**:

- [Template-to-Acceptance Mapping (Minimal)](23_TEMPLATE_TO_ACCEPTANCE_MAPPING_MINIMAL.md)
- [Canary and Rollback Template (Minimal)](24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)
- [Source Failover Audit Payload (Minimal)](25_SOURCE_FAILOVER_AUDIT_PAYLOAD_MINIMAL.md)
- [CSV Params (File/Object Store)](26_CSV_PARAMS_FILE_OBJECT_STORE.md)
- [Unified Substrate Matrix](27_UNIFIED_SUBSTRATE_MATRIX.md)
- [Evolution Path Matrix](28_EVOLUTION_PATH_MATRIX.md)

## Policy DSL - Metadata Keys

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Standardize metadata keys across adapters and extensions.
>
> **SSOT**: The policy registry (`di_effect_data/pkgdata/policy/registry.toml`) defines the approved
> metadata keys; Policy DSL - Metadata Keys is the documentation mirror. **Derived export**:
> Machine-readable JSON exports are optional and extension-owned; when present they are derived from
> the policy registry.

Key takeaways:

- Keys are stable, lower-case, and dot-separated.
- Unknown keys are preserved but not enforced by default.
- Registry parsing is fail-fast: wrong shapes raise TypeError; content issues raise ValueError.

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
- Registry format: TOML is the policy registry SSOT; Policy DSL - Metadata Keys is the
  documentation mirror; JSON exports are optional; YAML is config-only.

### Pipeline and Step Keys - Compact

Do not edit derived exports by hand. Update the policy registry
(`di_effect_data/pkgdata/policy/registry.toml`) and regenerate Policy DSL - Metadata Keys and optional
exports.

<!-- REGISTRY:BEGIN -->

| Scope    | Key                                         | Type      | Purpose                                                     | Example                                                                         |
| -------- | ------------------------------------------- | --------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Pipeline | `audit.sink`                                | str       | Audit sink identifier (adapter-specific).                   | `openlineage`                                                                   |
| Pipeline | `ownership.team`                            | str       | Pipeline operational owner team.                            | `data-platform`                                                                 |
| Pipeline | `ownership.contact`                         | str       | Operational contact (email, slack, pager, etc.).            | `#oncall-data`                                                                  |
| Pipeline | `catalog.name`                              | str       | Catalog name.                                               | `orders_core`                                                                   |
| Pipeline | `catalog.owner`                             | str       | Data product/catalog owner (not the pipeline ops owner).    | `data-platform`                                                                 |
| Pipeline | `catalog.tier`                              | str       | Data tier.                                                  | `gold`                                                                          |
| Pipeline | `dataset.id`                                | str       | Canonical dataset identifier.                               | `ds://gold/orders_detail`                                                       |
| Pipeline | `dataset.owner`                             | str       | Dataset owner (data product owner).                         | `data-platform`                                                                 |
| Pipeline | `dataset.tier`                              | str       | Dataset tier.                                               | `gold`                                                                          |
| Pipeline | `dataset.classification`                    | str       | Dataset classification.                                     | `pii`                                                                           |
| Pipeline | `bi.model`                                  | str       | BI semantic model identifier.                               | `a_share_factor_mart`                                                           |
| Pipeline | `bi.metrics`                                | list[str] | BI metric identifiers.                                      | `['ret', 'zscore']`                                                             |
| Pipeline | `bi.workspace`                              | str       | BI workspace or domain.                                     | `quant-research`                                                                |
| Pipeline | `lineage.emit`                              | bool      | Emit lineage events.                                        | `true`                                                                          |
| Pipeline | `quality.profile`                           | str       | Quality profile name.                                       | `standard`                                                                      |
| Pipeline | `run.context.required`                      | bool      | Require RunContext for PIT or multi-market runs.            | `true`                                                                          |
| Pipeline | `trigger.type`                              | enum      | Trigger type.                                               | `event`                                                                         |
| Pipeline | `trigger.source`                            | enum      | Trigger source.                                             | `dataset`                                                                       |
| Pipeline | `trigger.event`                             | str       | Trigger event identifier.                                   | `ds://orders_raw`                                                               |
| Pipeline | `obs.freshness_sla_s`                       | int       | Freshness SLA in seconds.                                   | `7200`                                                                          |
| Pipeline | `backfill.window`                           | str       | Backfill window range (for example, 2024-01-01/2024-01-31). | `2024-01-01/2024-01-31`                                                         |
| Pipeline | `backfill.event_window`                     | str       | Event backfill window duration (ISO-8601).                  | `PT6H`                                                                          |
| Pipeline | `backfill.max_runs`                         | int       | Maximum backfill runs.                                      | `24`                                                                            |
| Pipeline | `backfill.dedup_key`                        | str       | Backfill deduplication key.                                 | `event_id`                                                                      |
| Pipeline | `backfill.late_policy`                      | enum      | Late data policy.                                           | `quarantine`                                                                    |
| Pipeline | `partition.key`                             | str       | Partition key.                                              | `ds`                                                                            |
| Pipeline | `partition.granularity`                     | enum      | Partition granularity.                                      | `day`                                                                           |
| Pipeline | `partition.strategy`                        | enum      | Partition strategy.                                         | `time`                                                                          |
| Pipeline | `partition.timezone`                        | str       | Partition timezone.                                         | `UTC`                                                                           |
| Pipeline | `governance.classification`                 | str       | Data classification (for example, pii).                     | `pii`                                                                           |
| Pipeline | `governance.legal_hold`                     | bool      | Legal hold flag to block purge/deletion.                    | `false`                                                                         |
| Pipeline | `governance.region`                         | str       | Primary data residency region.                              | `cn-hk`                                                                         |
| Pipeline | `access.role`                               | str       | Access role for governed datasets.                          | `viewer`                                                                        |
| Pipeline | `access.actor`                              | str       | Access actor or persona.                                    | `analyst`                                                                       |
| Pipeline | `access.env`                                | str       | Access environment label.                                   | `prod`                                                                          |
| Pipeline | `lifecycle.retention_days`                  | int       | Retention days.                                             | `90`                                                                            |
| Pipeline | `lifecycle.archive_uri`                     | str       | Archive URI.                                                | `s3://archive/orders`                                                           |
| Pipeline | `release.version`                           | str       | Release version.                                            | `2.1.0`                                                                         |
| Pipeline | `canary.percent`                            | float     | Canary traffic share percentage (0-100).                    | `10.0`                                                                          |
| Pipeline | `canary.window`                             | str       | Canary evaluation window (trading days or time window).     | `2d`                                                                            |
| Pipeline | `rollback.trigger`                          | str       | Rollback trigger condition.                                 | `p99_latency_regression`                                                        |
| Pipeline | `rollback.target`                           | str       | Rollback target or version.                                 | `2.0.1`                                                                         |
| Pipeline | `workload.class`                            | enum      | Workload class for scheduling.                              | `hot`                                                                           |
| Pipeline | `sla.max_duration_s`                        | int       | Pipeline SLA max duration in seconds.                       | `3600`                                                                          |
| Step     | `quality.checks`                            | list[str] | Quality checks list.                                        | `['row_count', 'schema']`                                                       |
| Step     | `quality.severity`                          | str       | Quality severity (for example, fail or warn).               | `fail`                                                                          |
| Step     | `checkpoint.key`                            | str       | Checkpoint key.                                             | `orders:extract`                                                                |
| Step     | `checkpoint.store.type`                     | enum      | Checkpoint store type.                                      | `redis`                                                                         |
| Step     | `checkpoint.store.uri`                      | str       | Checkpoint store URI.                                       | `redis://checkpoint:6379/0`                                                     |
| Step     | `checkpoint.interval`                       | int       | Checkpoint interval.                                        | `1000`                                                                          |
| Step     | `cache.enabled`                             | bool      | Enable cache.                                               | `true`                                                                          |
| Step     | `cache.key`                                 | str       | Cache key.                                                  | `orders:transform:2024-01-01`                                                   |
| Step     | `cache.store`                               | str       | Cache store identifier.                                     | `redis`                                                                         |
| Step     | `cache.ttl_s`                               | int       | Cache TTL in seconds.                                       | `3600`                                                                          |
| Step     | `source.type`                               | enum      | Source type.                                                | `rdbms`                                                                         |
| Step     | `source.path`                               | str       | Source path.                                                | `/data/orders.csv`                                                              |
| Step     | `source.uri`                                | str       | Source URI.                                                 | `s3://raw/orders`                                                               |
| Step     | `source.table`                              | str       | Source table.                                               | `orders`                                                                        |
| Step     | `source.url`                                | str       | Source URL.                                                 | `https://api.example.com/orders`                                                |
| Step     | `source.format`                             | enum      | Source format.                                              | `parquet`                                                                       |
| Step     | `memmap.dtype`                              | str       | Memmap dtype (NumPy dtype string).                          | `float32`                                                                       |
| Step     | `memmap.shape`                              | str       | Memmap shape as comma-separated dimensions.                 | `2048,128`                                                                      |
| Step     | `memmap.mode`                               | enum      | Memmap open mode.                                           | `r`                                                                             |
| Step     | `memmap.order`                              | enum      | Memmap storage order.                                       | `C`                                                                             |
| Step     | `memmap.offset`                             | int       | Memmap byte offset.                                         | `0`                                                                             |
| Step     | `memmap.layout`                             | enum      | Memmap layout (single file or directory of shards).         | `file`                                                                          |
| Step     | `memmap.manifest`                           | str       | Memmap directory manifest filename.                         | `memmap.manifest.json`                                                          |
| Step     | `memmap.shard.rows`                         | int       | Rows per memmap shard when layout is dir.                   | `2048`                                                                          |
| Step     | `memmap.files`                              | list[str] | Memmap shard filenames for dir layout.                      | `['part-0000.dat', 'part-0001.dat']`                                            |
| Step     | `source.params`                             | dict      | Source params.                                              | `{'limit': 1000}`                                                               |
| Step     | `source.retry.attempts`                     | int       | API retry attempts.                                         | `3`                                                                             |
| Step     | `source.retry.wait_s`                       | float     | Base wait (seconds) between API retries.                    | `1.0`                                                                           |
| Step     | `source.retry.backoff`                      | float     | Retry backoff multiplier.                                   | `2.0`                                                                           |
| Step     | `source.retry.max_wait_s`                   | float     | Max wait (seconds) between API retries.                     | `10.0`                                                                          |
| Step     | `source.retry.jitter_s`                     | float     | Jitter (seconds) added to retry sleeps.                     | `0.2`                                                                           |
| Step     | `source.retry.on_status`                    | str       | Comma-separated HTTP status codes to retry.                 | `429,500,502,503,504`                                                           |
| Step     | `source.pk`                                 | dict      | Source primary key mapping (table -> pk field).             | `{'customers': 'customer_id', 'orders': 'order_id'}`                            |
| Step     | `sql.dialect`                               | enum      | SQL dialect.                                                | `postgres`                                                                      |
| Step     | `sql.mode`                                  | enum      | SQL mode.                                                   | `extract`                                                                       |
| Step     | `sql.params`                                | dict      | SQL params.                                                 | `{'ds': '2024-01-01'}`                                                          |
| Step     | `resource.uri`                              | str       | Logical resource URI (primary script reference).            | `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1` |
| Step     | `resource.type`                             | str       | Resolved resource type.                                     | `sql`                                                                           |
| Step     | `resource.pack`                             | str       | Resolved resource pack name.                                | `examples`                                                                      |
| Step     | `resource.cid`                              | str       | Resolved resource content id (sha256).                      | `sha256:...`                                                                    |
| Step     | `sink.type`                                 | enum      | Sink type.                                                  | `file`                                                                          |
| Step     | `sink.path`                                 | str       | Sink path.                                                  | `/data/orders_snapshot.parquet`                                                 |
| Step     | `sink.uri`                                  | str       | Sink URI.                                                   | `s3://curated/orders_snapshot.parquet`                                          |
| Step     | `sink.format`                               | enum      | Sink format.                                                | `parquet`                                                                       |
| Step     | `sink.table`                                | str       | Sink table.                                                 | `orders_detail`                                                                 |
| Step     | `sink.database`                             | str       | Sink database.                                              | `analytics.duckdb`                                                              |
| Step     | `sink.mode`                                 | enum      | Sink write mode.                                            | `append`                                                                        |
| Step     | `sink.params`                               | dict      | Sink params.                                                | `{'batch_size': 1000}`                                                          |
| Step     | `sink.schema`                               | str       | Sink schema hint for adapter-specific routing.              | `zipper`                                                                        |
| Step     | `ddb.database`                              | str       | DolphinDB database.                                         | `dfs://dwd`                                                                     |
| Step     | `ddb.target.table`                          | str       | DolphinDB target table.                                     | `orders_detail`                                                                 |
| Step     | `ddb.params`                                | dict      | DolphinDB params.                                           | `{'src_table': 'orders'}`                                                       |
| Step     | `ddb.table.type`                            | enum      | DolphinDB table type.                                       | `tsdb`                                                                          |
| Step     | `ddb.table.partition`                       | dict      | DolphinDB partition spec.                                   | `{'buckets': 32, 'columns': ['symbol'], 'type': 'hash'}`                        |
| Step     | `ddb.table.options`                         | dict      | DolphinDB engine/table options.                             | `{'compression': 'lz4', 'sort_cols': ['symbol', 'trade_date']}`                 |
| Step     | `ddb.plugin.name`                           | str       | DolphinDB plugin name (for plugin-backed tables).           | `textdb`                                                                        |
| Step     | `obs.volume.min`                            | int       | Minimum volume.                                             | `1000`                                                                          |
| Step     | `obs.volume.max`                            | int       | Maximum volume.                                             | `1000000`                                                                       |
| Step     | `obs.drift.method`                          | enum      | Drift method.                                               | `psi`                                                                           |
| Step     | `obs.drift.threshold`                       | float     | Drift threshold.                                            | `0.2`                                                                           |
| Step     | `resource.cpu`                              | float     | CPU units.                                                  | `2.0`                                                                           |
| Step     | `resource.gpu`                              | float     | GPU units.                                                  | `1.0`                                                                           |
| Step     | `resource.memory_mb`                        | int       | Memory in MB.                                               | `4096`                                                                          |
| Step     | `resource.queue`                            | str       | Execution queue.                                            | `etl-heavy`                                                                     |
| Step     | `resource.concurrency`                      | int       | Concurrency limit.                                          | `8`                                                                             |
| Step     | `schema.name`                               | str       | Schema name.                                                | `orders_v2`                                                                     |
| Step     | `schema.version`                            | str       | Schema version.                                             | `2.1.0`                                                                         |
| Step     | `schema.compatibility`                      | enum      | Schema compatibility.                                       | `backward`                                                                      |
| Step     | `schema.format`                             | enum      | Schema format.                                              | `arrow`                                                                         |
| Step     | `schema.registry`                           | str       | Schema registry.                                            | `datahub`                                                                       |
| Step     | `governance.redact_keys`                    | list[str] | PII keys to redact.                                         | `['ssn', 'email']`                                                              |
| Pipeline | `policy.capacity.headroom_pct`              | float     | Capacity forecast headroom percentage (0-100).              | `20.0`                                                                          |
| Pipeline | `policy.drift.psi_threshold`                | float     | PSI drift threshold.                                        | `0.2`                                                                           |
| Pipeline | `policy.drift.ks_threshold`                 | float     | KS drift threshold.                                         | `0.1`                                                                           |
| Pipeline | `policy.drift.quantile_multiplier`          | float     | Quantile drift multiplier threshold.                        | `2.0`                                                                           |
| Pipeline | `policy.drill.delta_s`                      | int       | Chaos drill latency delta in seconds.                       | `2`                                                                             |
| Pipeline | `policy.drill.rto_s_target`                 | int       | Chaos drill RTO target in seconds.                          | `60`                                                                            |
| Pipeline | `policy.feature.parity_diff_threshold_gold` | float     | Feature parity diff threshold for gold tier (0-100).        | `1.0`                                                                           |
| Pipeline | `policy.feature.ttl_default`                | str       | Default feature TTL window.                                 | `30d`                                                                           |
| Pipeline | `policy.feature.window_default`             | str       | Default feature window size.                                | `1m`                                                                            |
| Pipeline | `policy.job.retry_default`                  | int       | Default job retry count.                                    | `2`                                                                             |
| Pipeline | `policy.job.timeout_s_default`              | int       | Default job timeout in seconds.                             | `3600`                                                                          |
| Pipeline | `policy.kpi.target.gold_sla_pass_pct`       | float     | Gold tier SLA pass rate target (0-100).                     | `99.0`                                                                          |
| Pipeline | `policy.kpi.target.quality_pass_pct`        | float     | Quality gate pass rate target (0-100).                      | `98.0`                                                                          |
| Pipeline | `policy.kpi.target.replay_success_pct`      | float     | Replay success rate target (0-100).                         | `95.0`                                                                          |
| Pipeline | `policy.kpi.target.incident_mttr`           | int       | Incident MTTR target in minutes.                            | `30`                                                                            |
| Pipeline | `policy.metric.window.default`              | str       | Default metric aggregation window.                          | `1m`                                                                            |
| Pipeline | `policy.metric.window.fast`                 | str       | Fast metric aggregation window.                             | `5m`                                                                            |
| Pipeline | `policy.metric.window.hourly`               | str       | Hourly metric aggregation window.                           | `1h`                                                                            |
| Pipeline | `policy.metric.window.daily`                | str       | Daily metric aggregation window.                            | `1d`                                                                            |
| Pipeline | `policy.roll.days_before_expiry`            | int       | Contract roll days before expiry.                           | `5`                                                                             |
| Pipeline | `policy.roll.volume_share_pct`              | float     | Contract roll volume share threshold (0-100).               | `60.0`                                                                          |
| Pipeline | `policy.sla.availability_pct`               | float     | Availability SLA target percentage (0-100).                 | `99.9`                                                                          |
| Pipeline | `policy.sla.l1.budget.ingest_pct`           | float     | L1 SLA budget share for ingest/backhaul (0-100).            | `30.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.normalize_pct`        | float     | L1 SLA budget share for normalize/dedupe (0-100).           | `15.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.aggregate_pct`        | float     | L1 SLA budget share for aggregate/write (0-100).            | `40.0`                                                                          |
| Pipeline | `policy.sla.l1.budget.publish_pct`          | float     | L1 SLA budget share for publish (0-100).                    | `15.0`                                                                          |
| Pipeline | `policy.sla.l1.baseline_s`                  | int       | L1 SLA baseline in seconds.                                 | `5`                                                                             |
| Pipeline | `policy.sla.l1.baseline_ms`                 | int       | L1 SLA baseline in milliseconds.                            | `5000`                                                                          |
| Pipeline | `policy.sla.l2.baseline_s`                  | int       | L2 SLA baseline in seconds.                                 | `900`                                                                           |
| Pipeline | `policy.sla.l3.baseline_s`                  | int       | L3 SLA baseline in seconds.                                 | `86400`                                                                         |
| Pipeline | `policy.tier.l1.api.burst_qps`              | float     | L1 tier API burst QPS.                                      | `400.0`                                                                         |
| Pipeline | `policy.tier.l1.api.concurrency`            | int       | L1 tier API concurrency limit.                              | `50`                                                                            |
| Pipeline | `policy.tier.l1.api.qps`                    | float     | L1 tier API sustained QPS.                                  | `200.0`                                                                         |
| Pipeline | `policy.tier.l1.query.concurrency`          | int       | L1 tier query concurrency limit.                            | `20`                                                                            |
| Pipeline | `policy.tier.l1.query.scan_gb`              | float     | L1 tier query max scan in GB.                               | `2.0`                                                                           |
| Pipeline | `policy.tier.l1.query.timeout_s`            | int       | L1 tier query timeout in seconds.                           | `5`                                                                             |
| Pipeline | `policy.tier.l2.api.burst_qps`              | float     | L2 tier API burst QPS.                                      | `100.0`                                                                         |
| Pipeline | `policy.tier.l2.api.concurrency`            | int       | L2 tier API concurrency limit.                              | `20`                                                                            |
| Pipeline | `policy.tier.l2.api.qps`                    | float     | L2 tier API sustained QPS.                                  | `50.0`                                                                          |
| Pipeline | `policy.tier.l2.query.concurrency`          | int       | L2 tier query concurrency limit.                            | `10`                                                                            |
| Pipeline | `policy.tier.l2.query.scan_gb`              | float     | L2 tier query max scan in GB.                               | `20.0`                                                                          |
| Pipeline | `policy.tier.l2.query.timeout_s`            | int       | L2 tier query timeout in seconds.                           | `60`                                                                            |
| Pipeline | `policy.tier.external.api.burst_qps`        | float     | External tier API burst QPS.                                | `40.0`                                                                          |
| Pipeline | `policy.tier.external.api.concurrency`      | int       | External tier API concurrency limit.                        | `10`                                                                            |
| Pipeline | `policy.tier.external.api.qps`              | float     | External tier API sustained QPS.                            | `20.0`                                                                          |
| Pipeline | `policy.tier.external.query.concurrency`    | int       | External tier query concurrency limit.                      | `5`                                                                             |
| Pipeline | `policy.tier.external.query.scan_gb`        | float     | External tier query max scan in GB.                         | `1.0`                                                                           |
| Pipeline | `policy.tier.external.query.timeout_s`      | int       | External tier query timeout in seconds.                     | `10`                                                                            |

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

## Policy Validation - Metadata Lint

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Validate metadata keys and types without blocking evolution.

Key takeaways:

- Type/key validation is strict in CI; runtime warns and preserves unknown keys.
- Semantic rules prevent invalid combinations.

## Type/Key Validation and Workflow - SSOT

The policy registry is the schema SSOT for allowed keys and types (pipeline and step); Policy DSL -
Metadata Keys is the documentation mirror. Unknown keys are warnings by default and errors in
strict mode.

```text
load_policy_keys(source): parse policy registry (SSOT) or optional JSON export (derived) -> {profiles, keys}
validate_policy_metadata(meta, schema, strict): unknown key -> error only if strict; type mismatch -> error
validate_with_policy(pipeline_meta, step_meta, strict): load_policy_keys(source); run type checks + semantic checks (Semantic Validation Rules - Summary); return errors
policy_mode(env): strict+fail in ('ci'); warn and preserve in runtime
```

Notes:

- Use strict mode in CI for fast feedback; runtime warns and preserves unknown keys for
  availability.
- `validate_policy_semantics` follows Semantic Validation Rules - Summary.
- Include semantic lint for `trigger.*` and `backfill.*` during registration.
- CI should lint the policy registry (SSOT-11 in
  [Runbook Registry](../../reference/05_RUNBOOK_REGISTRY.md)).
- Verify Policy DSL - Metadata Keys mirror alignment. Optional JSON export generation uses SSOT-12
  in
  [Runbook Registry](../../reference/05_RUNBOOK_REGISTRY.md).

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

## Policy Compatibility Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Show which policies are native, mapped, or external per orchestrator.

Key takeaways:

- Native support varies by orchestrator.
- External policies are enforced by adapters or services.

Legend: **Native** = built-in orchestrator support; **Mapped** = via adapter mapping; **External** =
via extension services.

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

## Adapter Policy Implementation

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Metadata Example - Full ETL

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a complete metadata example for enterprise ETL.

Note: Canonical PipelineSpec and AdapterContext templates live in Canonical Examples; this
appendix is an extended metadata example.

Key takeaways:

- One metadata set works across adapters.
- Fields cover governance, quality, and runtime policy.

```python
from typing import Dict, List, Any

from di_effect_data.pipeline.steps import pipeline, step
from di_effect_core.injector.core import Injector


class AppConfig:
    pass


Rows = List[Dict[str, object]]


class AirflowAdapter:
    def __init__(self, injector: Injector) -> None:
        self.injector = injector

    def build(self, spec: Any) -> Any:
        return {"dag": spec}


injector = Injector()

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
    pipeline("orders_etl", metadata=pipeline_meta).steps(extract).schedule("0 2 * * *")
)
dag = AirflowAdapter(injector).build(etl)
```

Notes:

- The same metadata works across adapters.
- Adapters map fields into native constructs or external services.
- DolphinDB fields can live in the same step metadata or a separate `ddb_step_meta`.

## Policy Enforcement Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Adapter Policy Snippets

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## End-to-End Metadata Threading

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Show how metadata is passed from DSL to adapters.

Key takeaways:

- Metadata is defined in DSL and preserved in export.
- Adapters map policies during build, not in core.

```python
from typing import Dict, List, Any

from di_effect_data.pipeline.steps import pipeline, step
from di_effect_core.injector.core import Injector


class AppConfig:
    pass


Rows = List[Dict[str, object]]


class AirflowAdapter:
    def __init__(self, injector: Injector) -> None:
        self.injector = injector

    def build(self, spec: Any) -> Any:
        return {"dag": spec}


injector = Injector()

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
    pipeline("orders_etl", metadata=pipeline_meta).steps(extract).schedule("0 2 * * *")
)
dag = AirflowAdapter(injector).build(etl)
```

Notes:

- `pipeline_meta` and `step_meta` follow Metadata Example - Full ETL.
- Adapters map policies during build or export.

## Policy Conflict Resolution

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Policy Validation Workflow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

See Type/Key Validation and Workflow - SSOT for the combined type/key + semantic validation flow
and `policy_mode` example.

## Policy Compliance Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Canonical Examples

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a single-source set of DSL and adapter examples.

Reader guide: Use these as the canonical reference for contract examples; other snippets are
illustrative only.

## PipelineSpec + StepSpec - Minimal

```python
from typing import Dict, List

from di_effect_data.pipeline.steps import pipeline, step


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
from di_effect_data.runtime import AdapterContext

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

## Data Map Exports and Examples

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Impact Analysis Report Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

- `impact_score` thresholds align with the governance section in 06_GOVERNANCE_OBSERVABILITY.md.
- Use `release.version` plus the script registry hash (`script.hash`) in audit payloads to pin
  reproducibility.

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

## Data Map Health Extension (Optional)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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
  (5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md).

## Access Review Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Ops Report Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Integration Acceptance Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Signal Dictionary (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Default Thresholds (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Tier-to-Threshold Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide a single view from tier to signals and evidence.

| Tier   | Signal focus                  | Threshold hint                  | Evidence artifact       | Acceptance reference           |
| ------ | ----------------------------- | ------------------------------- | ----------------------- | ------------------------------ |
| Gold   | freshness + quality + lineage | `obs.freshness_sla_s` \<= 3600  | lineage export snapshot | Q: Lineage + Catalog + Quality |
| Silver | freshness + quality           | `obs.freshness_sla_s` \<= 14400 | quality report          | Q: Catalog + Quality           |
| Bronze | freshness (best-effort)       | `obs.freshness_sla_s` \<= 86400 | audit log entry         | Q: Audit                       |

Notes:

- Use Integration Acceptance Checklist (Minimum) for acceptance evidence.
- Use Canary and Rollback Template (Minimal) for canary/rollback decisions.
- This matrix ties tier to acceptance gates; adjust per org policy.
- Template checklist mapping is in Template-to-Acceptance Mapping (Minimal).

## Template-to-Acceptance Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Map template checklist items to Integration Acceptance Checklist (Minimum) acceptance
> items.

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
- Use Signal Dictionary (Minimal) signals as the verification mechanism.

## Operational Evidence Mapping (Minimal)

> **Goal**: Tie acceptance artifacts to Integration Acceptance Checklist (Minimum) checks.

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

## Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Source Failover Audit Payload (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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
  Cheatsheet](../04_CONNECTORS/04_SOURCE_RESILIENCE_CHEATSHEET.md).

## CSV Params (File/Object Store)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Unified Substrate Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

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

## Evolution Path Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Summarize the phased evolution from data platform baseline to multi-scenario fabric.

| Phase | Focus                                                               | Anchor                                                                  |
| ----- | ------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 1     | Kernel stabilization (core + policy registry)                       | core docs + ADR-034/035                                                 |
| 2     | Data platform baseline (ingestion + PIT/CDC + deterministic export) | 00_INTRO/02_OVERVIEW.md + 05_PIT_CDC/                                   |
| 3     | Governance hardening (lineage + catalog + audit sinks)              | 06_GOVERNANCE_OBSERVABILITY.md                                          |
| 4     | Scenario expansion (ML/BI/AI/research overlays)                     | 10_FEATURE_STORE_ML.md + 08_BI_CONSUMPTION.md + 11_DATA_APIS_SHARING.md |
| 5     | Fabric convergence (cross-domain workflows)                         | 12_INTEGRATION_RECOMMENDATIONS.md + 13_SPEC_PLAN_RUNNER.md              |
