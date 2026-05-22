# Proposal: Align Archive Scope Guard Wording

---

## Why

The archive guard now enforces both same-capability live-spec scope and explicit scenario
removal/rename intent. Some current guidance still calls it a retention guard or only mentions
archive-layout validation, which makes the mechanism look narrower than it is.

---

## What Changes

In scope:

- Rename current guidance from live-spec retention guard to live-spec scope and scenario guard.
- Update OpenSpec workflow guidance so closeout runs both archive-layout and live-spec-diff.
- Update the OpenSpec governance skill to route stale archive wrappers to both validation gates.

Out of scope:

- Changing the guard implementation.
- Rewriting archived historical evidence from older changes.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=openspec-archive-closeout-wording; reuse=reuse; change=archive
  closeout names the current live-spec scope and scenario guard precisely
- `openspec-validation`: subject=openspec-validation-policy-wording; reuse=reuse; change=fast policy
  names the current live-spec scope and scenario guard precisely

---

## Impact

- Affected code/tests:

  - `openspec/specs/change-lifecycle/spec.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/changes/README.md`
  - `openspec/changes/template.md`
  - `skills/di-effect-openspec-governance/SKILL.md`

- Interfaces, migrations, or operational risks:

  - No command surface changes.
  - Current guidance now matches the implemented archive validation mechanism.
