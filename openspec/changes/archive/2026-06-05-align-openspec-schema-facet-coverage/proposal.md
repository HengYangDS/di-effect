# Proposal: align-openspec-schema-facet-coverage

---

## Why

OpenSpec authoring README and templates present active proposal facet coverage as mandatory, but the
project configuration and custom schema instructions still described facet metadata as optional
dynamic context. Those instruction surfaces feed official proposal guidance, so they must project the
same tracked coverage policy as the authoring templates.

---

## What Changes

In scope:

- Update `openspec/config.yaml` proposal guidance to require active facet coverage.
- Update the `di-effect-spec-driven` schema proposal instructions to require coverage from the
  tracked dynamic facet policy.
- Update the proposal facet parser docstring so it no longer describes active proposal facets as
  optional.
- Extend real-file tests to cover configuration and schema instruction surfaces.

Out of scope:

- Changing dynamic facet axes, values, or authority groups.
- Adding proposal-specific coverage rules outside
  `.config/tooling/repo/openspec_dynamic_facets.toml`.
- Rewriting archived proposal history.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=schema-authoring-facet-coverage; reuse=extend; change=OpenSpec
  validation requirements must include project config and schema instructions in the mandatory
  active
  facet coverage authoring contract; facet:lifecycle=authoring,validation;
  facet:surface=schema,docs;
  facet:authority=repo-local; facet:consumer=human,agent
- `taxonomy-governance`: subject=schema-facet-coverage-ssot; reuse=extend; change=taxonomy
  governance must keep schema and config instruction surfaces as projections of the tracked dynamic
  facet coverage policy; facet:lifecycle=authoring,validation; facet:surface=schema,docs;
  facet:authority=repo-local; facet:consumer=human,agent

---

## Impact

- Affected code/tests:

  - `openspec/config.yaml`
  - `openspec/schemas/di-effect-spec-driven/schema.yaml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/model/proposal_contract/parsing.py
    ```

  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`
  - `tests/unit/di_effect_tooling/repo/openspec_change/model/test_proposal_contract.py`

- Interfaces, migrations, or operational risks:

  - Authoring guidance and parser documentation change only. Runtime parsing remains unchanged.
