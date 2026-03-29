---
id: CHG-20260223-architecture-tooling
status: accepted
owner: unassigned
date: 2026-02-23
summary: Adopt LikeC4 CLI as the repo-level architecture modeling tool with Mermaid export and a pinned Node.
links:
  spec: openspec/specs/README.md#architecture-oriented
  decision: docs/dec/accepted/dec-003-architecture-tooling-likec4.md
ssot_refs: []
---

# Adopt LikeC4 for Architecture Modeling

---

## Summary

Adopt LikeC4 CLI as the repo-level architecture modeling tool with Mermaid export and a pinned Node
toolchain. Document Node LTS setup in the runbook for consistent onboarding.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [openspec/specs/](../../../specs)
- openspec/decisions/
- [openspec/changes/](../..)
- [tools/](../../../../tools)
- [scripts/](../../../../scripts)
- [.node-version](../../../../.node-version)
- docs/ssot/guides/reference/runbook-registry.md

---

## Spec Delta

- [OpenSpec architecture-oriented spec group](../../../specs/README.md#architecture-oriented)
- [docs/dec/accepted/dec-003-architecture-tooling-likec4.md](../../../../docs/dec/accepted/dec-003-architecture-tooling-likec4.md)
- Supersedes [docs/dec/accepted/dec-002-architecture-tooling-structurizr.md](../../../../docs/dec/accepted/dec-002-architecture-tooling-structurizr.md)

---

## Risks

- Exported diagrams may violate Mermaid label limits without careful review.
- Node toolchain adds operational overhead for Python-first contributors.

---

## Validation

- Mermaid lint/render checks pass for exported diagrams.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Runbook now includes a Node LTS setup entry aligned with `.node-version` for LikeC4 onboarding.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
