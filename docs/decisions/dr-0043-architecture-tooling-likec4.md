---
subject: di-effect:decision:architecture-tooling-likec4
role: decision
state: canonical
decision_id: DR-0043
decision_status: superseded
date: 2026-03-08
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  supersedes: DR-0055
  superseded_by: DR-0049
  formerly: DEC-003
  restored_from: 987f9783a:docs/decisions/dec/accepted/dec-003-architecture-tooling-likec4.md
---

# DR-0043: Architecture Tooling Baseline (LikeC4)

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Supersedes**: DEC-002
- **Scope**: Architecture modeling | Diagram generation | Tooling configuration
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Supersede the older Structurizr baseline in
  [DEC-002](dr-0055-architecture-tooling-structurizr.md).
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in `tools/likec4/` and runtime state in
  `var/tools/likec4`.
- Require Node 26+ through LikeC4 package metadata and hosted CI configuration.

---

## Context

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that exports Mermaid without introducing new
  diagram grammars.
- Team workflows require reproducible tooling with pinned versions.

---

## Decision

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in `tools/likec4/` and runtime state in
  `var/tools/likec4`.
- Require Node 26+ through LikeC4 package metadata and hosted CI configuration.

---

## Alternatives Considered

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- No competing option was selected as the preferred decision.

---

## Consequences

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.

---

## Rollback Plan

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- Revert LikeC4 adoption and return to Mermaid-only workflow.

---

## Evidence

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- LikeC4 reference: <https://likec4.dev>
- Architecture modeling spec:
  `openspec/specs/architecture-modeling/spec.md`

---

## Decision Change Ledger

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                                | Evidence                                              |
| ------- | ---------- | ------------ | ----------------------------------------------- | --------------------------------------------------------------------- | ----------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Make DEC-003 the active replacement for DEC-002 | Changes active ruling while preserving the decision identity.         | [Decision](#decision) + [Consequences](#consequences) |
| 1.0     | 2026-03-22 | Accepted     | Initial LikeC4 architecture tooling record      | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)           |
