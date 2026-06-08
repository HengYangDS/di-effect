---
id: DEC-003-architecture-tooling-likec4
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-03-08
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Adopt LikeC4 CLI as the active repo-level architecture modeling tool.
supersedes: docs/decisions/dec/archive/dec-002-architecture-tooling-structurizr.md
superseded_by:
links:
---

# DEC-003: Architecture Tooling Baseline (LikeC4)

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-03-08
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Supersedes**: DEC-002
- **Scope**: Architecture modeling | Diagram generation | Tooling configuration
- **Reference map**: [DEC Index](../dec-index.md)

## Summary

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Supersede the older Structurizr baseline in
  [DEC-002](../archive/dec-002-architecture-tooling-structurizr.md).
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in [`tools/likec4/`](../../../../tools/likec4) and runtime state in
  `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by [`.node-version`](../../../../.node-version).

---

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that exports Mermaid without introducing new
  diagram grammars.
- Team workflows require reproducible tooling with pinned versions.

---

## Decision

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in [`tools/likec4/`](../../../../tools/likec4) and runtime state in
  `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by [`.node-version`](../../../../.node-version).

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

- Revert LikeC4 adoption and return to Mermaid-only workflow.

---

## Evidence

- LikeC4 reference: <https://likec4.dev>
- Architecture modeling spec:
  [`openspec/specs/architecture-modeling/spec.md`][contract-architecture-modeling-spec]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                                | Evidence                                              |
| ------- | ---------- | ------------ | ----------------------------------------------- | --------------------------------------------------------------------- | ----------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Make DEC-003 the active replacement for DEC-002 | Changes active ruling while preserving the decision identity.         | [Decision](#decision) + [Consequences](#consequences) |
| 1.0     | 2026-03-22 | Accepted     | Initial LikeC4 architecture tooling record      | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)           |

[contract-architecture-modeling-spec]: ../../../../openspec/specs/architecture-modeling/spec.md
