---
id: DEC-005-superseded-sdd-tooling-selection
kind: DEC
status: superseded
owner: architecture-committee
date: 2026-02-23
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Historical SDD tooling selection retained only for audit traceability.
supersedes:
superseded_by: docs/decisions/dec/accepted/dec-008-openspec-only-sdd-toolchain.md
links:
  spec: openspec/specs/official-surface-reuse/spec.md
---

# DEC-005: Historical SDD Tooling Selection

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Superseded
- **Decision Date**: 2026-02-23
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Superseded By**: DEC-008
- **Scope**: Historical SDD tooling selection | Archive
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

This record is kept only for audit continuity. It is superseded and has no active effect.

---

## Context

An earlier selection was recorded before the current toolchain contract stabilized.

---

## Decision

This decision is superseded by [DEC-008: OpenSpec-Only SDD Toolchain][ref-1]. Active workflows must
follow the current [spec workflow](../../../guides/reference/spec-workflow.md).

---

## Consequences

1. This document remains archive-only and must not be referenced as active policy.
1. Any new implementation work must reference
   [DEC-008](../accepted/dec-008-openspec-only-sdd-toolchain.md) instead.

---

## Evidence

- Superseded by: [DEC-008: OpenSpec-Only SDD Toolchain][ref-2]
- Current workflow: [Spec Workflow](../../../guides/reference/spec-workflow.md)

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                       | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Normalize DEC metadata and versioning | Transfers current authority to the superseding decision record.       | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial archive record                | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |

[ref-1]: ../accepted/dec-008-openspec-only-sdd-toolchain.md
[ref-2]: ../accepted/dec-008-openspec-only-sdd-toolchain.md
