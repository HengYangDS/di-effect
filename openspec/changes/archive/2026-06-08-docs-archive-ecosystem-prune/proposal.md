# Proposal: Docs Archive Ecosystem Prune

---

## Why

The docs lifecycle debt ledger identifies `docs/planning/archive/ecosystem/` as a high-noise
historical packet family. The directory retains many 12-31 line micro-documents that were originally
chapters of one archived ecosystem plan. Those files are useful as historical evidence, but their
physical shape creates unnecessary registry rows, generated navigation entries, and redirect
targets.

This change compresses those micro-documents into one archived fragment ledger. The content remains
recoverable in the current tree, old paths remain represented through redirect metadata, and the
current documentation navigation becomes smaller.

---

## What Changes

In scope:

- Merge small ecosystem archive fragments into one retained archive ledger.
- Delete the original micro-fragment files after their content is preserved.
- Update the ecosystem plan section index to point at ledger anchors.
- Retarget redirects from old fragment paths to the new ledger anchors.
- Regenerate DocOS registry, catalog, fact ledger, and toctree projections.

Out of scope:

- No rewrite of active architecture, package, or decision authority.
- No deletion of high-value historical ecosystem records such as the main plan, SSOT checklist,
  closed-loop checklist, progress ledger, appendix, or expert review.
- No physical redirect wrapper files.
- No generated-document hand edits.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-archive-ecosystem-fragment-pruning; reuse=extend;
  change=archived planning packet families may compress micro-fragment files into one retained
  evidence ledger when redirects preserve old path compatibility and current authority remains
  elsewhere; facet:lifecycle=authoring,implementation,validation; facet:surface=docs;
  facet:authority=repo-local; facet:consumer=human,agent

---

## Impact

- Affected docs and metadata:

  - `docs/planning/archive/ecosystem/eco-001-ecosystem-plan.md`
  - `docs/planning/archive/ecosystem/eco-027-ecosystem-fragment-ledger.md`
  - selected small `docs/planning/archive/ecosystem/eco-*.md` fragments
  - `docs/_meta/redirects.toml`
  - DocOS registry, catalog, fact ledger, registry guide, and generated all-docs projection

- Interfaces, migrations, or operational risks:

  - Low to medium. This is an archived packet compression. Redirects must keep old paths resolvable,
    and docs link checks must confirm all active links route to existing targets.
