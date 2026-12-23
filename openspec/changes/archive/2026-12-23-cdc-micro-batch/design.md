# Design: CDC Micro-Batch Checkpoint and Watermark

## Context

The CDC helpers build a checkpoint and a watermark from a list of events and route events behind
a watermark by the late policy, but each is a leaf. The streaming example merges its batches with
`merge_cdc_events` and rebuilds the checkpoint and watermark from the whole log every time, so
neither value is carried from one batch to the next. A micro-batch job needs the state to pass
forward: a stale or replayed batch must not move the watermark or the checkpoint back, and the
late policy must read the watermark the previous batch reached.

## Goals / Non-Goals

### Goals

- Run one CDC micro-batch from the previous checkpoint and watermark and return the next ones.
- Route the batch's events by the late policy against the previous watermark.
- Keep the watermark and the checkpoint from moving backwards.

### Non-Goals

- Reading from a source, writing claims or a checkpoint store, and landing raw rows.
- A stream runtime or a trigger; the caller decides when a batch runs.
- Deduplicating a redelivered event by key; a repeated event is routed and accepted as the late
  policy and `build_claims` decide.

## Decisions

- **The previous watermark is the late cutoff.** `apply_late_policy` receives the previous
  watermark's `event_time`; the first batch, with no watermark, accepts every event. The next
  watermark is `build_watermark` of the batch when its latest source time is later than the
  previous `event_time`, and the previous watermark otherwise, so a batch of old events never
  lowers it.
- **The checkpoint moves only to a later position.** Positions compare by
  `checkpoint_sort_key` (`source_ts`, `source_seq`). When the batch's last position is later
  than the checkpoint's `last_source_ts` and `last_source_seq`, the next checkpoint is
  `build_checkpoint` of the batch; otherwise the previous checkpoint stands. A late event sorts
  before a watermark it is behind, so it is routed by the late policy and never moves the
  checkpoint back.
- **The batch result lists normalized events.** `accepted`, `dropped` and `quarantined` hold the
  events after `normalize_cdc_event`; the caller builds claims or merges the zipper from
  `accepted`. An explicit `table` or `job` argument names the next checkpoint and watermark;
  without one they keep the name the previous state carries, and the first batch uses `orders`
  and `cdc`.
- **An unknown late policy is refused even for an empty batch.** `None` and any value outside
  `drop`, `reprocess` and `quarantine` raise `ValueError`; otherwise the policy is read with
  `read_late_policy`, the same reader the pipeline metadata uses.
- **A split state starts the checkpoint from the batch.** When a caller passes a watermark but
  no checkpoint, the next checkpoint is built from the batch even if it lies behind the
  watermark; only the watermark stays forward.

### Alternatives

- **Returning a checkpoint only for events the policy accepted.** A dropped or quarantined event
  is still read from the source, so advancing the checkpoint past it keeps it from being read
  again; the watermark already blocks anything older.
- **Comparing the checkpoint only by `source_ts`.** Two events can share a source time, so the
  position compares by `source_ts` and `source_seq` as `checkpoint_sort_key` does.

## Risks / Trade-offs

- **A late event behind the checkpoint is routed again on a replay.** The checkpoint compares by
  source time, so a late event delivered after a later source time does not advance it. Under
  `reprocess` a redelivered late event is accepted again; claims and their as-of view must
  tolerate a repeated claim, which they do by rank.
- **The first batch has no late cutoff.** Events delivered before any watermark exists are all
  accepted; a caller that needs a cutoff passes the watermark it already reached.
