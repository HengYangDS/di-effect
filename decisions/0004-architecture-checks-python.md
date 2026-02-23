# Python Architecture Checks

## Status

Accepted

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
- Keep tooling dev-only and run via repo scripts.

---

## Consequences

- Import contracts are enforced when running the architecture check.
- Diagram generation becomes reproducible and compatible with existing Mermaid rules.
- Import graphs can be exported for deeper dependency analysis when needed.
- Security and dependency audits are available via repo run scripts.
- Docstring coverage is available via a repo run script.
