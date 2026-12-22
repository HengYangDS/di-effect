# Design: Domain Reference Objects, the Dataset Contract, and the Two-Source Compare

## Context

DR-0059's domain model puts five coordinates on every record: definition, valid time, knowledge
time, source and evidence. It names nine first-class reference objects, four fact shapes and one
merged `DatasetContract` whose required fields are identity and version, fact shape and logical
key, sources, time columns and read modes, arbitration, comparison, coverage, completeness,
revision, window, gate, quality checks, read modes with authorization and audit obligations, and
retention and evidence rules. Claims are one homogeneous table of vendor rows, human corrections
and derived values. A correction names one target claim by claim or version identifier, or every
claim of a key at the run's cut; it overrides the target inside the target's own source and keeps
that source's identity; its content type is append, overwrite, delete or ignore; two effective
corrections on one target are an unresolved conflict; a version-bound correction expires with an
expiry evidence row when a newer source version supersedes it. Every published value has a verdict
row naming the winning source, rule version, input digest, evidence reference, knowledge time and
the verdict it supersedes. Two sources are compared at one knowledge cutoff by the contract's field
comparators; the gate is pass, block or unknown, and unknown blocks; a partition with a pending
correction holds its gate at unknown until a re-materialised compare passes.

The repository has the time contract and the claims zipper for CDC events in
`di_effect_data.cdc.state.claims` and the late-policy reader in `di_effect_data.cdc.late_policy`.
It has no domain object, no dataset contract, no correction, verdict, evidence or compare. This
Change implements DR-0059's Change-sequence step 3. It cites `DR-0059` and `DR-0060`.

## Goals / Non-Goals

**Goals.**

- Model the six reference objects the step names: instrument, instrument alias, issuer, trading
  calendar and session, data source and licence.
- Validate one merged `DatasetContract` with the record's required sections and refusals, and
  derive the fact mode from `fact_kind` and `temporal_shape`.
- Keep vendor, derived and correction rows in one claims table; build a correction that targets a
  claim or a key at the cut, assigns its knowledge time at publication and refuses self-approval;
  derive a source's corrected view at a knowledge cutoff with the four content types, the
  unresolved-conflict report and the expiry evidence row; record verdict and evidence rows.
- Compare two sources' corrected views at one knowledge cutoff by the contract's field
  comparators, write difference rows with digests and magnitudes only, and return the gate.
- One daily dataset with two-source compare, block, correction and rerun, and the `data-platform`
  delta and guide.

**Non-Goals.**

- No storage, catalog, DuckLake, Parquet or table writing; the records and derivations are
  in-memory helpers as the package has them today.
- No pin registry, expiry job, controlled writer, orchestrator IR or resource projection.
- No cross-table falsification, flip guard, check-write snapshot lock, waiver or audit sink.
- No readers for `legal_hold`, `retention_days` or the quality-check list beyond validating that
  the contract declares them.
- No change to the CDC claims, zipper, late policy or multi-source fusion.

## Architecture

### 1. One semantic owner per behaviour

| Behaviour                                                                  | Semantic owner                                   |
| -------------------------------------------------------------------------- | ------------------------------------------------ |
| Instrument, alias and issuer records; alias resolution at two axes         | `domain.instrument`                              |
| Trading calendar, sessions and trading-day lookup                          | `domain.calendar`                                |
| Data source, licence terms, classification lattice and licence combination | `domain.source`                                  |
| Dataset contract validation and derived fact mode                          | `contract.dataset`                               |
| Claims, corrections, corrected source view, verdict and evidence rows      | `contract.claims`                                |
| Two-source comparison, difference rows and the gate                        | `contract.compare`                               |
| The daily two-source scenario                                              | `examples.data_platform.quant._daily_two_source` |

### 2. Domain reference objects

- `Instrument` carries `instrument_id`, `symbol`, `market`, `currency`, `instrument_class`,
  optional `issuer_id` and `lot_size`. `Issuer` carries `issuer_id`, `legal_name`, `jurisdiction`
  and optional `lei`. Both refuse empty identity text and an unknown instrument class; `lot_size`
  must be positive.
- `InstrumentAlias` carries `instrument_id`, `source`, `code`, a half-open supplier validity
  interval `valid_from` and `valid_to` and the platform knowledge time `known_from`.
  `resolve_alias(aliases, source=..., code=..., valid_at=..., known_at=...)` keeps the aliases of
  that source and code whose `known_from <= known_at` and that cover `valid_at`, and returns the
  instrument of the one with the latest `known_from`; an alias learned after the cutoff is not
  seen, so a retroactive correction of the supplier interval changes the later read only.
- `TradingCalendar` carries `market`, an IANA `timezone`, ascending unique ISO `trading_days` and
  optional `Session(open, close)` entries in local market time. It refuses an unknown timezone,
  a malformed date or time and a session that closes before it opens; `is_trading_day(day)` and
  `sessions_for(day)` answer from the declared days.
- `Licence` carries `licence_id`, `version`, `owner`, `classification`, `allowed_purposes`,
  `regions`, `forbidden` (`forbid_export`, `forbid_redistribution`), `forbid_colocation` (source
  ids) and optional `max_retention_days`. `DataSource` carries `source_id`, `kind` (`vendor`,
  `correction` or `derived`), `owner` and its `Licence`.
  `join_classification` is the least upper bound of the ordered lattice `public < internal <
confidential < restricted`. `combine_licences(sources)` is the per-key algebra: forbidden terms
  union, allowed purposes and regions intersect, retention takes the smallest bound (unbounded
  only when every input is unbounded), classification takes the least upper bound, and a
  co-location ban that names another source in the combination is refused. An empty purpose or
  region intersection is refused; it is never resolved by a default.

### 3. The merged DatasetContract

`validate_dataset_contract(contract)` returns a `ValidationReport` over one mapping. The closed
required sections are:

| Section                 | Required content                                                                                                                                                  |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| identity                | `id`, `version`                                                                                                                                                   |
| fact shape              | `fact_kind` in event, state, attribute; `temporal_shape` in point, interval; `logical_key` non-empty                                                              |
| `sources`               | non-empty list; each `id`, `kind` in vendor, correction, derived, `licence_version`; ids unique                                                                   |
| `read_modes`            | non-empty list; each `mode` in final, provisional, as_of, pinned, audit with `authorization` and `audit`; at most one per mode                                    |
| `arbitration`           | non-empty list; each `rule_version`, `tie_break`, `evidence_level` and ordered `candidates`                                                                       |
| `comparison`            | `fields` non-empty; each `name`, `comparator` exact or decimal, `null_semantics` equal or mismatch; decimal adds `threshold` and `precision`                      |
| `coverage`              | mapping with `rules` and `version`                                                                                                                                |
| `completeness`          | mapping with `fill` (`no_fill` or a rule)                                                                                                                         |
| `revision`              | `allowed_content_types` within append, overwrite, delete, ignore; `approval_roles` (at least two); `binding_scopes` within version, key; `expiry_rules` non-empty |
| `window`                | `lag_window` and `late_policy` in drop, reprocess, quarantine                                                                                                     |
| `gate`                  | `blocking_scope` and `fail_closed` true                                                                                                                           |
| `quality`               | `checks` list                                                                                                                                                     |
| `retention`, `evidence` | present mappings                                                                                                                                                  |

`contract_mode(contract)` derives the mode: event is `append`; state with point is `revision`, or
`document` when `payload_kind` is `object_ref`; attribute with interval is `interval`. A state
with interval or an attribute with point is refused as an unsupported pair. A contract that
declares `fact_kind` event without a read mode `as_of` marked `row_level: true` is refused: a
row-level `as_of` read is the precondition of an event fact.

### 4. Claims, corrections and the corrected source view

A claim is one immutable row of the homogeneous claims table with a closed field set: `claim_id`,
`dataset`, `pk`, `source`, `source_kind`, `content_type`, `target`, `binding`, `payload`,
`digest`, `valid_from`, `valid_to`, `ingested_at`, `known_from`, `rule_version`, `finality`,
`submitter`, `approver`, `reason`, `evidence_ref`, `before_digest`, `after_digest`,
`idempotency_key` and `revokes`.

`build_claim(record)` builds a vendor or derived row: `content_type` is `original`,
`known_from` defaults to `ingested_at`, the digest is the payload hash, and `known_from` must not
precede `ingested_at`.

`build_correction(record, published_at=...)` builds a correction row of the source it corrects.
It refuses a record that carries `known_from` (the submitter cannot set or backdate it), a
`published_at` before the correction's `ingested_at`, an approver equal to the submitter, a
content type outside append, overwrite, delete and ignore, a payload on delete or ignore, a
missing payload on append or overwrite (overwrite may write null), an append without the target
valid time, and a binding other than `claim` or `key`. `binding` `claim` is a version-bound
correction that names one target claim id; `binding` `key` is a key-bound correction that names
a `pk`. A revocation is a correction with content type `ignore` that carries `revokes`, the claim
id it revokes.

`corrected_source_view(claims, source=..., as_of=k)` keeps the claims whose `known_from <= k` and
returns a `SourceView`:

1. The base rows are the `vendor` and `derived` claims of the source; the latest version of a
   `pk` is the one with the greatest `(known_from, ingested_at, claim_id)`. Each row carries its
   `source_kind`, its version claim id and its correction provenance when a correction changed it.
2. The effective corrections are the source's correction claims known at `k`, not revoked by a
   revocation known at `k` and not `ignore`. Corrections that share an idempotency key collapse
   to one when their content agrees; two different contents under one key are an issue. Each
   remaining correction is resolved to a row key; two or more corrections that resolve to the
   same row are an unresolved conflict and none of them is applied; the view reports them in
   `conflicts` as `{"pk": pk, "claims": sorted ids}`.
3. A version-bound correction whose target claim is no longer the latest version of its `pk` at
   `k` has expired: it does not apply and adds an expiry evidence row naming the target, the
   correction and the newer version. A key-bound correction reaches only the version that was
   latest at the correction's own publication cut; a newer version supersedes it without an
   expiry row. A target that is missing entirely is reported in `issues`.
4. `overwrite` replaces the target version's payload (which may be null) and digest with the
   correction's `after_digest`; `append` adds a version at the correction's `valid_from` when
   none exists there, is a no-op when an identical version exists and is an issue when a
   different one exists; `delete` masks the target version in the view without rewriting it;
   `ignore` has no effect. The corrected row keeps the source identity and carries the
   correction claim id as provenance. Each applied correction also adds a `correction` evidence
   row to the view's `evidence`.

### 5. Verdict and evidence rows

`verdict_row(contract, pk=..., winner=..., rule_version=..., input_digest=..., evidence_ref=...,
known_from=..., supersedes=..., gate=...)` records the winning source (none on a block), the
contract version, rule version, input digest, evidence reference, knowledge time, the verdict it
supersedes and the gate. `evidence_row(kind=..., ...)` records an evidence row; the kinds are
`correction` (submitter, approver, reason, before and after digests, idempotency key), `expiry`
and `compare`. An unknown kind is refused. Rows are immutable and carry `known_from`, so an
earlier cutoff reads the earlier verdict and evidence.

### 6. Two-source compare and the gate

`compare_sources(contract, claims, left=..., right=..., as_of=k, pending=())` compares the
corrected views of two sources at the same knowledge cutoff `k`:

1. A key missing from one side is a difference of kind `missing`. For a key on both sides, each
   field of `contract.comparison.fields` is compared: `exact` compares text; `decimal` compares
   two decimals to the field's precision and a difference above its absolute threshold is a
   conflict; `null_semantics` `equal` treats two nulls as equal and `mismatch` reports them. A
   masked (deleted) row is treated as missing.
2. A difference row carries `pk`, `field`, `kind`, `magnitude` (the absolute decimal difference,
   or none for a missing or exact difference), `left_digest` and `right_digest`; it never carries
   the raw values of both sources.
3. The gate is `block` when there is any difference, any unresolved correction conflict or an
   issue; `unknown` when a source has no rows at the cutoff or a pending correction names a key
   in the partition and nothing blocks; otherwise `pass`. Unknown blocks as block does; a missing
   source never degrades to a single source.
4. A verdict row is written for every compared key that passes: the winner is the first
   arbitration candidate present (the contract's declared order), the input digest covers both
   corrected views at `k`, and the evidence reference names the compare evidence row.

A correction published at a later cutoff `k2` changes the corrected view only from `k2` on, so a
rerun at `k2` compares the corrected views and passes; a read at `k1` still returns the old
difference, the old gate and the old verdict.

### 7. Compatibility and migration

All modules are new; no existing signature changes. `contract.dataset` reads `SOURCE_KINDS` and
`LATE_POLICIES` from `domain.source` and `cdc.late_policy` instead of repeating them, and
`contract.claims` reuses `parse_ts`, `payload_text` and `payload_hash` from
`cdc.events.normalize`. The new subpackages sit in `di_effect_data` and import only from
`di_effect_core` and lower layers of the package.

## Decisions

- **One contract schema, not one per committee.** The four committees' field lists merge into the
  one `DatasetContract`; a section that a later step reads is still required now, so a contract
  cannot omit it and pass validation.
- **Refusals are validation issues, not silent defaults.** A missing section, an unknown value, a
  non-fail-closed gate and an event without a row-level `as_of` read are reported, not filled.
- **Corrections are claims of the source they correct.** The corrected side keeps its source
  identity and priority; the correction is provenance, not a new source.
- **The correction's knowledge time is assigned at publication.** `build_correction` takes the
  publication time and refuses a record that carries `known_from`, so a submitter cannot backdate
  a correction into an earlier cutoff.
- **The compare reads one cutoff for both sources.** Both corrected views are derived at the same
  `as_of`, so an earlier cutoff can never see one source's later correction.
- **Difference rows keep digests and magnitudes.** The compare output is safe to keep where two
  licences meet; it never repeats both raw values.

## Risks / Trade-offs

- The claims and view helpers are in-memory and O(claims) per read, as the CDC claims are; a
  storage-backed implementation belongs to a later step.
- `corrected_source_view` models one version per `pk` per source (the latest known version);
  a history of several versions of one `pk` is not materialised in this step.
- A key-bound correction applies to the version at its own publication cut; a newer version
  supersedes it. This is the record's rule, but it means a key-bound correction does not follow a
  later revision.
- The compare covers the field comparators, null semantics, missing keys, pending corrections and
  the gate; the cross-table falsification, flip guard and coverage registration are later steps.

## Verification

The Change is proved by the unit tests it adds: the domain objects and the alias and licence
rules; the contract validation and mode derivation; the claims, each correction content type, the
conflict and expiry rows, the verdict and evidence rows and the earlier cutoff; the two-source
compare, the block, the correction rerun and the earlier cutoff reading the old difference and
gate; and the daily two-source example through the example catalog. `openspec validate --all
--strict --json`, `ethos lane format --check` and the repository's checks pass on the change.
