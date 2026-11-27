---
subject: di-effect:guides:data-platform:pit-cdc:foundations
role: explanation
state: active
relations:
  part_of: ../README.md
---

# Data Platform - PIT and CDC - Foundations

A source that overwrites its rows loses history. Change data capture (CDC) turns the changes into
events, and a zipper table keeps every version of a row with the interval in which it was valid,
so that a query can ask what was known at a point in time (PIT). This page describes the helpers
in `di_effect_data.cdc` and `di_effect_data.checkpoints`, and then the target layout of a store
around them.

---

## Events

A CDC event is a mapping. `normalize_cdc_event` in `di_effect_data.cdc.events.normalize` checks
and completes it:

| Field        | Rule                                                                                 |
| ------------ | ------------------------------------------------------------------------------------ |
| `pk`         | required; the key of the row                                                         |
| `op`         | required; `c` create, `u` update, `d` delete; `r` (snapshot read) is turned into `c` |
| `source_ts`  | required; the time of the change at the source, as `YYYY-MM-DDTHH:MM:SS`             |
| `source_seq` | tie-breaker inside one `source_ts`; defaults to 0                                    |
| `ingest_ts`  | arrival time; defaults to `source_ts`                                                |
| `payload`    | required unless the event is a delete                                                |
| `hash`       | `sha256:<digest>` of the payload; computed when absent                               |

Events are ordered by `pk`, then `source_ts`, then `source_seq`. `ingest_ts` never decides the
order.

`binlog_events_to_cdc` in `di_effect_data.cdc.binlog` turns binlog row events (`write_rows`,
`update_rows`, `delete_rows`, or `insert`, `update`, `delete`) into CDC events; `pk_spec` names the
key columns of each table. `read_binlog_jsonl` reads such events from a JSON Lines file. The
`binlog` connector kind reads the same file form; see [Connectors and IO](../connectors.md).

---

## Zipper Merge

`merge_cdc_events(events)` in `di_effect_data.cdc.state.zipper` builds the zipper rows from
events, and `apply_cdc_events(existing_rows, events)` applies events to rows that exist.

| Event                                  | Effect on the zipper                                            |
| -------------------------------------- | --------------------------------------------------------------- |
| first event of a key                   | a row with `version` 1                                          |
| update whose payload hash is unchanged | none                                                            |
| update with a new payload              | the current row is closed and a row with the next version added |
| delete                                 | the current row is closed and a row with an empty payload added |

A row carries `pk`, `payload`, `hash`, `valid_from_ts`, `valid_to_ts`, `is_current`, `version`,
`op`, `source_ts`, `source_seq` and `ingest_ts`. The interval is half-open: a row is valid for
`valid_from_ts <= as_of < valid_to_ts`. Closing a row sets its `valid_to_ts` to the `source_ts` of
the next event. An open row ends at `FAR_FUTURE_TS` (`2099-12-31T23:59:59`), not at a null.

```python
from di_effect_data.cdc.state.zipper import FAR_FUTURE_TS
from di_effect_data.cdc.state.zipper import merge_cdc_events

events = [
    {
        "pk": "000001.SZ",
        "op": "c",
        "payload": {"close": 10.0},
        "source_ts": "2026-01-02T09:30:00",
        "source_seq": 1,
    },
    {
        "pk": "000001.SZ",
        "op": "u",
        "payload": {"close": 10.5},
        "source_ts": "2026-01-02T10:00:00",
        "source_seq": 2,
    },
    {"pk": "000001.SZ", "op": "d", "source_ts": "2026-01-02T11:00:00", "source_seq": 3},
]
rows = merge_cdc_events(events)
assert [row["version"] for row in rows] == [1, 2, 3]
assert rows[0]["valid_to_ts"] == "2026-01-02T10:00:00"
assert rows[2]["payload"] == ""
assert rows[2]["valid_to_ts"] == FAR_FUTURE_TS


def as_of(rows: list[dict[str, object]], moment: str) -> list[dict[str, object]]:
    return [row for row in rows if row["valid_from_ts"] <= moment < row["valid_to_ts"]]


assert as_of(rows, "2026-01-02T10:30:00")[0]["version"] == 2
```

---

## Checkpoints, Watermarks and Metrics

- `build_checkpoint(events, table=...)` in `di_effect_data.cdc.state.checkpoint` returns the
  resume point of the last event: `last_source_ts`, `last_source_seq`, `last_ingest_ts`,
  `last_hash` and, when the event has them, the binlog file, position, server and GTID.
- `build_watermark(events, job=..., table_name=...)` returns the event time of the last event.
- `compute_cdc_metrics(events)` in `di_effect_data.cdc.state.metrics` counts events by operation
  and table and reports the lag between `source_ts` and `ingest_ts`.
- `merge_latest_rows(*sources, key_field=..., ts_field=...)` in `di_effect_data.cdc.multi_source`
  keeps the newest row of each key across several sources.
- `di_effect_data.checkpoints` stores a checkpoint: `FileCheckpointStore`,
  `MemoryCheckpointStore`, `RedisCheckpointStore` and `PostgresCheckpointStore` implement
  `load(key)` and `save(key, checkpoint)`. `resolve_checkpoint_store(metadata)` reads
  `checkpoint.store.type` and `checkpoint.store.uri` and creates the file store itself; any other
  type needs a factory passed in `factories`.
- `build_schema_checkpoint` and `validate_schema_checkpoint` in `di_effect_data.checkpoints.schema`
  record the columns of a dataset and compare a later dataset with them.

The metadata keys are `checkpoint.key`, `checkpoint.store.type`, `checkpoint.store.uri`,
`checkpoint.interval`, `backfill.window`, `backfill.event_window`, `backfill.max_runs`,
`backfill.dedup_key` and `backfill.late_policy`. The kit validates them; a pipeline's own steps
read a checkpoint and decide what to replay.

Examples: [`cdc_to_pit.py`][example-cdc-to-pit], [`binlog_realtime.py`][example-binlog] and
[`multi_source_pit.py`][example-multi-source-pit]; the daily example in
[Quant Daily E2E](../connectors/quant-daily-e2e.md) uses the same helpers against MySQL.

---

## Target Store Layout

This section is target design for a store that keeps the history. The kit creates none of these
tables and runs none of these jobs.

Target ingestion has two channels: the CDC stream for fidelity, and periodic snapshots to
bootstrap the history and to repair it.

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
