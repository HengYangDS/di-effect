# Proposal: Refine Architecture Navigation Order

---

## Why

The architecture corpus now uses a small, flat set of derived reading surfaces, and
`docs/_meta/collections.toml` already records the intended reading path. The generated catalog
navigation still sorted documents by path inside each zone, which made the architecture zone present
`architecture-layers` before `framework-overview` even though the collection entry order says the
overview is the first substantive read.

This change makes the generated navigation follow collection order where that order exists, while
keeping deterministic path sorting for documents that are not part of a collection reading path.

---

## What Changes

In scope:

- Make catalog toctree generation sort documents by collection entry order within each zone before
  falling back to path order.
- Normalize collection entries with a leading `docs/` prefix or a fragment anchor before matching
  catalog-relative document paths.
- Add unit coverage for collection-ordered toctree output.
- Refresh the architecture corpus with authority traces and clearer kernel wording.

Out of scope:

- Adding redirects, successor maps, or deletion matrices for removed architecture paths.
- Promoting architecture prose into a source of truth over Tao, OpenSpec, ADRs, DECs, or package
  sources.
- Changing Sphinx zone grouping or catalog schema ownership.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-catalog-navigation; reuse=extend; change=DocOS catalog
  navigation generation MUST preserve collection-defined reading order for listed documents while
  keeping unlisted documents deterministic; facet:surface=docs,schema;
  facet:lifecycle=implementation,validation; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/artifacts/toctree.py`
  - `tests/unit/di_effect_tooling/docs/artifacts/test_toctree.py`
  - `docs/architecture/*.md`
  - `docs/_meta/catalog.json`

- Interfaces, migrations, or operational risks:

  - `di-effect docs artifacts toctree` output order changes for documents listed in
    `docs/_meta/collections.toml`.
  - The generated navigation remains grouped by catalog zone.
  - Unlisted documents keep deterministic path ordering.
