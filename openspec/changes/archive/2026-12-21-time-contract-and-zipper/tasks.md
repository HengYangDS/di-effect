# Tasks

## 1. The time contract and the claims view

- [x] 1.1 Require the arrival time. Done when `cdc/events/timestamps.py` holds `require_ingest_ts`,
      `normalize_cdc_event` refuses an event without `ingest_ts` and fills `known_from` from it,
      and the lag and watermark helpers read `ingest_ts` without a source-time fallback.
- [x] 1.2 Build the claims and the as-of-k view. Done when `cdc/state/claims.py` holds
      `build_claim`, `build_claims` and `as_of_view`, a claim carries the closed set of time,
      priority, revision and finality fields, the provider pair is validated, and the view is
      derived by the boundary rule with no inverted interval and is idempotent.
- [x] 1.3 Derive the zipper rows from the claims. Done when `merge_cdc_events` returns the view
      of the claims built from its events, `apply_cdc_events` returns the view of the existing
      rows converted back to claims plus the new claims, `build_zipper_row` carries `known_from`,
      `source_priority`, `revision` and `finality`, and merge equals apply in the tests.

## 2. The fabricated times and the tie-break

- [x] 2.1 Fix the multi-source fusion. Done when `build_fused_cdc_payload` and
      `build_multi_source_cdc_payload` take a required `ingest_ts`, refuse a batch without it,
      stamp each event with its source's declared priority, `latest_source` follows the winner,
      and `merge_latest_rows` keeps the first declared source on equal timestamps.
- [x] 2.2 Fix the binlog conversion. Done when `binlog_events_to_cdc` requires `ingest_ts` on each
      record, no longer accepts `ingest_lag_s`, and the connector parameter is removed.
- [x] 2.3 Update the example fixtures. Done when the fusion and binlog examples supply the arrival
      time their code no longer invents and their integration tests pass.

## 3. The late-policy reader

- [x] 3.1 Read and apply `backfill.late_policy`. Done when `cdc/late_policy.py` holds
      `read_late_policy` (drop, reprocess, quarantine; absent reprocesses; another value is
      refused) and `apply_late_policy` (events before the watermark routed to accepted, dropped or
      quarantined; events at or after the watermark always accepted).

## 4. Tests

- [x] 4.1 Cover the claims and the view. Done when the tests falsify an earlier cutoff reading the
      old state, a late event appending a claim without inverting an interval, an idempotent
      derivation, merge equalling apply, the required arrival time and the provider-time pair.
- [x] 4.2 Cover the fusion, binlog and late policy. Done when the tests falsify the priority
      tie-break, the refusal of rows without an arrival time, the binlog record without `ingest_ts`
      and each late policy.

## 5. Specification and guides

- [x] 5.1 Restate `REQ-PIT-001` and `Generic Multi-Source Fusion`, and add `CDC Time Layers` and
      `Late Policy Governs Late Events` in the `data-platform` delta. Done when every scenario
      names the tests that falsify it and `openspec validate --all --strict --json` passes.
- [x] 5.2 Update the guides. Done when `docs/guides/data-platform/pit-cdc/foundations.md` and
      `docs/guides/data-platform/appendix.md` describe the required arrival time, the claims and
      the as-of view, the late-policy reader and the tie-break, and the repository checks pass.
