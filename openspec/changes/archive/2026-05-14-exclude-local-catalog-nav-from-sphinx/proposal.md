# Proposal: Exclude local catalog nav from Sphinx

---

## Why

Docs checks should not produce Sphinx warnings because of ignored local generated artifacts. A stale
`docs/_generated/catalog_nav.rst` caused linkcheck to report hundreds of warnings for retired paths
even though the repository-tracked catalog and docs registry were current.

## What Changes

In scope:

- Exclude `_generated/catalog_nav.rst` from Sphinx source scanning.
- Add a focused docs config regression test for the exclusion.

Out of scope:

- Removing tracked generated docs from Sphinx.
- Changing the `di-effect docs artifacts toctree` command.
- Restoring retired research study paths.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=sphinx-local-generated-artifact-scope; reuse=extend; change=Sphinx
  docs builds exclude ignored local-only generated catalog navigation artifacts while preserving
  tracked generated documentation coverage; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local
