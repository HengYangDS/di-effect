---
id: DEC-002-architecture-tooling-structurizr
kind: DEC
status: superseded
owner: architecture-committee
date: 2026-03-08
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Historical Structurizr modeling baseline superseded by the LikeC4 architecture modeling decision.
supersedes:
superseded_by: docs/decisions/dec/accepted/dec-003-architecture-tooling-likec4.md
links:
---

# DEC-002: Architecture Tooling Baseline (Structurizr)

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Superseded
- **Decision Date**: 2026-03-08
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Superseded By**: DEC-003
- **Scope**: Architecture modeling | Historical tooling baseline
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- Historical record: adopted Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Superseded by [DEC-003](../accepted/dec-003-architecture-tooling-likec4.md); active architecture
  modeling now uses the LikeC4 baseline.

---

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that can export Mermaid without introducing new
  diagram grammars.
- Any architecture boundary change must remain in ADR/SSOT.

---

## Decision

- Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Monitor Structurizr vNext and re-evaluate when the consolidated tooling stabilizes.

---

## Alternatives Considered

- No competing option was selected as the preferred decision.

---

## Consequences

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.

---

## Rollback Plan

- Revert Structurizr adoption and return to Mermaid-only workflow.

---

## Evidence

- Structurizr DSL reference: <https://docs.structurizr.com/dsl>
- Architecture modeling spec: [`openspec/specs/architecture-modeling/spec.md`][ref-1]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                                | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------- | --------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Mark Structurizr baseline superseded by DEC-003 | Transfers current authority to the superseding decision record.       | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial Structurizr architecture tooling record | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                                  |

[ref-1]: ../../../../openspec/specs/architecture-modeling/spec.md
