# Architecture Tooling Baseline (Structurizr)

## Status

Superseded (see `decisions/0003-architecture-tooling-likec4.md`)

---

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that can export Mermaid without introducing new
  diagram grammars.
- Any architecture boundary change must remain in ADR/SSOT.

---

## Decision

- Adopt Structurizr DSL + Structurizr CLI for repo-level architecture modeling.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Monitor Structurizr vNext and re-evaluate when the consolidated tooling stabilizes.

---

## Consequences

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.
