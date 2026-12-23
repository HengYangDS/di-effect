---
subject: di-effect:guides:data-platform:domain-and-contract
role: explanation
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Domain and Contract

A dataset fact is only trustworthy when its reference identity, its contract and its evidence are
kept with it. This page describes the helpers in `di_effect_data.domain` and
`di_effect_data.contract`: the reference objects, the merged `DatasetContract`, the claims table
with corrections, verdicts and evidence, and the two-source compare with its gate. They are
in-memory records and derivations, as the rest of the kit is; storage and publication stay with
later steps.

---

## Domain Reference Objects

`di_effect_data.domain.instrument` holds `Instrument`, `InstrumentAlias` and `Issuer`. An alias
carries two axes: a supplier validity interval (`valid_from` and `valid_to`, half-open) and the
platform knowledge time `known_from`. `resolve_alias(aliases, source=..., code=..., valid_at=...,
known_at=...)` returns the instrument of the alias known at `known_at` and valid at `valid_at`, or
`None`. A retroactive correction of the supplier interval learned later changes only the read at
the later knowledge time.

`di_effect_data.domain.calendar` holds `TradingCalendar` and `Session`. A calendar declares its
market, IANA timezone, ascending trading days and its sessions in local market time; it refuses an
unknown timezone, a malformed date or time and a session that closes before it opens.
`is_trading_day(day)` and `sessions_for(day)` answer from the declared days.

`di_effect_data.domain.source` holds `Licence`, `DataSource`, `join_classification` and
`combine_licences`. Classification is the ordered lattice `public < internal < confidential <
restricted`; `join_classification` is its least upper bound. Licence combination is a per-key
algebra: forbidden terms (`forbid_export`, `forbid_redistribution`) union, allowed purposes and
regions intersect, retention takes the smallest bound (unbounded only when every input is
unbounded), classification takes the least upper bound, and a co-location ban naming another
source in the combination is refused. An empty purpose or region intersection is refused.

```python
from di_effect_data.domain.source import DataSource, Licence, combine_licences

left = DataSource("vendor_primary", "vendor", "A", Licence("a", "1.0", "A", "internal",
    frozenset({"research"}), frozenset({"CN", "HK"}), forbidden=frozenset({"forbid_export"})))
right = DataSource("vendor_backup", "vendor", "B", Licence("b", "1.0", "B", "confidential",
    frozenset({"research", "audit"}), frozenset({"HK"}), max_retention_days=365))
combined = combine_licences([left, right])
# combined.allowed_purposes == {"research"}, regions == {"HK"}, classification == "confidential",
# forbidden == {"forbid_export"}, max_retention_days == 365
```

## The Dataset Contract

`di_effect_data.contract.dataset` validates one merged `DatasetContract` and derives its fact
mode. `validate_dataset_contract(contract)` returns a `ValidationReport`. The required sections
are `id` and `version`; `fact_kind` (`event`, `state`, `attribute`), `temporal_shape` (`point`,
`interval`) and a non-empty `logical_key`; `sources` (each `id`, `kind` in `vendor`, `correction`,
`derived`, and `licence_version`; unique ids); `read_modes` (each `mode` in `final`,
`provisional`, `as_of`, `pinned`, `audit` with `authorization` and `audit`); `arbitration` (each
rule with a unique `rule_version`, `tie_break`, `evidence_level` and ordered `candidates`, and an
optional `known_from`, the time the rule became known, such as `2026-01-05T12:00:00`; two rules
may not share one, and only one rule may leave it out); `comparison`
(`fields`, each with `name`, `comparator` `exact` or `decimal`, `null_semantics` `equal` or
`mismatch`, and for decimal a non-negative `threshold` and integer `precision`); `coverage`;
`completeness`; `revision` (`allowed_content_types`, two distinct `approval_roles`,
`binding_scopes`, `expiry_rules`); `window` (`lag_window`, `late_policy`); `gate`
(`blocking_scope`, `fail_closed` true, and optional non-negative integer `flip_threshold` and
`large_batch_threshold`); `quality.checks`; `retention`; and `evidence`.

A contract that declares `fact_kind` `event` without a read mode `as_of` marked `row_level: true`
is refused: a row-level `as_of` read is the precondition of an event fact. `contract_mode(contract)`
derives the mode: event is `append`; state with point is `revision`, or `document` when
`payload_kind` is `object_ref`; attribute with interval is `interval`. A state with interval or an
attribute with point is refused.

## Claims, Corrections, Verdicts and Evidence

`di_effect_data.contract.claims` keeps vendor, derived and correction rows in one homogeneous claims
table. `build_claim(record)` builds a vendor or derived row with `content_type` `original`,
`known_from` defaulting to `ingested_at`, and the payload digest. `build_correction(record,
published_at=...)` builds a correction of the source it corrects: it refuses a record that carries
`known_from`, a publication time before ingestion, an approver equal to the submitter, an unknown
content type or binding, a payload on delete or ignore, an `after_digest` that is not the digest of
its payload, and an append without a payload or the target `valid_from`. A correction targets one
claim (`binding` `claim`, a version-bound correction naming a claim id) or one key (`binding` `key`,
a key-bound correction naming a `pk`). A revocation is an `ignore` correction that carries
`revokes`, the claim id it cancels.

`corrected_source_view(claims, source=..., as_of=k)` returns a `SourceView` with the corrected
`rows`, the `conflicts`, the `evidence` and the `issues` at a knowledge cutoff:

- The latest version of a `pk` is the one with the greatest `(known_from, ingested_at, claim_id)`.
  A corrected row keeps the source identity and carries the correction claim id as provenance.
- The effective corrections are those known at `k`, not revoked at `k` and not `ignore`.
  Corrections sharing an idempotency key collapse to one when their content agrees; a key reused
  with different content is an issue. Each remaining correction is resolved to a row key; two or
  more that resolve to the same row are an unresolved conflict and none of them is applied. The
  view reports each conflict as `{"pk": pk, "claims": sorted ids}`.
- A version-bound correction whose target claim is no longer the latest version at `k` has
  expired: it does not apply and adds an `expiry` evidence row naming the target, the correction
  and the newer version. A key-bound correction reaches only the version at its own publication
  cut; a newer version supersedes it without an expiry row.
- `overwrite` replaces the target payload (which may be null) and digest with the correction's
  `after_digest`; `append` adds a version at the correction's `valid_from` when none exists, is a
  no-op for an identical version and an issue for a different one; `delete` masks the target in the
  view without rewriting it; `ignore` has no effect. Each applied correction adds a `correction`
  evidence row to the view's `evidence`.

`verdict_row(...)` records the winning source, rule version, input digest, evidence reference,
knowledge time, the verdict it supersedes and the gate. `evidence_row(...)` records a `correction`,
`expiry` or `compare` evidence row and refuses any other kind; `correction_evidence(correction)`
builds the correction row.
`verdicts_at(verdicts, as_of=k)` returns the verdicts known at a cutoff, so an earlier cutoff reads
the earlier verdict and its rule version.

## Two-Source Compare and the Gate

`di_effect_data.contract.compare.compare_sources(contract, claims, left=..., right=..., as_of=k,
pending=(), previous_verdicts=(), falsifications=(), release=None, coverage=None,
rules_as_of=None)` compares the corrected views of
two sources at the same knowledge cutoff and returns a `CompareResult`:

- A key missing from one side is a `missing` difference. On both sides, each field of the
  contract's `comparison.fields` is compared: `exact` compares text, `decimal` rounds both values
  to the field's precision and reports a difference above its absolute threshold, and
  `null_semantics` decides two nulls. A payload that is not a JSON object is reported as a
  `payload` difference. A masked row is treated as missing.
- A difference row carries `pk`, `field`, `kind`, `magnitude`, `left_digest` and `right_digest`
  only; it never repeats the raw values of both sources.
- The gate is `block` on any difference, unresolved correction conflict or correction issue;
  `unknown` when a source has no rows at the cutoff or a pending correction names a key in the
  partition and nothing blocks; otherwise `pass`. Unknown blocks as block does.
- The arbitration rule is the one in force at `rules_as_of`, which defaults to `as_of`: the rule
  with the latest `known_from` at or before it, or the undated rule when no dated one is known
  yet. A rerun at an earlier cutoff therefore applies the earlier rule. An earlier `rules_as_of`
  replays newer data under older rules; a later one raises `ValueError`, because a verdict cannot
  rest on a rule that was not known at its cutoff. When no rule is known, the gate is `unknown`
  with reason `no_rule`. The evidence row's detail names `rules_as_of` and `rule_version`. A
  replay under older rules is for reproducing a run: do not add its verdicts to the published log.
  Rules that share a `known_from` or a `rule_version` raise `ValueError`.
- On `pass`, one verdict row is written per compared key: the winner is that rule's first
  candidate present, the input digest covers both corrected views at `k`, the evidence reference
  names the compare evidence row, and `supersedes` names the earlier verdict for the key. The
  reference holds the dataset, both sources, the cutoff and the input digest, so two partitions
  compared at one cutoff have two references. A compare run again at a published
  cutoff, on the same inputs, rules and contract and with its own verdicts among the previous ones,
  gives the same rows.
  [Publish a compare's verdicts](ducklake-research-zone.md#publish-a-compares-verdicts) stores them.
- A cross-table falsification finding is a mapping that names a `pk`, with optional `table` and
  `reason`. A finding on a key present on either side's view, a masked row included, blocks the
  gate with reason `falsified` and is reported on `falsifications` as `pk`, `table` and `reason`;
  it derives no value, adds no difference row and publishes no verdict. A finding on another key does not block, and a finding
  without a `pk` raises `ValueError`.
- The flip guard compares a passing compare's winners with the last published verdict: the latest
  row of `previous_verdicts` for the key at or before `as_of` whose `gate` is `pass` or absent. A
  changed winner blocks the gate with reason `flip`, publishes no verdict and is reported on
  `flips` as `pk`, `previous_winner`, `winner` and `previous_verdict`. A vendor claim whose
  `known_from` is later than the published verdict's that wins by priority under the same rule
  version is not a flip; a winner changed by a new rule always is. The
  contract's `gate.flip_threshold` (default 0) allows that many flips to publish; a change set —
  keys whose candidate winner differs from the last published verdict, a key with no published
  verdict included — larger than `gate.large_batch_threshold` blocks with reason
  `release_required`. A named `release` mapping naming non-empty text `id`, `approver` and
  `released_at` lets the passing compare publish past both thresholds; when it does, it is
  reported on `CompareResult.release` and named in the compare evidence row. A release passed when
  nothing exceeded a threshold is recorded on neither. An incomplete release raises `ValueError`.
- Coverage is three-way. `coverage` is a mapping of `registered` keys (the coverage denominator,
  required) and optional `no_event` keys, each non-empty text and every no-event key registered.
  A key present on either side's view, masked rows included, is `covered` when registered and
  `no_coverage` otherwise; a registered key with no row is `no_event` when a no-event record
  names it and `abnormal_missing` otherwise. `CompareResult.coverage` reports the keys that are
  not covered as `pk` and `state`. `abnormal_missing` blocks the gate with that reason;
  `no_coverage` and `no_event` hold it at unknown. A non-mapping or non-iterable coverage raises
  `TypeError`; a bad key, an unknown mapping key, a missing `registered` or an unregistered
  no-event key raises `ValueError`.
- The lag window is the allowed difference between the two sides' knowledge cutoffs. When the
  contract declares `window.lag_window` (a positive integer and a unit `s`, `m`, `h`, `d` or `w`,
  such as `1d`), each side's cutoff is the latest `known_from` among that side's claims known at
  `as_of`, correction claims included; a difference greater than the window blocks the gate with
  reason `lag_window`, and `CompareResult.lag_window` reports `left_cutoff`, `right_cutoff`,
  `allowed` and `within`. A side with no rows or a contract without a window skips the check, and
  an unreadable lag window raises `ValueError` (the contract validation also refuses it).

A correction published at a later cutoff `k2` changes the corrected view only from `k2` on, so a
rerun at `k2` passes when the views agree, while a read at `k1` still returns the old difference,
the old gate and the old verdict. The daily two-source example
(`examples.data_platform.quant.daily_two_source`) runs the block, the correction, the rerun and
the earlier cutoff end to end.
