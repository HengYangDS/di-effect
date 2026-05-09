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
- Keep tooling dev-only and run via `di-effect ...` command-plane entries.

---

## Context

- We need architecture boundary checks beyond dependency declarations.
- Mermaid is the standard diagram format for architecture artifacts.

---

## Decision

- Adopt Import Linter for import-boundary checks (compat must not import core; core must not import
  extension packages).
- Adopt Pyreverse for Mermaid code-structure diagrams.
- Adopt Grimp for ad-hoc import graph analysis and JSON + Mermaid/GraphViz export.
- Adopt Pydeps and Pyan for dependency and call graph exports (DOT-based).
- Adopt Bandit and pip-audit for security and dependency audits (dev-only).
- Adopt docstr-coverage for docstring coverage (replacing interrogate to avoid `py`).
- Keep tooling dev-only and run via package-owned `di-effect ...` command-plane entries.

---

## Alternatives Considered

- No competing option was selected as the preferred decision.

---

## Consequences

- Import contracts are enforced when running the architecture check.
- Diagram generation becomes reproducible and compatible with existing Mermaid rules.
- Import graphs can be exported for deeper dependency analysis when the relevant scope requires it.
- Security and dependency audits are available through package-owned
  `di-effect repo check quality ...` entries.
- Docstring coverage is available via a repo run script.

---

## Rollback Plan

- Remove adopted tools from dev dependencies and revert to manual architecture review.

---

## Evidence

- Import Linter: <https://github.com/seddonym/import-linter>
- Layer direction spec: [`openspec/specs/layer-direction/spec.md`][ref-1]
- Package isolation spec: [`openspec/specs/package-isolation/spec.md`][ref-2]

[ref-1]: ../../../openspec/specs/layer-direction/spec.md
[ref-2]: ../../../openspec/specs/package-isolation/spec.md
