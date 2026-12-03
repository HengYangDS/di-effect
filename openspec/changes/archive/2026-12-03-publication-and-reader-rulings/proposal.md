# Proposal: Record Two Rulings That Had No Carrier On `dev`

## Why

Two rulings reached on 2026-12-03 had no home on `dev`.

The first is the owner's ruling of 2026-11-17 that this repository may be published to a public
forge. Its only carrier was a draft Change, `public-publication`, written on one work lane and never
admitted. That draft never reached `dev`, and the design of `tooling-core-runtime-convergence` still
names it for what it holds. A draft Change cannot live on `dev` either: the whole-repository proof
selects a Change whose status is in progress or which has no tasks, answers `block gapped` with five
artifact gaps for it, and the CI job that proves a pipeline runs the proof without `--change`, so it
stops at the same five. That was the state of `dev` until the draft `ruling-and-code-repairs` was
closed on the same day.

The second is item 12 of the study `docs/research/ruling-and-code-differences/decisions.md`: the
event taxonomy is declared once under `events/`, and each of the three plan events gains a reader or
leaves. The record does not say what counts as a reader, so a `di.*` wildcard leaves the rule
undecided — and if any wildcard counted, the rule would hold for every event and stop being a rule.
The owner left the decision to the maintainer on 2026-12-03.

## What Changes

- DR-0052 states the publication ruling: one commit, the tree of the first public release, no earlier
  history; the public repository is governed and mirrored to both forges; the present repository
  becomes a private archive; nothing is published before the owner admits the Change; and the scan of
  exactly the pushed tree that comes first.
- DR-0027 gains version 1.7: a reader is a consumer that receives the event and records or acts on
  the event's own payload, and a wildcard subscription is a reader only where it does that. The three
  plan events keep their place on that reading.
- The index `docs/decisions/README.md` lists DR-0052.

No code changes, and no requirement changes.

## Capabilities

### New Capabilities

None. The Change records rulings and `skip_specs: true` applies.

### Modified Capabilities

None.

## Impact

- Records only: one new decision record, one amendment to an existing one, one index row.
- The `github` peer of this repository stays out until the publication Change is admitted; a mirror
  carries the whole history, which the one-commit start forbids.
- Open for the owner, when the public repository is formed: the account, its name, and the name under
  which the present one is archived.
