---
id: DEC-003-architecture-tooling-likec4
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt LikeC4 CLI as the repo-level architecture modeling tool.
supersedes:
superseded_by:
links:

  - openspec/specs/architecture-modeling/spec.md
---

# Architecture Tooling Baseline (LikeC4)

- **Last Updated**: 2026-03-22
- **Status**: Accepted
- **Reference map**: [DEC Index](../README.md)

## Summary

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in [`tools/likec4/`](../../../tools/likec4/) and runtime state in
  `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by [`.node-version`](../../../.node-version).

______________________________________________________________________

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that exports Mermaid without introducing new
  diagram grammars.
- Team workflows require reproducible tooling with pinned versions.

______________________________________________________________________

## Decision

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in [`tools/likec4/`](../../../tools/likec4/) and runtime state in
  `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by [`.node-version`](../../../.node-version).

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

- Revert LikeC4 adoption and return to Mermaid-only workflow.

______________________________________________________________________

## Evidence

- LikeC4 reference: <https://likec4.dev>
- Architecture modeling spec:
  [`openspec/specs/architecture-modeling/spec.md`](../../../openspec/specs/architecture-modeling/spec.md)
