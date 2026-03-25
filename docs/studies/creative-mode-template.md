---
orphan: true
---

# Creative Mode Template

- **Status**: Template
- **Last Updated**: 2026-03-24
- **Reference map**: [Research Index](README.md)

This template records creative exploration while keeping convergence requirements explicit.

---

## Purpose

- Capture divergent ideas without polluting SSOT.
- Preserve evidence needed to converge on a single design.
- Make rollback and risk visible before implementation.

---

## Creative Charter (Template)

```text
Objective:
Scope (paths/packages):
Non-goals:
SSOT/ADR references:
Invariants (must not break):
Evidence tag:
```

---

## Option Card (Template)

```text
Option ID:
Summary:
Why this is creative:
Benefits:
Costs:
Risks:
Rollback:
```

---

## Responsibility Lattice (Template)

- Module: Responsibility: Dependencies: Migration notes:

---

## Convergence Checklist

- SSOT/ADR updated before code when contracts change.
- DRY/SOLID/MECE deltas are explicit and justified.
- Policy + test gates run after convergence.
- Evidence archived under `var/evidence/<tag>/`.

---

## Convergence Metrics (Default)

- Export surface does not grow unless a chartered gain is stated.
- Module size remains within soft thresholds for its category.
- Dependency depth \<= 4 and first-party dependencies \<= 3 per module.
