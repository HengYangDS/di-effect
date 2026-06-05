# Proposal: validate-dynamic-facet-policy-metadata

---

## Why

The tracked dynamic facet policy already carries `[meta]` identity fields, but the loader modeled
only axes and coverage. That leaves policy identity outside the executable contract and lets future
facet consumers accidentally treat a partial registry as valid.

---

## What Changes

In scope:

- Model dynamic facet policy identity metadata as a typed loader result.
- Validate `[meta]` before axis or coverage consumers accept the registry.
- Add OpenSpec scenarios that keep metadata in the same dynamic facet policy SSOT.

Out of scope:

- Changing dynamic facet axes, values, coverage groups, or proposal facet requirements.
- Introducing a second metadata registry or a new OpenSpec capability owner.
- Publishing task or integration branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=dynamic-facet-policy-metadata-validation; reuse=extend;
  change=validation must reject dynamic facet policy payloads whose identity metadata is missing or
  malformed before coverage consumers treat the policy as valid; facet:lifecycle=validation;
  facet:surface=schema; facet:authority=repo-local; facet:consumer=agent
- `taxonomy-governance`: subject=dynamic-facet-policy-metadata-registry; reuse=extend;
  change=taxonomy governance must keep dynamic facet policy identity metadata in the same tracked
  registry as axes and coverage policy; facet:lifecycle=authoring,validation;
  facet:surface=schema,docs; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/openspec_dynamic_facets.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/loading.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/metadata.py
    ```

  - `tests/unit/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/test_loading.py`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Adds a public metadata loader while preserving existing axis and coverage loader names.
  - Existing valid policy files continue to load because the tracked registry already declares
    `[meta]`.
