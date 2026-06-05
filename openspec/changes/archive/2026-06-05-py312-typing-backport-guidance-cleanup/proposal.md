# Proposal: py312-typing-backport-guidance-cleanup

---

## Why

The active portability-import proof now rejects `typing_extensions`, but the ADR template and
accepted ADR constraint blocks still told authors to use `typing_extensions` when a missing typing
surface was admitted by portability authority. That leaves an active authoring path that can
reintroduce retired typing-backport guidance even though the executable import gate has already
closed the lane.

This change removes that guidance from active ADR surfaces and extends the residue-boundary proof so
future active docs cannot preserve the retired typing-backport path as if it were current policy.
Historical archive records and negative tests remain in place as evidence of what is forbidden.

---

## What Changes

In scope:

- Replace active ADR template and accepted ADR constraint guidance with stdlib typing portability
  wording.
- Extend the residue-boundary full-scope scan to include ADR templates.
- Fail active surfaces that recommend `typing_extensions` as an allowed missing-surface backport.
- Preserve archive records, negative-control tests, and forbidden-import policy markers.

Out of scope:

- Removing historical OpenSpec or ADR archive evidence.
- Introducing a future typing-backport allowlist.
- Changing the portability-import proof that already rejects `typing_extensions` imports.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=active-epoch-residue; reuse=extend; change=active decision guidance
  cannot recommend retired typing backports; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected surfaces:

  - ADR template and accepted ADR constraint blocks
  - `di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.residue`

- Validation:

  - focused residue-boundary unit tests
  - full-scope residue-boundary proof
  - retired-term proof
  - OpenSpec validation and archive layout checks
