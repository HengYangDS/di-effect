# Adopt Structurizr for Architecture Modeling

## Date

2026-02-23

## Summary

Adopt Structurizr DSL + CLI as the repo-level architecture modeling tool with Mermaid export.

## Impacted Modules

- specs/
- decisions/
- changes/

## Spec Delta

- `specs/0002-architecture-tooling-structurizr.md`
- `decisions/0002-architecture-tooling-structurizr.md`

## Risks

- Exported diagrams may violate Mermaid label limits without careful review.

## Validation

- Mermaid lint/render checks pass for exported diagrams.

## Migration Notes

- None.
