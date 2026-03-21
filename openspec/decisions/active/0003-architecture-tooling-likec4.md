---
id: DEC-0003-architecture-tooling-likec4
status: accepted
owner: unassigned
date: 2026-03-08
summary: Adopt LikeC4 CLI as the repo-level architecture modeling tool.
supersedes:
superseded_by:
links:
  spec: openspec/specs/active/0003-architecture-tooling-likec4.md
  change:
ssot_refs: []
---

# Architecture Tooling Baseline (LikeC4)

## Summary

- Adopt LikeC4 CLI as the repo-level architecture modeling tool.
- Export diagrams to Mermaid for documentation and review.
- Keep Mermaid 9.1.7 compatible output and existing lint/render gates.
- Keep tool configuration in `tools/likec4` and runtime state in `var/tools/likec4`.
- Baseline Node on the active LTS line as defined by `.node-version`.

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

## Alternatives Considered

- No competing option was selected as the preferred decision.

---

## Consequences

- Architecture modeling becomes explicit and reproducible.
- Tooling adds a lightweight modeling step before complex changes.
- Export output must be reviewed to meet Mermaid label and layout rules.

---

## Rollback Plan

- Revert the implementation linked in `links.change` and restore prior decision defaults.

---

## Evidence

- Decision rationale and validation references are captured in `Context` and linked artifacts.
