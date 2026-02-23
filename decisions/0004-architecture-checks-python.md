# Python Architecture Checks

## Status

Accepted

---

## Context

- We need architecture boundary checks beyond dependency declarations.
- Mermaid is the standard diagram format for architecture artifacts.

---

## Decision

- Adopt Import Linter for import-boundary checks (initial contract: compat must not import core).
- Adopt Pyreverse for Mermaid code-structure diagrams.
- Keep tooling dev-only and run via repo scripts.

---

## Consequences

- A new import contract is enforced when running the architecture check.
- Diagram generation becomes reproducible and compatible with existing Mermaid rules.
