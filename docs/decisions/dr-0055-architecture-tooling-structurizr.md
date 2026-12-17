---
subject: di-effect:decision:architecture-tooling-structurizr
role: decision
state: canonical
decision_id: DR-0055
decision_status: superseded
date: 2026-03-08
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0043
  formerly: DEC-002
  restored_from: 3bdc6e80e:docs/decisions/dec/archive/dec-002-architecture-tooling-structurizr.md
---

# DR-0055: Architecture Tooling Baseline (Structurizr)

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.1
- **Scope**: Architecture modeling | Historical tooling baseline
- **Reference map**: [DEC Index](README.md)

## Summary

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Historical record: adopted Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Superseded by [DEC-003](dr-0043-architecture-tooling-likec4.md); active architecture
  modeling now uses the LikeC4 baseline.

---

## Context

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that can export Mermaid without introducing new
  diagram grammars.
- Any architecture boundary change must remain in ADR/SSOT.

---

## Decision

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Monitor Structurizr vNext and re-evaluate when the consolidated tooling stabilizes.

---

## Alternatives Considered

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- No competing option was selected as the preferred decision.

---

## Consequences

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.

---

## Rollback Plan

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Revert Structurizr adoption and return to Mermaid-only workflow.

---

## Evidence

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

- Structurizr DSL reference: <https://docs.structurizr.com/dsl>
- Architecture modeling spec: `openspec/specs/architecture-modeling/spec.md`

---

## Decision Change Ledger

> Superseded by [DR-0043](dr-0043-architecture-tooling-likec4.md) on 2026-03-08. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                                | Evidence                                                                     |
| ------- | ---------- | ------------ | ----------------------------------------------- | --------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Superseded   | Mark Structurizr baseline superseded by DEC-003 | Transfers current authority to the superseding decision record.       | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial Structurizr architecture tooling record | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                                  |
