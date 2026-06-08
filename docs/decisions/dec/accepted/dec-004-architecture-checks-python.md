---
id: DEC-004-architecture-checks-python
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-03-08
decision_version: 1.1
decision_changed: 2026-05-12
record_reviewed: 2026-05-13
summary: Adopt Import Linter for import-boundary checks (compat must not import core; core must not import extension packages).
supersedes:
superseded_by:
links:
---

# DEC-004: Python Architecture Checks

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-03-08
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-05-12
- **Record Review Date**: 2026-05-13
- **Scope**: Python architecture checks | Import boundaries | Quality tooling
- **Reference map**: [DEC Index](../dec-index.md)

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
- Docstring coverage is available through `di-effect repo check quality docstr-coverage`.

---

## Rollback Plan

- Remove adopted tools from dev dependencies and revert to manual architecture review.

---

## Evidence

- Import Linter: <https://github.com/seddonym/import-linter>
- Layer direction spec: [`openspec/specs/layer-direction/spec.md`][contract-layer-direction-spec]
- Package isolation spec:
  [`openspec/specs/package-isolation/spec.md`][contract-package-isolation-spec]

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                              | Impact                                                                | Evidence                                                        |
| ------- | ---------- | ------------ | -------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------- |
| 1.1     | 2026-05-12 | Amended      | Normalize DEC metadata and command reference | Changes active ruling while preserving the decision identity.         | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-03-22 | Accepted     | Initial Python architecture checks record    | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                     |

[contract-layer-direction-spec]: ../../../../openspec/specs/layer-direction/spec.md
[contract-package-isolation-spec]: ../../../../openspec/specs/package-isolation/spec.md
