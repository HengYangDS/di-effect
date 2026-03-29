# Proposal: Enforce OpenSpec Routing Metadata

---

## Why

The repository now documents `primary invariant` and `sub-capability` routing, but active
change proposals can still omit that metadata without failing any gate. That leaves the
most important MECE decision at exactly the stage where ambiguity is highest: proposal
authoring.

---

## What Changes

In scope:

- require structured routing metadata in active change proposal capability bullets;
- enforce that contract in the direct OpenSpec completeness gate;
- align templates and guidance with the machine-checkable proposal format.

Out of scope:

- changing official OpenSpec artifact locations or lifecycle semantics;
- introducing new top-level capabilities;
- validating archived historical proposals against the new active-change contract.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=taxonomy routing contract; via=taxonomy-governance;
  change=active change proposals must encode routing metadata explicitly.

- `quality`: primary invariant=repo-local OpenSpec validation behavior; via=openspec-validation;
  change=the completeness gate must fail active proposals that omit routing metadata.

---

## Impact

- Affected code/tests:

  - [scripts/checks/check_openspec_change_completeness.py](../../../../scripts/checks/check_openspec_change_completeness.py)
  - [tests/unit/scripts/test_check_openspec_change_completeness.py](../../../../tests/unit/scripts/test_check_openspec_change_completeness.py)
  - [openspec/config.yaml](../../../config.yaml)
  - [openspec/changes/README.md](../../README.md)
  - [openspec/changes/template.md](../../template.md)
  - [openspec/specs/README.md](../../../specs/README.md)

- Risks or migrations:

  - future active changes must use the structured capability bullet format.
