# Proposal: Pre-Push Docs Toctree Sync

---

## Why

Protected branch publication reached the full documentation policy lane and found the tracked docs
toctree projection out of date. The generated `docs/_generated/all_docs.rst` file must be refreshed
from the current documentation corpus before remote branch publication.

## What Changes

- Regenerate `docs/_generated/all_docs.rst` with `di-effect docs toctree`.
- Record the publication-gate regression shape in the document lifecycle spec.

## Non-Goals

- No change to documentation content or registry semantics.
- No change to Sphinx configuration.
- No new generated artifact authority.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=prepush-docs-toctree-sync; reuse=extend; change=full docs policy
  requires the tracked all-docs toctree projection to stay synchronized before protected branch
  publication.
