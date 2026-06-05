# Proposal: align-specs-readme-facet-coverage

---

## Why

The capability taxonomy README is a live OpenSpec routing and authoring surface. It still described
proposal facets as optional and said omission remained valid, which conflicts with the active
proposal facet coverage policy enforced by repository validation. Because that README was not part
of the authoring-surface regression test set, the drift could recur.

---

## What Changes

In scope:

- Update `openspec/specs/README.md` so active proposal capability bullets must declare dynamic facet
  coverage from `.config/tooling/repo/openspec_dynamic_facets.toml`.
- Keep additional valid facet metadata additive and non-owning.
- Add regression coverage that includes the capability taxonomy README in authoring-surface checks.
- Clarify OpenSpec validation and taxonomy-governance scenarios so the routing README projects the
  tracked coverage policy.

Out of scope:

- Changing the dynamic facet registry axes, values, or coverage policy contents.
- Changing proposal parsing or validation behavior.
- Introducing new capability owners or facet-to-owner registries.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=active-proposal-facet-validation-guidance; reuse=extend;
  change=validation guidance must treat the capability taxonomy routing README as an authoring
  surface that presents active facet coverage as mandatory; facet:lifecycle=authoring,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human
- `taxonomy-governance`: subject=active-proposal-facet-taxonomy-guidance; reuse=extend;
  change=taxonomy guidance must project the shared dynamic facet coverage policy from the capability
  taxonomy routing README instead of describing active proposal facets as optional;
  facet:lifecycle=authoring,validation; facet:surface=docs; facet:authority=repo-local;
  facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `openspec/specs/README.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`

- Interfaces, migrations, or operational risks:

  - Documentation and regression test change only. No runtime validation semantics change.
