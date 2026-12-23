---
subject: di-effect:guides:data-platform:pit-cdc:foundations
role: explanation
state: canonical
relations:
  part_of: ../README.md
---

# Data Platform - PIT and CDC - Foundations

A source that overwrites its rows loses history. Change data capture (CDC) turns the changes into
events, and a zipper table keeps every version of a row with the interval in which it was valid, so
that a query can ask what was known at a point in time (PIT). This page describes the helpers in
`di_effect_data.cdc` and `di_effect_data.checkpoints`, and then the target layout of a store around
them.

---

## Events

A CDC event is a mapping. `normalize_cdc_event` in `di_effect_data.cdc.events.normalize` checks and
completes it:

| Field                    | Rule                                                                                    |
| ------------------------ | --------------------------------------------------------------------------------------- |
| `pk`                     | required; the key of the row                                                            |
| `op`                     | required; `c` create, `u` update, `d` delete; `r` (snapshot read) is turned into `c`    |
| `source_ts`              | required; the valid time of the change at the source, as `YYYY-MM-DDTHH:MM:SS`          |
| `source_seq`             | tie-breaker inside one `source_ts`; defaults to 0                                       |
| `ingest_ts`              | required; the arrival time, as `YYYY-MM-DDTHH:MM:SS`                                    |
| `known_from`             | optional; the platform publication time; defaults to `ingest_ts`                        |
| `valid_to`               | optional; the end of an interval claim; absent means open until the next claim          |
| `source_priority`        | optional integer; a larger value wins a tie at equal knowledge time; default 0          |
| `revision`               | optional integer; wins after the source priority; default 0                             |
| `finality`               | optional; `final` or `provisional`; default `final`                                     |
| `source_published_at`    | optional provider time; it needs a `source_published_basis`                             |
| `source_published_basis` | `provider_field`, `provider_metadata`, `ingest_fallback`, `unknown` or `not_applicable` |
| `payload`                | required unless the event is a delete                                                   |
| `hash`                   | `sha256:<digest>` of the payload; computed when absent                                  |

The time layers stay apart. `source_ts` is valid time, what the change says about the world.
`ingest_ts` is the arrival time and `known_from` is the platform publication time, the row
knowledge time. A provider time is recorded only with the basis that says where it came from, and
no path invents a time: an event without `ingest_ts` is refused rather than given `source_ts`, and
a provider time without a basis is refused. A table snapshot time is a read pin, not a column.

Claims keep the arrival order of the events they come from. The view groups them by `pk` in
ascending valid time; at equal valid time the later `known_from` (which defaults to `ingest_ts`),
then the higher `source_priority`, the higher `revision`, the later `source_position` and the
payload text decide the winner.

`binlog_events_to_cdc` in `di_effect_data.cdc.binlog` turns binlog row events (`write_rows`,
`update_rows`, `delete_rows`, or `insert`, `update`, `delete`) into CDC events; `pk_spec` names the
key columns of each table. `read_binlog_jsonl` reads such events from a JSON Lines file. The
`binlog` connector kind reads the same file form; see [Connectors and IO](../connectors.md).

---

## Claims and the Zipper View

The zipper is an immutable claims table plus a view derived at a knowledge cutoff. `build_claim`
and `build_claims` in `di_effect_data.cdc.state.claims` turn CDC events into claims, and
`as_of_view(claims, as_of=k)` returns the view of the claims whose `known_from` is at or before `k`
(all claims when `k` is omitted). `merge_cdc_events(events)` in `di_effect_data.cdc.state.zipper`
builds the claims and returns their view, and `apply_cdc_events(existing_rows, events)` converts
the existing view rows back to claims, adds the new claims and returns the view of the union.
Merging a stream at once and applying it in batches therefore give the same rows.

A claim carries `pk`, `op`, `payload`, `hash`, `valid_from` (from `source_ts`), `valid_to` (when
the event states one), `event_time`, `ingested_at` (from `ingest_ts`), `known_from`,
`source_priority`, `source_position` (from `source_seq`), `revision`, `finality` and the provider
pair.

The view splits each key's valid time at every claim's `valid_from` and `valid_to` into half-open
intervals, and in each interval picks the claim that states the key by the largest
`(valid_from, known_from, source_priority, revision, source_position, finality, ingested_at,
payload)`: the latest valid time wins, a later knowledge time wins at equal valid time, a final
claim wins a tie with a provisional one, and a late claim for an earlier valid time fills the
interval before the later claim and never overrides it. An interval that no claim covers is
dropped. Consecutive intervals whose winner has the same valid time, payload and delete state are
one state, so a claim that repeats a value at the same valid time adds no version, while a claim
at a later valid time keeps its boundary for a later late event. Each remaining interval becomes a
row with

| Field                                     | Holds                                                                                        |
| ----------------------------------------- | -------------------------------------------------------------------------------------------- |
| `valid_from_ts`, `valid_to_ts`            | the half-open valid interval; the open end is `FAR_FUTURE_TS`                                |
| `is_current`, `version`                   | current only when the interval stays open to `FAR_FUTURE_TS`; versions number from 1 per key |
| `pk`, `op`, `payload`, `hash`             | the winning claim's state; a delete has an empty payload                                     |
| `source_ts`, `source_seq`                 | the winning claim's valid time and source position                                           |
| `ingest_ts`, `known_from`                 | its arrival time and publication time                                                        |
| `source_priority`, `revision`, `finality` | its priority, revision and finality                                                          |

The intervals are half-open and their boundaries ascend, so no row can have an inverted interval,
and deriving the view again from the same claims gives the same rows. A late event appends a claim
with a later `known_from`; a read at an earlier cutoff still returns the old rows, and a read at a
later cutoff shows the late claim in its own interval. A published claim is never rewritten.

```python
from di_effect_data.cdc.state.claims import as_of_view
from di_effect_data.cdc.state.claims import build_claims
from di_effect_data.cdc.state.zipper import FAR_FUTURE_TS
from di_effect_data.cdc.state.zipper import merge_cdc_events

events = [
    {
        "pk": "000001.SZ",
        "op": "c",
        "payload": {"close": 10.0},
        "source_ts": "2026-01-02T09:30:00",
        "ingest_ts": "2026-01-02T09:30:02",
        "source_seq": 1,
    },
    {
        "pk": "000001.SZ",
        "op": "u",
        "payload": {"close": 10.5},
        "source_ts": "2026-01-02T10:00:00",
        "ingest_ts": "2026-01-02T10:00:02",
        "source_seq": 2,
    },
    {
        "pk": "000001.SZ",
        "op": "d",
        "source_ts": "2026-01-02T11:00:00",
        "ingest_ts": "2026-01-02T11:00:02",
        "source_seq": 3,
    },
]
rows = merge_cdc_events(events)
assert [row["version"] for row in rows] == [1, 2, 3]
assert rows[0]["valid_to_ts"] == "2026-01-02T10:00:00"
assert rows[2]["payload"] == ""
assert rows[2]["valid_to_ts"] == FAR_FUTURE_TS

claims = build_claims(events)
old = as_of_view(claims, as_of="2026-01-02T10:30:00")
assert [row["payload"] for row in old] == ['{"close": 10.0}', '{"close": 10.5}']
```

---

## Late Policy

`read_late_policy(metadata)` in `di_effect_data.cdc.late_policy` reads `backfill.late_policy`:
`drop`, `reprocess` or `quarantine`. An absent key returns `reprocess`, which keeps a late event as
a claim because the claims table holds it without rewriting a published row; any other value is
refused. `apply_late_policy(events, watermark=..., policy=...)` compares each event's `source_ts`
with the watermark and returns the `accepted`, `dropped` and `quarantined` lists: an event before
the watermark is accepted under `reprocess`, dropped under `drop` and quarantined under
`quarantine`, and an event at or after the watermark is accepted under every policy. The late
policy is separate from the backfill lag window (`backfill.window`, `backfill.event_window`),
which decides which events a backfill reads.

---

## Checkpoints, Watermarks and Metrics

- `build_checkpoint(events, table=...)` in `di_effect_data.cdc.state.checkpoint` returns the resume
  point of the last event: `last_source_ts`, `last_source_seq`, `last_ingest_ts`, `last_hash` and,
  when the event has them, the binlog file, position, server and GTID.
- `build_watermark(events, job=..., table_name=...)` returns the event time of the last event.
- `run_micro_batch(events, checkpoint=..., watermark=..., policy=..., table=..., job=...)` in
  `di_effect_data.cdc.micro_batch` runs one micro-batch from the previous checkpoint and watermark:
  the late policy routes the batch's events against the previous watermark (`event_time`), the
  watermark advances to the batch's latest source time and the checkpoint to its latest
  `(source_ts, source_seq)` position, and neither moves backwards. It returns the accepted,
  dropped and quarantined events and the next checkpoint and watermark; an empty batch leaves both
  unchanged, an unknown policy is refused, and the caller builds claims from `accepted`.
- `compute_cdc_metrics(events)` in `di_effect_data.cdc.state.metrics` counts events by operation and
  table and reports the lag between `source_ts` and `ingest_ts`.
- `merge_latest_rows(*sources, key_field=..., ts_field=...)` in `di_effect_data.cdc.multi_source`
  keeps the newest row of each key across several sources; an equal timestamp keeps the first
  declared source's row. `build_fused_cdc_payload` and `build_multi_source_cdc_payload` take the
  caller's `ingest_ts` for the fused batch, stamp each event with its source's declared priority
  (the first source largest), and refuse a batch without `ingest_ts`.
- `di_effect_data.checkpoints` stores a checkpoint: `FileCheckpointStore`, `MemoryCheckpointStore`,
  `RedisCheckpointStore` and `PostgresCheckpointStore` implement `load(key)` and
  `save(key, checkpoint)`. `resolve_checkpoint_store(metadata)` reads `checkpoint.store.type` and
  `checkpoint.store.uri` and creates the file store itself; any other type needs a factory passed in
  `factories`.
- `build_schema_checkpoint` and `validate_schema_checkpoint` in `di_effect_data.checkpoints.schema`
  record the columns of a dataset and compare a later dataset with them.

The metadata keys are `checkpoint.key`, `checkpoint.store.type`, `checkpoint.store.uri`,
`checkpoint.interval`, `backfill.window`, `backfill.event_window`, `backfill.max_runs`,
`backfill.dedup_key` and `backfill.late_policy`. The kit validates them; a pipeline's own steps read
a checkpoint and decide what to replay, and `read_late_policy` and `apply_late_policy` read
`backfill.late_policy` and route events behind the watermark.

Examples: [`cdc_to_pit.py`][example-cdc-to-pit], [`binlog_realtime.py`][example-binlog] and
[`multi_source_pit.py`][example-multi-source-pit]; the daily example in
[Quant Daily E2E](../connectors/quant-daily-e2e.md) uses the same helpers against MySQL.

---

## Target Store Layout

This section is target design for a store that keeps the history. The kit creates none of these
tables and runs none of these jobs.

Target ingestion has two channels: the CDC stream for fidelity, and periodic snapshots to bootstrap
the history and to repair it.

```mermaid
flowchart LR
  S["Source"] --> C["CDC"]
  S --> Snap["Snapshot"]
  C --> Raw["Raw events"]
  Snap --> Store["Snapshot store"]
  Raw --> Z["Zipper"]
  Store --> Z
  Z --> PIT["Point-in-time view"]
```

Target tables:

| Table          | Holds                                | Target partitioning                          |
| -------------- | ------------------------------------ | -------------------------------------------- |
| raw CDC events | every event as it arrived            | hash of the key and range of `source_ts`     |
| snapshot store | snapshots with their source position | range of the snapshot time                   |
| zipper         | the history                          | hash of the key and range of `valid_from_ts` |

Target bootstrap:

1. Take a consistent snapshot and record the source position (binlog position or LSN) with it.
1. Insert the snapshot rows into the zipper as creates that are valid from the snapshot time.
1. Set the checkpoint to the snapshot position and start CDC from the next position.

Target lifecycle:

1. Validate the zipper invariants after each merge; on a gap, repair from a snapshot and validate
   again.
1. Compact and archive only partitions that are older than the longest backfill window and have no
   open gap.
1. Keep raw events at least as long as the longest replay window.

[example-binlog]: ../../../../examples/data_platform/cdc_pit/binlog_realtime.py
[example-cdc-to-pit]: ../../../../examples/data_platform/cdc_pit/cdc_to_pit.py
[example-multi-source-pit]: ../../../../examples/data_platform/fusion/multi_source_pit.py
