# Tasks: Mine Skill Opportunity Evidence

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-05-20

---

## Change Preparation

- [x] 0.1 Confirm existing `skill-scan` detects structural portfolio drift but not new skill
  opportunities from retained evidence.
- [x] 0.2 Select `agent-surface-contracts` as the live capability owner for tracked skill discovery
  and activation surfaces.

---

## Implementation

- [x] 1.1 Add a dedicated skill evidence miner for bounded local evidence inputs.
- [x] 1.2 Wire evidence-backed rows into `di-effect repo opportunity skill-scan`.
- [x] 1.3 Preserve activation contracts as the path coverage SSOT.
- [x] 1.4 Document evidence-mining semantics in `di-effect-skill-evolution-ops`.

---

## Validation

- [x] 2.1 Add tests for unknown `$skill` evidence and repeated uncovered path evidence.
- [x] 2.2 Run targeted opportunity, skill activation, docs, and policy validation gates.
