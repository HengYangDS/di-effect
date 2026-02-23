# Adopt LikeC4 for Architecture Modeling

## Date

2026-02-23

---

## Summary

Adopt LikeC4 CLI as the repo-level architecture modeling tool with Mermaid export and a pinned Node
toolchain.

---

## Impacted Modules

- specs/
- decisions/
- changes/
- tools/
- scripts/
- .node-version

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

- None.
