# Policy DSL - Metadata Keys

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
