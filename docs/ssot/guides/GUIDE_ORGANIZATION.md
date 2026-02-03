# Guide Organization Rules

Purpose: Keep guides consistent, navigable, and maintainable.

## Structure and Scope

- Each domain has a single entry point (README.md or 00_02_OVERVIEW.md).
- ADRs are the SSOT for design decisions; guides explain usage and operations.
- Glossary is the SSOT for terminology.
- Code samples live in CODE_EXAMPLES.md or a domain-specific examples/ folder.

## Size and Split Rules

- If a guide exceeds 800 lines or 12 top-level sections, split it into a subdirectory.
- Split by domain boundaries first (e.g., DSL, adapters, governance, runbooks).
- Keep appendices in a single 90_01_APPENDIX.md per domain.

## Naming and Placement

- Use numeric prefixes to enforce order: 00_, 01_, 02_, ..., 90_ for appendices.
- Use clear, stable names: DSL_CORE, METADATA_POLICY, GOVERNANCE_OBSERVABILITY.
- Avoid renaming files unless necessary; add a stub file that links to new locations.

## Registration and Navigation

- Every new guide must be registered in docs/ssot/DOC_REGISTRY.md.
- Every new guide must be listed in guides/README.md.
- Every domain folder must include its own README.md index.
- Include Back links to the parent README.md.

## Cross-Reference Rules

- Link to ADRs for design decisions.
- Link to the glossary for terms introduced in a guide.
- Keep links relative and stable; avoid deep nesting in URLs.

## Update Checklist

- Add new docs to guides/README.md and domain README.
- Update or add stubs for moved files.
- Verify internal references after splits.

Back: [README.md](README.md)
