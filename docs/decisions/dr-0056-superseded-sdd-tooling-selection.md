---
subject: di-effect:decision:superseded-sdd-tooling-selection
role: decision
state: canonical
decision_id: DR-0056
decision_status: superseded
date: 2026-02-23
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0045
  formerly: DEC-005
  restored_from: 3bdc6e80e:docs/decisions/dec/archive/dec-005-superseded-sdd-tooling-selection.md
---

# DR-0056: Historical SDD Tooling Selection

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Scope**: Historical SDD tooling selection | Archive
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

This record is kept only for audit continuity. It is superseded and has no active effect.

---

## Context

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

An earlier selection was recorded before the current toolchain contract stabilized.

---

## Decision

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

This decision is superseded by [DEC-008: OpenSpec-Only SDD Toolchain][ref-1]. Active workflows must
follow the current spec workflow.

---

## Consequences

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

1. This document remains archive-only and must not be referenced as active policy.
1. Any new implementation work must reference
   [DEC-008](dr-0045-openspec-only-sdd-toolchain.md) instead.

---

## Evidence

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

- Superseded by: [DEC-008: OpenSpec-Only SDD Toolchain][ref-2]
- Current workflow: Spec Workflow

---

## Decision Change Ledger

> Superseded by [DR-0045](dr-0045-openspec-only-sdd-toolchain.md) on 2026-03-21. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                       | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Normalize DEC metadata and versioning | Transfers current authority to the superseding decision record.       | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial archive record                | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |

[ref-1]: dr-0045-openspec-only-sdd-toolchain.md
[ref-2]: dr-0045-openspec-only-sdd-toolchain.md
