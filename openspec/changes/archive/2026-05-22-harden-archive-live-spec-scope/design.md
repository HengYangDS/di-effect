# Design: Harden Archive Live-Spec Scope

---

## Decision

Reuse `di-effect repo openspec check live-spec-diff` as the single guard surface. The command already
runs after successful official archive through the repo command plane, participates in fast policy,
and is present in promotion readiness. Extending that command keeps archive validation in one place
instead of adding a parallel archive-specific checker.

The guard compares changed live spec paths to changed delta spec paths by capability name:

- `openspec/specs/<capability>/spec.md`
- `openspec/changes/**/specs/<capability>/spec.md`

If a live capability changes without a same-capability changed delta, the guard fails. The existing
REMOVED/RENAMED heading check remains responsible for scenario-deletion intent.

---

## Boundaries

- The guard does not interpret official OpenSpec merge semantics.
- The guard does not require a delta for non-spec docs or tooling-only archive moves.
- The guard accepts archived delta paths because official archive moves active deltas under
  `openspec/changes/archive/`.

---

## Proof

- Focused unit tests cover unmatched and matched capability scope.
- Existing live-spec deletion tests continue to cover explicit removal or rename intent.
- Skill proof now includes `di-effect repo openspec check live-spec-diff` in archive closure.
