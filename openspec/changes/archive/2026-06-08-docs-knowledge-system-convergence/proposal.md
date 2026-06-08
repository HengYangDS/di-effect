# Proposal: Docs Knowledge System Convergence

---

## Why

The documentation system already has the right kernel: Tao-first judgment, OpenSpec for live change
truth, decision records for durable choices, DocOS metadata for discovery, and archives for
evidence. The remaining problem is not missing information; it is uneven projection. Some entry
surfaces still require readers to infer how rough planning, archived evidence, generated views, API
stubs, and canonical owner documents relate to one another.

This change converges the docs surface around one invariant: documentation is a knowledge
sedimentation system. Rough knowledge may exist, but only one owner surface can guide current action
for a subject; portals, generated reports, archive indexes, and API views must route readers back to
that owner instead of becoming parallel authority.

---

## What Changes

In scope:

- Clarify the docs system purpose, audience model, and progressive disclosure path in existing entry
  surfaces.
- Tighten `docs/planning/` and `docs/planning/archive/` as historical evidence and authority
  routing, not a current-plan authority bucket.
- Clarify `docs/_generated/` as tracked derived projections and `docs/api/` as authored Sphinx API
  reference stubs over package docstrings.
- Align DocOS registry and taxonomy classification for generated documentation projections.
- Keep all changes in existing documents and control-plane inputs unless a machine-checkable
  boundary needs a small classification update.

Out of scope:

- No new documentation platform, portal framework, or lifecycle workflow.
- No new top-level docs directory for drafts, inboxes, workbenches, knowledge bases, or views.
- No relocation of `system/`, `openspec/`, `rules/`, `skills/`, `.config/`, `packages/`,
  `examples/`, `tools/`, or `var/`.
- No authored README inside `docs/_generated/`, because that directory remains generated-output
  storage.
- No forwarding files for old or derived surfaces.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-knowledge-sedimentation-lifecycle; reuse=extend; change=entry,
  planning, archive, generated, and API docs surfaces declare current-authority, derived-view, and
  evidence relations without adding a parallel lifecycle;
  facet:lifecycle=authoring,implementation,validation; facet:surface=docs;
  facet:authority=repo-local; facet:consumer=human,agent,hybrid
- `repo-ontology-governance`: subject=docs-generated-projection-classification; reuse=extend;
  change=DocOS taxonomy and registry classify generated documentation projections as derived
  projection surfaces rather than root canonical documents;
  facet:lifecycle=implementation,validation; facet:surface=docs,schema; facet:authority=derived;
  facet:consumer=human,agent

---

## Impact

- Affected docs and metadata:

  - `docs/README.md`
  - `docs/guides/onboarding/doc-structure.md`
  - `docs/guides/reference/documentation-operating-model.md`
  - `docs/planning/README.md`
  - `docs/portal/README.md`
  - `docs/api/index.rst`
  - `docs/_meta/registry.toml`
  - `docs/_meta/taxonomy.toml`
  - `docs/_meta/collections.toml`
  - `docs/index.rst`

- Interfaces, migrations, or operational risks:

  - Low to medium. The change is documentation and control-plane classification only, but generated
    DocOS artifacts must be refreshed so humans and agents see the same derived metadata.
  - Link, registry, and OpenSpec gates must pass because these surfaces are used as navigation
    entrypoints.
