# Guide Organization Rules

- **Purpose**: Keep guides consistent, navigable, and maintainable.
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Design Guides Index](README.md)

## Structure and Scope

- Each domain has a single entry point (README.md index; use in-document overview anchors only when
  the domain needs a formal overview).
- ADRs are the SSOT for design decisions; guides explain usage and operations.
- Glossary is the SSOT for terminology.
- Code samples live in code-examples.md or a domain-specific examples/ folder.
- Large guides are split into section folders that share the parent file name (without `.md`). The
  parent file is the entry point and contains the section index.

Guide domains:

- [`reference/`](../reference/README.md): quick reference, cheat sheet, glossary.
- [`design/`](README.md): design style and organization rules.
- [`usage/`](../usage/README.md): code examples, migration, enterprise positioning.
- [`fp/`](../fp/README.md): monad selection and FP boundaries.
- [`data-platform/`](../data-platform/README.md): data platform guide series.

______________________________________________________________________

## Size and Split Rules

- If a guide exceeds 500 lines or 12 top-level sections, split it into a section folder.
- Use the parent file as the index and move sections into `NN_...` files under the folder.
- Split by domain boundaries first (e.g., DSL, adapters, governance, runbooks).
- Keep appendices in a single appendix.md per domain unless it exceeds the size limit.

______________________________________________________________________

## Naming and Placement

- Use numeric prefixes to enforce order within each series container: 01\_, 02\_, ..., 90\_ for
  appendices.
- Avoid double numeric prefixes in file names (avoid `01_01_...`, `04_CONNECTORS/04_01_...`).
- Use clear, stable names: LAYERS_DSL, METADATA_POLICY, GOVERNANCE_OBSERVABILITY.
- Avoid renaming files unless necessary. For registry-driven reorgs, stubs are optional if
  [REGISTRY](../../_meta/registry.toml) and link gates are updated and green.

______________________________________________________________________

## Registration and Navigation

- Every new guide must be registered in
  [docs/operations/registry-guide.md](../../operations/registry-guide.md).
- Every new guide must be listed in [guides/README.md](../README.md).
- Every domain folder must include its own `README.md` index, for example
  [design/README.md](README.md) or [reference/README.md](../reference/README.md).
- Include Back links to the parent `README.md`, for example [Guides - Design](README.md).
- Include a Reference map line in the metadata block; link to the domain map (or use "This document"
  for the map itself).
- For new aspects/domains, add a path prefix row in [REGISTRY](../../_meta/registry.toml)
  (Domain Map) before registering docs.

______________________________________________________________________

## Cross-Reference Rules

- Link to ADRs for design decisions.
- Link to the glossary for terms introduced in a guide.
- Keep links relative and stable; avoid deep nesting in URLs.

______________________________________________________________________

## Update Checklist

- Add new docs to [`guides/README.md`](../README.md) and the relevant domain `README.md`, for
  example [design/README.md](README.md).
- Update or add stubs for moved files.
- Verify internal references after splits.

Back: [Guides - Design](README.md)
