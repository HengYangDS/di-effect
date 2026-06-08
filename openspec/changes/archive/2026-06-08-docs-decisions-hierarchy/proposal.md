# Proposal: Docs Decisions Hierarchy

---

## Why

ADR and DEC records are both decision knowledge, but their current physical roots sit directly under
`docs/` as separate top-level zones. That makes the documentation tree less discoverable: readers
must already know that `adr/` and `dec/` are sibling decision families rather than two unrelated
root subjects.

The repository already treats decisions as one governed family system through decision automation,
registry projections, and cross-family generated views. The physical tree should express the same
semantic model: one decision zone with distinct ADR and DEC subfamilies.

---

## What Changes

In scope:

- Move primary ADR records from `docs/adr/` to `docs/decisions/adr/`.
- Move primary DEC records from `docs/dec/` to `docs/decisions/dec/`.
- Update decision-family registry, DocOS registry, taxonomy, navigation, specs, tooling, and tests
  so the new paths are canonical.
- Preserve `docs/_generated/` as the derived generated-view surface.
- Preserve `docs/api/` as authored Sphinx API reference stubs.

Out of scope:

- Flattening ADR and DEC into one undifferentiated decision-record directory.
- Moving generated decision projections out of `docs/_generated/`.
- Moving API reference stubs out of `docs/api/`.
- Adding compatibility wrapper documents at the old `docs/adr/` or `docs/dec/` paths.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs.decision-record-family-roots; reuse=extend; change=ADR and DEC
  primary records move under one `docs/decisions/` decision zone while retaining family-specific ADR
  and DEC subroots; facet:lifecycle=authoring; facet:surface=docs; facet:authority=repo-local
- `agent-surface-contracts`: subject=skill-proof-decision-path-authority; reuse=extend; change=agent
  proof references to DEC records use the new `docs/decisions/dec/` canonical path;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `docs/decisions/adr/`
  - `docs/decisions/dec/`
  - `docs/_meta/decision_families.toml`
  - `docs/_meta/registry.toml`
  - `docs/_meta/taxonomy.toml`
  - `openspec/specs/document-lifecycle/spec.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/`
  - `tests/`

- Interfaces, migrations, or operational risks:

  - All old `docs/adr/` and `docs/dec/` references must be rewritten or regenerated in the same
    change to avoid split authority.
  - Generated review artifacts under `docs/_generated/` must be refreshed after the move.
  - Old physical paths must not remain as forwarding files because that would create duplicate
    document surfaces.
