# Proposal: align-dynamic-facet-policy-naming

---

## Why

The dynamic facet coverage policy is shared by capability profile validation and active proposal
validation. The loader API still described the policy as capability-profile coverage, which can
mislead future maintenance toward a split authority model even though the policy must remain one
tracked dynamic facet coverage contract.

---

## What Changes

In scope:

- Rename loader docstrings and module usage text so the coverage policy is described as shared
  dynamic facet coverage.
- Add regression coverage that prevents loader docstrings from becoming profile-only again.
- Add OpenSpec scenarios requiring shared surface-neutral coverage policy terminology.

Out of scope:

- Renaming public functions or data classes.
- Changing dynamic facet axes, values, or coverage policy contents.
- Changing proposal or capability profile validation behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=dynamic-facet-coverage-loader-naming; reuse=extend;
  change=OpenSpec validation must keep the shared dynamic facet coverage policy loader
  surface-neutral across capability profile and active proposal validation;
  facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local;
  facet:consumer=agent
- `taxonomy-governance`: subject=dynamic-facet-coverage-policy-ssot; reuse=extend;
  change=taxonomy governance must prevent shared dynamic facet coverage policy naming from narrowing
  back to profile-only authority; facet:lifecycle=validation,authoring; facet:surface=schema,docs;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/loading.py
    ```

  - `tests/unit/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/test_loading.py`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Documentation and test guard change only. No runtime behavior or public callable names change.
