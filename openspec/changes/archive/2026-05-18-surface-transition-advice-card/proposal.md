# Change: Surface Transition Advice Card

---

## Why

Transition local filesystem apply runs now produce bounded advice artifacts and expose their refs
through workcells and capsules. Humans and agents still need a low-token read surface that resolves
those refs into the next actionable advice row without embedding the full advice artifact into the
workcell itself.

## What Changes

- Add a transition advice-card projection that reads `advice_refs` from the run/workcell payload.
- Project bounded recommendation rows, evidence anchors, replay hints, unsupported-action posture,
  and a selected `next_action`.
- Expose the projection through `di-effect repo transition workcell --advice`.
- Keep advice artifacts as the source of truth; the card is a read-only projection and grants no
  provider execution, persistence, mutation, rollback, block, or auto authority.

## Impact

- Improves human and agent ergonomics for local apply runs.
- Preserves the current current runtime line runtime and provider-neutral safety boundary.
- Does not change the advice artifact schema or workcell/capsule authority.
