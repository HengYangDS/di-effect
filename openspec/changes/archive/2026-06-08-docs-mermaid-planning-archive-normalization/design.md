# Design: Docs Mermaid And Planning Archive Normalization

---

## Context

DocOS already treats `docs/` as authored document truth, `docs/_generated/` as tracked generated
views, and `var/artifacts/docs/html/` as runtime Sphinx output. The repository also already governs
document naming, registry identity, redirects, and archive freshness through `document-lifecycle`.

The current change uses that existing owner model. It fixes Mermaid publication and planning archive
naming without adding a new docs authority plane.

---

## Goals / Non-Goals

**Goals:**

- Make Sphinx HTML render Mermaid as static SVG artifacts.
- Keep Mermaid configuration under tracked repository config and allow an explicit command override.
- Flatten planning archive evidence into one registered-series collection.
- Preserve historical link compatibility through DocOS redirect metadata.
- Regenerate DocOS control artifacts from their existing owners.

**Non-Goals:**

- Create a second generated docs root.
- Preserve old archive subdirectories as physical compatibility shells.
- Add browser-side Mermaid hydration or CDN dependency as the canonical rendering path.
- Promote planning archive records back into active execution authority.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/` active change lifecycle.
  - `openspec/specs/document-lifecycle/spec.md` as the live capability owner.

- Repo-local extensions retained:

  - DocOS registry, redirect, catalog, fact-ledger, and toctree generation.
  - Sphinx/MyST build configuration in `docs/conf.py`.
  - Repository markdown and documentation gates exposed through `di-effect docs ...`.

- Rejected parallel workflow:

  - A standalone docs-rendering capability or second archive index was rejected because the existing
    document lifecycle owner already governs published docs artifacts, naming, registry identity,
    redirects, and historical archive posture.

---

## Decisions

- Render Mermaid through `sphinxcontrib-mermaid` build-time SVG output. This keeps the mature Sphinx
  integration and replaces browser hydration with static artifacts.
- Resolve Mermaid CLI through `DI_EFFECT_DOCS_MERMAID_CMD`, then `mmdc`, then the pinned `npx`
  fallback. This preserves local override without making the docs config a package manager.
- Reuse `.config/lint/markdown/mermaid.json` and `.config/lint/markdown/mermaid.puppeteer.json` as
  Mermaid render configuration. This keeps diagram policy in the existing lint/config plane.
- Keep `docs/planning/archive/` flat and use `series-ordinal-slug.md` filenames. The series prefix
  carries the historical packet family; the ordinal carries scan order inside that family.
- Preserve old planning archive paths only in `docs/_meta/redirects.toml`. Physical redirect files
  would add non-authoritative documents and reintroduce duplicate surfaces.

---

## Risks / Trade-offs

- Mermaid CLI can be slow on a cold build: the fallback is deterministic, and focused tests cover
  command selection without requiring a full site build every time.
- Flattening archive paths creates a large rename diff: redirect metadata and registry regeneration
  keep historical identity and discoverability.
- SVG output changes published HTML shape: the desired output is explicit `<object ... svg>`
  content, validated against representative pages and generated image counts.

---

## Migration Plan

- Update `docs/conf.py` to configure static Mermaid SVG rendering.
- Rename planning archive files to the registered-series archive pattern and remove empty archive
  subdirectories.
- Update redirect metadata, registry-derived artifacts, generated navigation, and semantic links.
- Run docs build, DocOS sync/check gates, OpenSpec gates, focused Python tests, and final diff
  hygiene before task closeout.

---

## Open Questions

- None.
