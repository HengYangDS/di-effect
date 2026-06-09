# Proposal: Docs System Rebalance

---

## Why

The docs system has converged on the right upper model: current authority lives in owner surfaces,
generated/API surfaces are derived views, planning archives are evidence, and navigation should
expand progressively. The remaining structural debt is not one problem. It mixes real archive
residue, generated projection size, long active authority docs, rational decision-series layout, and
large guide families.

This change closes the next docs-system batch by routing each remaining finding to its owner-led
disposition: compress low-value archive fragments, split only where ownership and retrieval improve,
repair generator output through generators, and turn non-actionable rebalance findings into tracked
policy rather than repeated manual rediscovery.

---

## What Changes

In scope:

- Compress remaining low-value planning archive micro-fragments when they belong to one historical
  packet and can redirect to a retained ledger.
- Split or retarget generated projections only through generator ownership.
- Normalize large decision, guide, reference, operations, and data-platform surfaces by owner-led
  extraction, summary/reference separation, or explicit policy disposition.
- Move archive records out of root-level archive flat files unless the archive-root policy declares
  the file as an index or landing surface.
- Make docs top-level entries, `_meta` authority classes, archive roots, and docs runtime artifact
  root entries artifact-policy owned and structure-gated.
- Update navigation surfaces so readers move from role/task entrypoints to owning authority with
  progressive disclosure.
- Update docs lifecycle and rebalance governance so findings close through SSOT, MECE, DRY
  dispositions rather than mechanical file churn.
- Regenerate registry, catalog, fact ledger, toctree, ontology, and quality inventory projections.

Out of scope:

- Changing runtime package behavior.
- Publishing remote branches.
- Replacing OpenSpec, ADR/DEC, or DocOS registry authority with a new docs ontology.
- Splitting decision records or guides solely to satisfy line-count metrics when the split would add
  duplicate authority or weaker navigation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docs-system-rebalance; reuse=extend; change=DocOS rebalance findings
  close through owner-led disposition classes covering archive compression, generator projection
  ownership, active authority split decisions, navigation repair, and justified non-actionable
  policy exceptions; facet:lifecycle=implementation,validation,archive; facet:surface=docs;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/`
  - `docs/_meta/registry.toml`
  - `docs/_meta/redirects.toml`
  - `docs/_generated/`
  - `openspec/specs/document-lifecycle/spec.md`
  - `openspec/changes/docs-system-rebalance-20260609/`
  - `.config/tooling/docs/rebalance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/structure/rebalance.py`

- Interfaces, migrations, or operational risks:

  - Moved or compressed docs require redirect rows or explicit git-history recovery disposition.
  - Generated docs must be changed through generator code or source metadata, not hand-authored
    generated Markdown.
  - Decision records must preserve stable IDs, ledgers, generated graph behavior, and existing
    decision links.
  - Rebalance findings may decrease by policy classification; every exception must remain
    explainable by owner, role, or generated nature.
