---
id: DEC-002-architecture-tooling-structurizr
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
supersedes:
superseded_by:
links:

  - openspec/specs/architecture-modeling/spec.md
---

# Architecture Tooling Baseline (Structurizr)

- **Last Updated**: 2026-03-22
- **Status**: Accepted
- **Reference map**: [DEC Index](../README.md)

## Summary

- Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Monitor Structurizr vNext and re-evaluate when the consolidated tooling stabilizes.

______________________________________________________________________

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that can export Mermaid without introducing new
  diagram grammars.
- Any architecture boundary change must remain in ADR/SSOT.

______________________________________________________________________

## Decision

- Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Monitor Structurizr vNext and re-evaluate when the consolidated tooling stabilizes.

______________________________________________________________________

## Alternatives Considered

- No competing option was selected as the preferred decision.

______________________________________________________________________

## Consequences

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.

______________________________________________________________________

## Rollback Plan

- Revert Structurizr adoption and return to Mermaid-only workflow.

______________________________________________________________________

## Evidence

- Structurizr DSL reference: <https://docs.structurizr.com/dsl>
- Architecture modeling spec:
  [`openspec/specs/architecture-modeling/spec.md`](../../../openspec/specs/architecture-modeling/spec.md)
