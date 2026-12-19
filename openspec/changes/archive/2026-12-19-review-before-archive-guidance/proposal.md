# Proposal: State the Independent Review Before Archive in CONTRIBUTING

## Why

The owner's rule of 2026-11-23 gives a Change that changes code one independent review of its
whole change before its archive: a reviewer that has not seen it, a fresh agent session or a
review tool such as `ocr`, on a model service already agreed for this repository; its findings are
answered in code or in the Change's design before the archive, and a review before every proof is
not required. `CONTRIBUTING.md`'s "Propose and land a change" section does not state it. Two code
Changes in a row were archived before their review: `ethos-beta-16` on 2026-12-17 and
`positive-test-constraints` on 2026-12-19, which needed a follow-up Change,
`positive-contract-review-fixes`, to answer its six findings.

## What Changes

- Add one item to the "Propose and land a change" list in `CONTRIBUTING.md` that states the review
  before archive: which Changes it covers, who reviews, the service boundary, and where the
  findings are answered. The items after it are renumbered.

Out of scope: other ETHOS guidance in `CONTRIBUTING.md`, and a mechanical check of the review
order, which ETHOS does not provide.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change states contributor guidance; no requirement changes.

## Impact

- `CONTRIBUTING.md`.
