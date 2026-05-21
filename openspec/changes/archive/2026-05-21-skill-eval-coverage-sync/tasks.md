# Tasks: Add Skill Eval Coverage Sync

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-21

---

## Change Preparation

- [x] 0.1 Keep `skill-eval` as the coverage posture SSOT and add only a projection command.

---

## Implementation

- [x] 1.1 Add a pure eval coverage task projection builder.
- [x] 1.2 Add `di-effect repo opportunity skill-eval-sync` with apply/check semantics.
- [x] 1.3 Register the command-plane command and canonical artifact path.
- [x] 1.4 Document the boundary between `skill-sync` and `skill-eval-sync`.
- [x] 1.5 Add OpenSpec delta for eval coverage task projection.

---

## Validation

- [x] 2.1 Add focused unit coverage for coverage finding projection.
- [x] 2.2 Run focused skill, docs, OpenSpec, layout, import, and policy checks.
