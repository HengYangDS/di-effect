# Guide Organization Rules

- **Purpose**: Keep guides consistent, navigable, and maintainable.
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

## Structure and Scope

- Each domain has a single entry point (README.md index; use 00_INTRO/02_OVERVIEW.md only when the domain needs a formal overview).
- ADRs are the SSOT for design decisions; guides explain usage and operations.
- Glossary is the SSOT for terminology.
- Code samples live in 01_CODE_EXAMPLES.md or a domain-specific examples/ folder.

Guide domains:

- `reference/`: quick reference, cheat sheet, glossary.
- `design/`: design style and organization rules.
- `usage/`: code examples, migration, enterprise positioning.
- `fp/`: monad selection and FP boundaries.
- `data-platform/`: data platform guide series.

______________________________________________________________________

## Size and Split Rules

- If a guide exceeds 800 lines or 12 top-level sections, split it into a subdirectory.
- Split by domain boundaries first (e.g., DSL, adapters, governance, runbooks).
- Keep appendices in a single 90_APPENDIX.md per domain.

______________________________________________________________________

## Naming and Placement

- Use numeric prefixes to enforce order within each series container: 01\_, 02\_, ..., 90\_ for appendices.
- Avoid double numeric prefixes in file names (avoid `01_01_...`, `04_CONNECTORS/04_01_...`).
- Use clear, stable names: LAYERS_DSL, METADATA_POLICY, GOVERNANCE_OBSERVABILITY.
- Avoid renaming files unless necessary. For registry-driven reorgs, stubs are optional if REGISTRY and link gates are updated and green.

______________________________________________________________________

## Registration and Navigation

- Every new guide must be registered in docs/ssot/REGISTRY.md.
- Every new guide must be listed in guides/README.md.
- Every domain folder must include its own README.md index.
- Include Back links to the parent README.md.
- Include a Reference map line in the metadata block; link to the data-platform overview (or self for the map).
- For new aspects/domains, add a path prefix row in REGISTRY (Domain Map) before registering docs.

______________________________________________________________________

## Cross-Reference Rules

- Link to ADRs for design decisions.
- Link to the glossary for terms introduced in a guide.
- Keep links relative and stable; avoid deep nesting in URLs.

______________________________________________________________________

## Update Checklist

- Add new docs to guides/README.md and domain README.
- Update or add stubs for moved files.
- Verify internal references after splits.

Back: [README.md](README.md)
