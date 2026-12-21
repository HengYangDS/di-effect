# Proposal: Separate Valid Time from Knowledge Time in the CDC Zipper

## Why

DR-0059's time contract keeps valid time, row knowledge time and table snapshot time apart, and
its Change sequence makes "Time contract and zipper" the step after the record and its specs. The
repository still has the defects that record names: the zipper merge compresses valid time and
knowledge time onto one axis and inverts intervals when a late event arrives; `normalize.py:69`
gives an event the source time as its arrival time when it has none; `multi_source.py:143`
fabricates an arrival time one minute after the source time and `multi_source.py:73` breaks equal
timestamps by arrival order; `binlog_events_to_cdc` shifts the source time by a default second to
make an arrival time; `backfill.late_policy` is validated but read by nothing; and `REQ-PIT-001`
has one scenario that names no cutoff read and no late event.

## What Changes

- Add the time contract to CDC events and zipper claims: valid time (`valid_from` and `valid_to`,
  half-open; `event_time`), row knowledge time (`ingested_at`, the event's `ingest_ts`, and
  `known_from`, the platform publication time), an optional provider time (`source_published_at`
  with a declared `source_published_basis`), and table snapshot time as a read pin, not a column.
  No path invents a time: an event without `ingest_ts` is refused, and a provider time without a
  basis is refused.
- Replace the in-place zipper merge with an immutable claims table and an as-of-k derived view in
  `di_effect_data.cdc.state.claims`: `build_claim`, `build_claims` and `as_of_view`. A late event
  appends a claim and changes only the view at a knowledge cutoff at or after its `known_from`;
  the view has half-open intervals with no inversion and the derivation is idempotent.
  `merge_cdc_events` and `apply_cdc_events` in `di_effect_data.cdc.state.zipper` both return the
  view derived from the claims, so merging equals applying.
- Fix the fabricated times and the order-dependent tie-break: `normalize_cdc_event` requires
  `ingest_ts`; `binlog_events_to_cdc` requires `ingest_ts` on each binlog record and drops the
  `ingest_lag_s` shift; `build_fused_cdc_payload` and `build_multi_source_cdc_payload` take the
  caller's `ingest_ts` for the fused batch and stamp each event with its source's declared
  priority; `merge_latest_rows` keeps the first declared source on equal timestamps and
  `latest_source` follows the same winner.
- Add `di_effect_data.cdc.late_policy`: `read_late_policy(metadata)` reads `backfill.late_policy`
  (`drop`, `reprocess`, `quarantine`; absent reprocesses) and `apply_late_policy(events,
watermark=..., policy=...)` routes events behind the watermark.
- Add the `data-platform` spec delta: `REQ-PIT-001` gains the earlier-cutoff read, late-event and
  shared-derivation scenarios; `Generic Multi-Source Fusion` gains the declared-priority tie-break
  and the refusal of rows without an arrival time; new requirements `CDC Time Layers` and
  `Late Policy Governs Late Events` state the time contract and the late-policy reader.
- Update `docs/guides/data-platform/pit-cdc/foundations.md` and `appendix.md` to the claims and
  as-of view, the required arrival time, the late-policy reader and the multi-source tie-break.

Breaking changes for callers: a CDC event without `ingest_ts` is refused; `binlog_events_to_cdc`
no longer accepts `ingest_lag_s`; the multi-source builders require `ingest_ts`;
`merge_latest_rows` keeps the first source on equal timestamps.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: `REQ-PIT-001` and `Generic Multi-Source Fusion` are restated with their
  retained scenarios and the new scenarios; `CDC Time Layers` and `Late Policy Governs Late
Events` are added.

## Impact

- `packages/di-effect-data/src/di_effect_data/cdc/events/timestamps.py`,
  `cdc/events/normalize.py`, `cdc/state/claims.py` (new), `cdc/state/zipper.py`,
  `cdc/state/metrics.py`, `cdc/state/checkpoint.py`, `cdc/multi_source.py`, `cdc/binlog.py`,
  `cdc/late_policy.py` (new), `io/connectors/files/binlog.py`.
- `examples/data_platform/fusion/_multi_source_pit/` and
  `examples/data_platform/cdc_pit/_binlog_realtime/` fixtures, which now supply the arrival time
  their code no longer invents.
- `tests/unit/di_effect_data/cdc/` (normalize, zipper, multi-source, binlog tests updated; new
  claims and late-policy tests).
- `docs/guides/data-platform/pit-cdc/foundations.md`, `docs/guides/data-platform/appendix.md`,
  `openspec/specs/data-platform/spec.md`.
- Out of scope: `DatasetContract`, claims and verdicts of the business model, the pin registry,
  the read modes other than as-of-k, the quality, `legal_hold` and `retention_days` readers,
  orchestration IR, and storage or catalog access. They belong to later steps of DR-0059's Change
  sequence.
