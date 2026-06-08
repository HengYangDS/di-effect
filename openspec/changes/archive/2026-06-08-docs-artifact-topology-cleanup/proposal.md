# Proposal: Clean docs artifact topology

---

## Why

The docs tree still carries Sphinx-era empty shell directories and local residue:

- `docs/_static/.gitkeep` and `docs/_templates/.gitkeep` preserve directories with no content.
- Local `docs/_build/` can exist as an empty ignored output root even though canonical docs outputs
  live under `var/artifacts/docs/`.
- Sphinx rebuilds do not remove stale files from `var/artifacts/docs/html/`, so removed docs can
  remain visible in the generated site.

This weakens the intended split between authored docs, tracked generated views, and runtime
artifacts.

## What Changes

In scope:

- Remove empty Sphinx static/template placeholder directories from tracked docs.
- Keep docs runtime output under `var/artifacts/docs/` and clean the default Sphinx output before
  rebuilding.
- Reject docs build output paths inside the docs source tree.
- Treat `docs/_build`, `docs/_static`, and `docs/_templates` as artifact residue unless a future
  change gives them real content and explicit config authority.
- Preserve `docs/_generated` as the tracked generated-view surface and `docs/_meta` as the DocOS
  control surface.

Out of scope:

- Moving or deleting `docs/_generated` or `docs/_meta`.
- Replacing Sphinx or the existing `di-effect docs build` command surface.
- Introducing a separate docs cleanup command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docs-artifact-topology-boundary; reuse=extend; change=Docs builds
  keep authored docs, tracked generated views, and runtime artifacts in distinct physical owners;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local
