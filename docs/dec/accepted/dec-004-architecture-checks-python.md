---
id: DEC-004-architecture-checks-python
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt Import Linter for import-boundary checks (compat must not import core; core must not import extension packages).
supersedes:
superseded_by:
links:

  - openspec/specs/layer-direction/spec.md
  - openspec/specs/package-isolation/spec.md
---

# Python Architecture Checks

- **Last Updated**: 2026-03-22
- **Status**: Accepted
- **Reference map**: [DEC Index](../README.md)

## Summary

- Adopt Import Linter for import-boundary checks (compat must not import core; core must not import
  extension packages).
- Adopt Pyreverse for Mermaid code-structure diagrams.
- Adopt Grimp for ad-hoc import graph analysis and JSON + Mermaid/GraphViz export.
- Adopt Pydeps and Pyan for dependency and call graph exports (DOT-based).
- Adopt Bandit and pip-audit for security and dependency audits (dev-only).
- Adopt docstr-coverage for docstring coverage (replacing interrogate to avoid `py`).
- Keep tooling dev-only and run via repo scripts.

______________________________________________________________________

## Context

- We need architecture boundary checks beyond dependency declarations.
- Mermaid is the standard diagram format for architecture artifacts.

______________________________________________________________________

## Decision

- Adopt Import Linter for import-boundary checks (compat must not import core; core must not import
  extension packages).
- Adopt Pyreverse for Mermaid code-structure diagrams.
- Adopt Grimp for ad-hoc import graph analysis and JSON + Mermaid/GraphViz export.
- Adopt Pydeps and Pyan for dependency and call graph exports (DOT-based).
- Adopt Bandit and pip-audit for security and dependency audits (dev-only).
- Adopt docstr-coverage for docstring coverage (replacing interrogate to avoid `py`).
- Keep tooling dev-only and run via repo scripts.

______________________________________________________________________

## Alternatives Considered

- No competing option was selected as the preferred decision.

______________________________________________________________________

## Consequences

- Import contracts are enforced when running the architecture check.
- Diagram generation becomes reproducible and compatible with existing Mermaid rules.
- Import graphs can be exported for deeper dependency analysis when needed.
- Security and dependency audits are available via repo run scripts.
- Docstring coverage is available via a repo run script.

______________________________________________________________________

## Rollback Plan

- Remove adopted tools from dev dependencies and revert to manual architecture review.

______________________________________________________________________

## Evidence

- Import Linter: <https://github.com/seddonym/import-linter>
- Layer direction spec:
  [`openspec/specs/layer-direction/spec.md`](../../../openspec/specs/layer-direction/spec.md)
- Package isolation spec:
  [`openspec/specs/package-isolation/spec.md`](../../../openspec/specs/package-isolation/spec.md)
