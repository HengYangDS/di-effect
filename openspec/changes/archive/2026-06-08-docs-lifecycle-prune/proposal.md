# Proposal: Docs Lifecycle Prune

---

## Why

The docs knowledge-system convergence established the right model: documentation is a relation-first
sedimentation system, and current action must route to one owning surface. The remaining problem is
lifecycle residue. Some historical documents still sit beside current authority, some redirect
entries point at paths that no longer exist, and the next cleanup pass needs a factual ledger
instead of another ad hoc scan.

This change removes low-value historical residue, trims stale redirect compatibility entries, and
publishes a compact debt ledger for the remaining structural findings. The goal is not a
directory-first rewrite. The goal is to keep current navigation small while preserving evidence that
still explains authority.

---

## What Changes

In scope:

- Delete historical documentation that is only a sealed obsolete template and no longer serves as
  evidence for current authority.
- Keep high-value historical evidence records that explain current non-cadence operations.
- Correct redirect entries whose compatibility source still matters but whose target moved again.
- Remove redirect entries for retired study corpora when both source and target are gone and the
  retained archive policy says recovery should use git history.
- Add a docs debt ledger that records remaining structural findings and their disposition.
- Update docs entry surfaces so readers understand that redirects are compatibility metadata, not
  current navigation authority.

Out of scope:

- No new documentation lifecycle entity, workflow, or top-level directory.
- No deletion of current authority, accepted decisions, live specs, or generated projections.
- No physical redirect shell files.
- No mass split/merge of long but still authoritative documents.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-lifecycle-prune-and-redirect-hygiene; reuse=extend;
  change=stale docs and stale redirect mappings are pruned when they no longer route to existing
  authority or high-value evidence; facet:lifecycle=authoring,implementation,validation;
  facet:surface=docs; facet:authority=repo-local; facet:consumer=human,agent

---

## Impact

- Affected docs and metadata:

  - `docs/README.md`
  - `docs/guides/reference/documentation-operating-model.md`
  - `docs/operations/documentation-debt-ledger.md`
  - `docs/operations/blueprint/README.md`
  - `docs/operations/blueprint/bp-020-blueprint-authority-and-historical-entry-map.md`
  - `docs/_meta/redirects.toml`
  - `docs/_meta/registry.toml`
  - generated DocOS catalog, fact ledger, registry guide, and toctree projections

- Interfaces, migrations, or operational risks:

  - Low. This is a docs lifecycle cleanup. The main risk is deleting a document that still carries
    useful evidence, so deletion is limited to low-value sealed templates and stale redirect rows
    whose targets do not exist.
  - Redirect compatibility remains a governed mechanism because docs link normalization and registry
    sync still consume `docs/_meta/redirects.toml`.
