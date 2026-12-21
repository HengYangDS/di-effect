# Design: Time Contract and the Claims Zipper

## Context

DR-0059's time contract keeps three layers apart: valid time, row knowledge time and table
snapshot time. Valid time is what the fact says about the world (`event_time` for events,
half-open `valid_from` and `valid_to` for state and attribute facts); row knowledge time is the
arrival time `ingested_at` and the platform publication time `known_from`, both required on every
table and immutable once written; table snapshot time is a read pin and not a contract column. An
optional provider time `source_published_at` carries a `source_published_basis` (provider field,
provider metadata, ingest fallback, unknown, not applicable) and no path invents a time. The
zipper is an immutable claims table plus an as-of-k derived view: the view filters
`known_from <= k`, splits at valid-time boundaries, picks the winner per interval by valid time
first and then by `known_from`, `source_priority` and `revision`, and yields half-open intervals.
A late event appends a claim and changes only the view at a later k; a published row is never
rewritten.

The repository's zipper (`zipper.py:130-211`) instead sorts events by valid time and closes each
row at the next event's valid time, so an event applied later with an earlier valid time
rewrites a published row and can invert an interval. `normalize.py:69` sets an absent `ingest_ts`
to `source_ts`; `multi_source.py:143` stamps a fused event with `source_ts + 1 minute` and
`multi_source.py:73` lets the later input win an equal timestamp; `binlog.py` shifts `source_ts`
by a default second; and `backfill.late_policy` has a validator but no reader. This Change
implements DR-0059's Change-sequence step 2: the time contract, the claims and derived view, the
three fixes, the late-policy reader and the `REQ-PIT-001` scenarios. It cites `DR-0059` and
`DR-0060`.

## Goals / Non-Goals

**Goals.**

- Record on every CDC claim its valid time, its arrival time, its knowledge time, its priority
  and revision, and its finality, as separate attributes, and refuse to invent a time.
- Build the zipper view from the claims at a knowledge cutoff, idempotently and without inverted
  intervals, so an earlier cutoff reads the old state and a late event never rewrites a row.
- Make `merge_cdc_events` and `apply_cdc_events` the same derivation, and make applying batches in
  sequence equal merging them at once.
- Read `backfill.late_policy` and apply it to events behind the watermark.
- Fix the fabricated arrival times and the arrival-order tie-break in the CDC helpers and the
  multi-source fusion.
- State the behavior in `data-platform` and its guide.

**Non-Goals.**

- No `DatasetContract`, business-model claims and verdicts, evidence, pin registry or read modes
  beyond as-of-k; those are later steps of DR-0059's Change sequence.
- No readers for quality checks, `legal_hold` or `retention_days`.
- No storage, catalog, partition or table writing; the claims and the view are in-memory helpers
  as the package has them today.
- No change to orchestration's compiled trigger, which already projects `backfill.late_policy`.
- No change to checkpoint storage, schema checkpoints or connector registration.

## Architecture

### 1. One semantic owner per behaviour

| Behaviour                                                 | Semantic owner                                                     |
| --------------------------------------------------------- | ------------------------------------------------------------------ |
| Required source and arrival timestamps                    | `cdc.events.timestamps` (`require_source_ts`, `require_ingest_ts`) |
| Event normalization and payload hashing                   | `cdc.events.normalize`                                             |
| Claims, their time fields and the as-of-k derived view    | `cdc.state.claims`                                                 |
| The zipper row shape and the `merge`/`apply` entry points | `cdc.state.zipper`                                                 |
| Binlog records to CDC events                              | `cdc.binlog`                                                       |
| Multi-source fusion, its tie-break and its arrival time   | `cdc.multi_source`                                                 |
| The late-policy reader and routing                        | `cdc.late_policy`                                                  |
| CDC lag metrics and watermarks                            | `cdc.state.metrics`, `cdc.state.checkpoint`                        |

### 2. Three time layers on a claim

A claim is one immutable event row. `build_claim(event)` normalizes the event and fills a closed
set of fields:

| Field                                           | Source                                                          |
| ----------------------------------------------- | --------------------------------------------------------------- |
| `pk`, `op`, `payload`, `hash`                   | the normalized event                                            |
| `valid_from`                                    | `source_ts`, the valid time of the change                       |
| `valid_to`                                      | the event's `valid_to` when given, else open                    |
| `event_time`                                    | the event's `event_time` when given, else `source_ts`           |
| `ingested_at`                                   | `ingest_ts`, required; the arrival time                         |
| `known_from`                                    | the event's `known_from` when given, else `ingested_at`         |
| `source_priority`                               | the event's `source_priority`, default 0; a larger value wins   |
| `source_position`                               | `source_seq`                                                    |
| `revision`                                      | the event's `revision`, default 0                               |
| `finality`                                      | the event's `finality`, `final` or `provisional`, default final |
| `source_published_at`, `source_published_basis` | the event's pair when given; the basis is required with a time  |

`known_from` defaults to the arrival time because the platform publishes a claim when it arrives;
the event may carry a later `known_from`. The provider pair is validated: a
`source_published_at` requires a `source_published_basis`, and the basis is one of
`provider_field`, `provider_metadata`, `ingest_fallback`, `unknown` or `not_applicable`. A null
provider time keeps its basis. No field is filled from a source time. The snapshot time is not a
claim field; it is a read pin the caller holds.

The three time layers on the existing event fields stay apart: `source_ts` is valid time,
`ingest_ts` is arrival time, `known_from` is knowledge time. `ingest_ts` is required on every
event; `normalize_cdc_event`, `binlog_events_to_cdc` and the multi-source builders refuse an
event or a record without it rather than copying or shifting `source_ts`.

### 3. The as-of-k derived view

`as_of_view(claims, as_of=k)` keeps the claims whose `known_from <= k` (all claims when `k` is
None), groups them by `pk`, and for each key:

1. Takes every `valid_from` and explicit `valid_to` as a boundary and splits the key's timeline
   into half-open elementary intervals `[b_i, b_{i+1})`, the last open to `FAR_FUTURE_TS`.
2. In each interval, among the claims covering it, picks the winner by the largest
   `(valid_from, known_from, source_priority, revision, source_position, finality, ingested_at,
payload)`. Valid time dominates: a late claim for an earlier valid time fills the gap before
   the later claim and never overrides it. At equal valid time the later knowledge wins; at equal
   knowledge time the higher source priority, then the higher revision, then the later source
   position, then a final claim over a provisional one, the later arrival and the payload text
   close the order so it never depends on input order.
3. Drops an interval with no covering claim. Consecutive intervals whose winner has the same
   valid time, payload and delete state are one state, so a claim that repeats a value at the
   same valid time adds no version, while a claim at a later valid time keeps its boundary for a
   later late event.
4. Emits one zipper row per remaining interval in valid-time order with `version` numbering from
   1, `valid_from_ts` and `valid_to_ts` from the interval (`FAR_FUTURE_TS` when open),
   `is_current` true only when the interval stays open to `FAR_FUTURE_TS`, and the winner's `op`,
   `payload`, `hash`, `source_ts` (the winner's `valid_from`), `source_seq` (its
   `source_position`), `ingest_ts` (its `ingested_at`), `known_from`, `source_priority`,
   `revision` and `finality`. A delete winner emits its closed interval as a row with an empty
   payload.

Every interval is half-open and the boundaries ascend, so no interval can invert. Running the
derivation twice on the same claims gives the same rows, and running it on the derived rows
converted back to claims gives the same rows again.

A late event's claim has a `known_from` later than the claims already published and a `valid_from`
earlier than the current start. At an earlier cutoff it is filtered out and the old rows come
back unchanged; at a later cutoff it fills its own interval. The published claims are never
edited.

`merge_cdc_events(events)` builds the claims and returns `as_of_view(claims)`.
`apply_cdc_events(existing_rows, events)` converts the existing view rows back to claims, adds
the new claims and returns `as_of_view` of the union. Merging at once and applying in batches
therefore derive the same view.

### 4. Late policy

`read_late_policy(metadata)` reads `backfill.late_policy` and returns `drop`, `reprocess` or
`quarantine`; an absent key returns `reprocess`, the claims model's behavior of keeping a late
event as a claim, and any other value is refused. `apply_late_policy(events, watermark=...,
policy=...)` compares each event's `source_ts` with the watermark and returns `accepted`,
`dropped` and `quarantined` lists: an event before the watermark is accepted under `reprocess`,
dropped under `drop` and quarantined under `quarantine`; an event at or after the watermark is
always accepted. The policy is separate from the backfill lag window (`backfill.window` and
`backfill.event_window`), which decides which events a backfill reads; the late policy decides
what a batch does with an event behind its watermark.

### 5. Multi-source fusion

`build_fused_cdc_payload` and `build_multi_source_cdc_payload` take a required `ingest_ts`: the
time the platform read the sources, which every fused event carries as its arrival time and
knowledge time. The sources in the mapping order, or the positional order of the two builders,
are the declared priority: the first source gets the largest `source_priority`, so the zipper's
winner order prefers it at equal valid and knowledge time. `latest_source` in the metrics follows
the same winner. `merge_latest_rows` keeps the first source's row on equal timestamps and the
first row of one source, so the result does not depend on arrival order.

### 6. Compatibility and migration

`normalize_cdc_event` refuses an event without `ingest_ts`; the existing callers that pass
`source_ts` only are updated. `binlog_events_to_cdc` drops `ingest_lag_s` and requires
`ingest_ts` on the binlog record; the `binlog.ingest_lag_s` connector parameter is removed.
`build_fused_cdc_payload`, `build_multi_source_cdc_payload` and `merge_latest_rows` change their
signatures or tie-break as the proposal lists. The zipper row keeps its field names and adds
`known_from`, `source_priority`, `revision` and `finality`, so the quant example and the guides
that read `valid_from_ts` and `valid_to_ts` keep working. `apply_cdc_events` still accepts rows
without the new fields, treating their `known_from` as `ingest_ts` and their priority and
revision as 0.

## Decisions

- **Claims and a derived view, not an in-place merge.** An in-place merge edits the previous row
  to close it and has no place to record what was known before a late event; the claims table is
  append-only and the cutoff is a parameter of the read.
- **Valid time before knowledge time in the winner order.** A claim with a later valid time
  describes the world after it; a late claim for an earlier valid time must not override it. The
  knowledge time, priority, revision and position order claims that share a valid time.
- **Knowledge time defaults to arrival.** The platform publishes a claim when it arrives; an
  event that knows a later publication time states it. This is a derivation from the event's own
  arrival time, not a copy of the source time.
- **`late_policy` absent means reprocess.** The claims table can hold a late event without
  rewriting a published row, so keeping it is the safe default; dropping or quarantining is an
  explicit pipeline choice.
- **Declared source order is the priority.** The first source passed is the primary one; this is
  the only order the fusion has that does not depend on arrival.

## Risks / Trade-offs

- Making `ingest_ts` and the fusion's `ingest_ts` required breaks callers that relied on the
  defaults; the examples and tests in this repository are updated in the same Change.
- `binlog_events_to_cdc` no longer shifts the source time; a binlog record without `ingest_ts` is
  refused, and the binlog example supplies the arrival time in its fixtures.
- The derivation is O(boundaries × claims) per key in memory; the helper works on batches as the
  package does today, and storage-backed derivation belongs to a later step.
- `finality` is recorded and carried but no read mode filters on it yet; the contract's read
  modes land with the domain and contract step.

## Verification

The Change is proved by the unit tests it adds and updates: the claims and view tests for the
earlier cutoff, the late event, idempotence and merge-equals-apply; the normalize, binlog and
multi-source tests for the required arrival time and the priority tie-break; the late-policy
tests for each policy and the absent key; and the `data-platform` spec acceptance test for the
scenarios named in the delta. `openspec validate --all --strict --json`, `ethos lane format
--check` and the repository's checks pass on the change.
