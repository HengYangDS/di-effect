# Proposal: absorb-design-prep-docs-metadata-control

---

## Why

The remaining docs metadata-control design-prep paths are `collections.toml` and `redirects.toml`.
They require different treatment:

- the retained collection metadata contains useful data-platform navigation hints, but also removes
  current architecture and decision entries and references several missing files;
- the retained redirect metadata is mostly incompatible with current `dev`: most retained redirect
  targets do not exist in the current docs tree.

This change absorbs only the valid collection entries that point at existing current documents,
removes a stale missing collection entry from current metadata, and rejects the retained redirects
variant as evidence-only.

---

## What Changes

In scope:

- Add existing data-platform documents from the retained collection hint into the current
  `data-platform` portal collection.
- Remove the missing quant private-fund agent operating-model path from the current agent
  collection.
- Mark retained `docs/_meta/collections.toml` as absorbed through a partial, validated metadata
  update.
- Mark retained `docs/_meta/redirects.toml` as rejected because its retained route table is not
  valid against current `dev`.
- Refresh DocOS generated metadata artifacts.

Out of scope:

- Copying retained `collections.toml` or `redirects.toml` wholesale.
- Creating missing data-platform or legacy coordination documents.
- Applying retained bulk redirect migrations whose targets are absent from current `dev`.
- Mutating the locked design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=design-prep-docs-metadata-control; reuse=extend; change=docs
  metadata-control design-prep residue closes through validated collection absorption and stale
  redirect rejection; facet:lifecycle=authoring; facet:surface=docs

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/_meta/collections.toml`
  - `docs/_meta/catalog.json`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`
  - OpenSpec archive/live document-lifecycle spec surfaces

- Interfaces, migrations, or operational risks:

  - Current docs routes are unchanged.
  - Portal navigation gains existing data-platform leaves.
  - The `docs_metadata_control` design-prep triage bucket should drop to zero open paths.
