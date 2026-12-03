# Design: Two Rulings, One Carrier Each

## Context

The publication ruling of 2026-11-17 was written as a draft Change on the work lane
`work/serena-activation-ownership-20261008`, 87 lines with its `.openspec.yaml`, and never admitted.
Read on 2026-12-03: `dev` held no directory of that name, its history held only the commit that wrote
the draft (`c626e2446`, on that lane alone), and the archived design of
`tooling-core-runtime-convergence` still names it (`design.md:359-361`).

The lane itself holds nothing else that `dev` lacks. Against `6726a0f6a`, the commit that carried its
work to `dev`, its tree differs in 12 files and 611 lines, the six draft Changes' `.openspec.yaml`
and `proposal.md`; five of the six live on `dev` as archived Changes, each fuller than the lane's copy
(`decision-record-amendments` 104 lines on the lane against 161 archived, `ruling-and-code-repairs` 169
against 237, `data-platform-companion-services` 98 against 100, `dolphindb-adapter-repairs` 74 against
76, `governance-access-model-removal` 61 against 69). The lane's ETHOS binding is on `dev` too.

A draft Change cannot sit on `dev`. `ethos prove` selects a Change whose status is in progress or which
has no tasks, and answers `block gapped` with five artifact gaps for it; the CI job runs the proof
without `--change`. The same day's earlier work closed `ruling-and-code-repairs`, the one draft that was
on `dev`, for that reason.

## Goals / Non-Goals

### Goals

- The publication ruling has a carrier on `dev` that breaks no proof and claims nothing it has not
  done.
- The reader rule of the event taxonomy is stated where the record keeps its consequences, so that
  item 12 of the study is decided rather than left open.
- The 10-08 lane can be retired without losing anything it alone holds.

### Non-Goals

- No admission of any Change to publish.
- No code change: the three plan events and their readers are as they are.
- No change to the archived Change named above; an archived design is history.

## Decisions

1. **The publication ruling is a decision record, not a draft Change.** A record states the choice, its
   reasons, its boundary and its condition to revisit, which is what the ruling is; the Change is
   formed when the owner admits it, and its tasks then exist from the first commit. This is also the
   only form that can sit on `dev` without blocking the whole proof.
2. **A wildcard subscriber is a reader only where it records the event's own payload.** Reception alone
   would make the rule hold for every possible event and so decide nothing. The structured-logging
   plugin encodes `event.payload`, `event.context` and `event.tags` and logs them under the event's
   name; a plugin receives `di.plan.compile` and `di.plan.run` and reads `plan_id` from the payload in
   `test_injector.py`. On that reading the three plan events keep their place, which is cheaper than
   removing a capability that is emitted, logged and tested.
3. **The records say what was measured and when.** The publication record quotes the facts read on
   2026-11-17 at the lane head `f1df91d64`, and says that the scan of the tree of the release commit
   is the one that counts; it does not present those numbers as current.

## Who Relies On What Changes

- The `github` peer of this repository: it waits on the publication Change. Its review, moved from
  2026-12-05 to 2026-12-03, concludes that no peer is added now.
- `.ethos/release.toml` is named as the current owner of the publication record: it holds the one
  declared peer and the release mirror.
- `packages/di-effect-core/src/di_effect_core/events/names.py` and
  `packages/di-effect-observability/src/di_effect_observability/plugins/logging.py` are the code the
  reader rule describes; neither changes.

## Files Shared With Other Changes

None. No Change in progress touches `docs/decisions/`.

## Risks / Trade-offs

- The publication record could be read as an admission. Its Decision states the opposite in one line,
  and the Change is formed only when the owner admits it.
- The reader rule could be read as licensing any subscriber. It states the opposite: counting events
  or switching on the envelope is not reading.

## Migration Plan

The three documents go in one commit; the Change is archived after its proof. The lane
`work/serena-activation-ownership-20261008` is retired afterwards, with the publication draft's
content carried by DR-0052.

## Open Questions

None.
