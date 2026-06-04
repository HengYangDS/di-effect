# Proposal: Pre-Push DocOS Registry Quality Sync

---

## Why

Protected branch publication failed because the composed local `dev` candidate contained generated
projection drift that narrower task gates did not see in isolation:

- `docs/_meta/registry.toml`
- `docs/operations/registry-guide.md`
- `docs/_meta/catalog.json`
- `docs/_generated/all_docs.rst`
- `docs/_generated/quality_tooling_inventory.md`

Those files are derived surfaces, not hand-authored truth. They must be regenerated from the
existing DocOS and quality inventory command plane before `dev` and `master` publication.

## What Changes

- Regenerate DocOS registry, registry guide, catalog, and all-docs toctree projections from the
  current documentation corpus.
- Regenerate the quality tooling inventory after command-surface convergence changed the covered
  surface count.
- Normalize the live OpenSpec specs README reference break exposed by docs fast while preserving a
  semantic reference key.
- Record the publication-gate closure shape in live specifications so future full-policy failures
  remain tied to the existing generated-artifact checks.

## Non-Goals

- No new DocOS authority layer.
- No manual editing of generated projections.
- No change to quality inventory coverage semantics.
- No broad documentation rewrite.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-registry-publication-sync; reuse=extend; change=full policy
  requires DocOS registry, catalog, guide, and toctree projections to match the current governed
  documentation corpus before protected branch publication.
- `proof-baseline`: subject=quality-inventory-publication-sync; reuse=extend; change=full policy
  requires quality tooling inventory projections to match the current command and proof surface
  graph before protected branch publication.
