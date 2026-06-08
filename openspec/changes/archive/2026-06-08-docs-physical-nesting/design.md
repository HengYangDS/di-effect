# Design: Docs Physical Nesting

---

## Context

The previous planning archive normalization moved historical documents into `docs/planning/archive/`
and encoded packet family through file prefixes such as `co`, `eco`, and `ir`. That avoided
duplicate historical views, but it left a large flat directory.

The better invariant is split authority: directories express physical family grouping, and filenames
express stable document identity inside the family.

---

## Goals / Non-Goals

**Goals:**

- Keep one canonical path for each archived planning document.
- Preserve every registered document id and archival metadata entry.
- Keep compatibility in `docs/_meta/redirects.toml`, not through duplicate files.
- Leave `docs/planning/archive/` without direct flat Markdown files.

**Non-Goals:**

- No directory README files just to make directories visible.
- No `.gitkeep` placeholders.
- No forwarding or compatibility document shells.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/specs/document-lifecycle/spec.md`
  - official OpenSpec change lifecycle commands

- Repo-local extensions retained:

  - DocOS registry and generated catalog/fact ledger artifacts
  - semantic-link normalization and redirect resolution
  - archive-candidate queue dry-run checks

- Rejected parallel workflow:

  - A second archive view is rejected because it would duplicate historical truth. Compatibility
    belongs in redirect metadata only.

---

## Decisions

- Use five concrete series directories: `cutover`, `documentation`, `ecosystem`,
  `information-architecture`, and `ir-execution`; these correspond to existing series prefixes and
  add no new semantic family.
- Keep filenames unchanged after the directory move, so DocOS identity remains visible and registry
  updates are path-only.
- Keep archived OpenSpec change records historical. Current live specs and generated artifacts
  reflect the new canonical path.

---

## Risks / Trade-offs

- Redirect metadata grows because the existing prefix redirect mechanism cannot safely map filename
  prefixes such as `co-*` to directory families. The explicit entries are temporary compatibility
  ledger rows and avoid changing redirect semantics.
- Some generated docs may reorder when regenerated. Validation must check registry, toctree, and
  semantic-link outputs together.

---

## Migration Plan

- Move archive Markdown files by existing series prefix into concrete family directories.
- Update current references, registry entries, queue checks, policy markers, and semantic-link
  fixtures to nested paths.
- Add redirects from every old flat path to its nested canonical path.
- Regenerate DocOS artifacts and run focused docs/OpenSpec validation.

---

## Open Questions

- None.
