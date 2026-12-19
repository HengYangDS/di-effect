# Design: State the Independent Review Before Archive in CONTRIBUTING

## Context

The owner's rule of 2026-11-23 requires one independent review of a code Change's whole change
before its archive. `CONTRIBUTING.md` says to read the ETHOS-installed rules, but those rules
state commit, admission and proof rules, not this review order; the order lives in the owner's
shared rules outside the repository. Two code Changes were archived before their review in two
days, and the second cost a follow-up Change, two proofs and a publication.

## Goals / Non-Goals

- Goal: a contributor reading `CONTRIBUTING.md` learns the review order before the archive.
- Non-goal: a mechanical gate that refuses an archive without a review; no such gate exists, and
  building one is a separate Change.

## Decisions

### D1. State the rule as one item of "Propose and land a change"

The rule belongs to the sequence a contributor follows. It becomes item 4, after the pointer to
the ETHOS rules and before the pre-archive checks, so a reader meets the review before the
archive step. The following two items are renumbered.

### D2. State the rule by its content, not by history

The item names what the rule covers (a Change that changes code), who reviews (a reviewer that
has not seen the change: a fresh agent session or a review tool such as `ocr`), the service
boundary (a model service already agreed for this repository), where findings are answered (in
code or in the Change's design before `ethos lane archive-change`), and that a review before
every proof is not required. The earlier slips stay in the archived retrospective and are not
repeated in the guide.

## Risks / Trade-offs

- A prose rule has no mechanical guard. The check stays the reviewer's and the author's habit
  until a Change adds a gate.

## Verification

`ethos lane format --check CONTRIBUTING.md` passes; `openspec validate --strict` passes; the
full proof of the accepted and the archive head passes.
