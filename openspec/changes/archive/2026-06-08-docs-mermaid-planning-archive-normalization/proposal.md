# Proposal: Docs Mermaid And Planning Archive Normalization

---

## Why

Sphinx HTML artifacts rendered Mermaid diagrams through a browser-side path that could leave
published pages without reliable diagram rendering. The docs build needs a deterministic static
artifact path so humans and agents inspect the same HTML output without depending on a CDN script or
runtime Mermaid hydration.

The planning archive also carried mixed filename shapes and nested historical packet directories.
That made archive evidence harder to scan, register, redirect, and reason about as one historical
collection.

---

## What Changes

In scope:

- Render Mermaid diagrams as build-time SVG artifacts in the Sphinx HTML site.
- Normalize `docs/planning/archive/` to a flat registered-series filename shape.
- Preserve historical paths through redirect metadata and registry identity rather than physical
  redirect files.
- Keep DocOS registry, catalog, fact ledger, generated nav, and semantic-link normalization aligned
  with the renamed archive paths.

Out of scope:

- Adding a new documentation authority surface or parallel rendering framework.
- Changing authored Mermaid diagram semantics.
- Reclassifying archived planning packets as current execution authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docs-published-artifact-and-planning-archive-integrity;
  reuse=extend; change=extend governed document lifecycle with static Mermaid SVG publication and
  registered planning archive series naming; facet:lifecycle=validation,archive; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/conf.py`
  - `docs/_meta/redirects.toml`
  - `docs/_meta/registry.toml`
  - `docs/planning/archive/`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/render.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/semantic_links.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/archive_candidate_queue.py
    ```

  - `tests/unit/di_effect_tooling/docs/test_registry_sync.py`
  - `tests/unit/di_effect_tooling/docs/normalize/test_semantic_links.py`
  - `tests/unit/di_effect_tooling/repo/docs/runtime/test_conf.py`

- Interfaces, migrations, or operational risks:

  - Builders need Mermaid CLI availability through `mmdc`, `DI_EFFECT_DOCS_MERMAID_CMD`, or the
    repository-configured `npx @mermaid-js/mermaid-cli` fallback.
  - Historical links rely on `docs/_meta/redirects.toml` rather than retained redirect shell files.
