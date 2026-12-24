---
subject: di-effect:guides:data-platform:operations:hot-path-sla-5s
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Operations - Hot Path SLA (5s)

The hot path is the route from market events to minute bars that consumers read within seconds. The
repository holds example pipeline specs for it, a health snapshot example and the Orca stream graph
declaration in [`di_effect_data.io.streaming.orca`][orca-graph] (script text only; nothing submits
it). It holds no
streaming runtime, no monitoring stack and no alerting: the service levels on this page are targets
for a platform built with the kit.

---

## What Exists Today

[`examples/data_platform/hot_path/pipeline.py`][example-hot-path] builds two pipeline specs:

| Spec                   | Builder                           | Steps                                                                                                              |
| ---------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| `hot_path_l1_skeleton` | `build_hot_path_l1_skeleton_spec` | `ingest_tick_events`, `minute_base_v0`, `minute_patch`, `hot_sla_monitor`, `hot_health_score`, `data_map_snapshot` |
| reconcile              | `build_hot_path_reconcile_spec`   | `reconcile_minute_patch`, `pit_finalize`, `data_map_snapshot`                                                      |

- The first spec declares an event trigger (`trigger.type` = `event`, `trigger.source` = `kafka`)
  and `obs.freshness_sla_s` = 5. These are metadata: nothing in the kit consumes a topic or measures
  the latency.
- Every step except `data_map_snapshot` is a placeholder that returns nothing; no bars are computed.
  `data_map_snapshot` writes a data map snapshot of the spec.
- `examples/data_platform/hot_path/_orchestration.py` compiles both specs with
  `compile_orchestration_source(...)`, and `_projections.py` projects the first for Dagster and the
  second for Airflow. Both specs compile under `strict=True` with no issue. See
  [Quant Blueprint](../quant-platform-blueprint.md) for the call and
  [Orchestration Adapters](../adapters.md) for the adapters.
- [`examples/data_platform/observability/hot_path_health.py`][example-hot-path-health] writes a data
  map snapshot in which the dataset `ds://market/minute_rt` carries health figures taken from a
  template: a score, a status, component scores, latency figures and a backlog limit. The figures
  are sample values, not measurements.

The tests are `tests/unit/examples/test_hot_path_pipelines.py`,
`tests/unit/examples/test_data_platform_orchestration_helpers.py` and
`test_data_map_hot_path_health_example` in
`tests/integration/data_platform/test_data_platform_examples.py`.

---

## Target Service Levels

Everything from here on is a target. The kit measures and enforces none of it.

| Dataset               | Target                            | Measured from                |
| --------------------- | --------------------------------- | ---------------------------- |
| tick, quote, snapshot | at most 5 s end to end            | event time to publication    |
| minute base           | at most 5 s after the minute ends | minute end to publication    |
| minute patch          | at most 60 s after a late event   | late event to patch          |
| intraday enrichment   | at most 5 min                     | may patch the minute outputs |
| finalization          | same day or next day              | point-in-time correctness    |

Target budget inside the 5 s, at the 99th percentile:

- ingest and backhaul: 1.5 s
- normalize and deduplicate: 0.7 s
- aggregate and write: 2.0 s
- publish: 0.8 s

`judge_hot_path_windows(windows, threshold=3)` in
`di_effect_data.quality.hot_path_budget` judges ordered windows of stage latencies (each a
mapping of `ingest`, `normalize`, `aggregate` and `publish` to a p99 in seconds) against these
four budgets. It reports the stages above budget in the latest window, the stages above budget
for three consecutive windows ending at the latest window, the latest total, and
`drop_heavy_metrics`, the first action of the target degradation order below, when a stage is
breached. A latency equal to its budget is
within it, and a stage within budget in a later window resets its streak. The kit still measures
nothing; the caller passes the latencies it read.

Target signals an operator would have to emit and watch, since the kit emits none of them:
end-to-end latency, minute publication delay, watermark lag, ingest lag, events per second,
publication error rate and patch backlog.

---

## Target Degradation and Recovery

Target order of actions when a stage exceeds its budget for three consecutive windows:

1. Drop heavy metrics from the minute bars and keep open, high, low, close and volume.
1. Raise the watermark for late events.
1. Batch the patch writes.
1. Defer enrichment and non-critical joins.
1. Start a backfill and a reconciliation.

Target recovery of a window:

1. Freeze patch writes for the window.
1. Recompute the minute bars of the window from the tick source.
1. Write patch rows with a higher patch version.
1. Check quality and the point-in-time invariants.
1. Resume patching.

Record an incident with the [Incident Template](incident-template.md).

[example-hot-path]: ../../../../examples/data_platform/hot_path/pipeline.py
[orca-graph]: ../../../../packages/di-effect-data/src/di_effect_data/io/streaming/orca.py
[example-hot-path-health]: ../../../../examples/data_platform/observability/hot_path_health.py
