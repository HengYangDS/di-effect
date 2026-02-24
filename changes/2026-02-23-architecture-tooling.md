# Adopt LikeC4 for Architecture Modeling

## Date

2026-02-23

---

## Summary

Adopt LikeC4 CLI as the repo-level architecture modeling tool with Mermaid export and a pinned Node
toolchain. Document Node LTS setup in the runbook for consistent onboarding.

---

## Impacted Modules

- specs/
- decisions/
- changes/
- tools/
- scripts/
- .node-version
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md

---

## Spec Delta

- `specs/0003-architecture-tooling-likec4.md`
- `decisions/0003-architecture-tooling-likec4.md`
- Supersedes `specs/0002-architecture-tooling-structurizr.md`
- Supersedes `decisions/0002-architecture-tooling-structurizr.md`

---

## Risks

- Exported diagrams may violate Mermaid label limits without careful review.
- Node toolchain adds operational overhead for Python-first contributors.

---

## Validation

- Mermaid lint/render checks pass for exported diagrams.

---

## Migration Notes

- Runbook now includes a Node LTS setup entry aligned with `.node-version` for LikeC4 onboarding.
