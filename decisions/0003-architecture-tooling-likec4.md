# Architecture Tooling Baseline (LikeC4)

## Status

Accepted

---

## Context

- Mermaid is the standard diagram format in this repo.
- We need an explicit architecture modeling tool that exports Mermaid without introducing new
  diagram grammars.
- Team workflows require reproducible tooling with pinned versions.

---

## Decision

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in `tools/likec4` and runtime state in `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by `.node-version`.

---

## Consequences

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.
