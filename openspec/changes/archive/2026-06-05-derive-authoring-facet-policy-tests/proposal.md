# Proposal: derive-authoring-facet-policy-tests

---

## Why

OpenSpec authoring surfaces already describe mandatory active proposal facet coverage, but the
regression test duplicated the expected facet tokens. It also accepted any one authority coverage
axis, so a surface could stop listing `support_status` or `backend_boundary` while still passing.
That weakens the dynamic facet registry as the SSOT for coverage policy.

---

## What Changes

In scope:

- Derive authoring-surface coverage assertions from
  `.config/tooling/repo/openspec_dynamic_facets.toml`.
- Require each authoring surface to list every required coverage axis and every accepted authority
  coverage axis from the tracked policy.
- Update OpenSpec validation and taxonomy-governance scenarios so regression coverage remains
  policy-derived instead of constant-derived.

Out of scope:

- Changing dynamic facet axes, values, or coverage policy contents.
- Changing active proposal validation behavior.
- Changing authoring surface prose beyond the existing policy projection.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=authoring-facet-policy-regression-source; reuse=extend;
  change=OpenSpec validation regression coverage must derive authoring-surface facet coverage
  expectations from the tracked dynamic facet coverage policy; facet:lifecycle=validation;
  facet:surface=schema; facet:authority=repo-local; facet:consumer=agent
- `taxonomy-governance`: subject=authoring-facet-policy-projection-coverage; reuse=extend;
  change=taxonomy guidance must require authoring-surface tests to verify policy projection without
  hard-coded duplicate axis constants; facet:lifecycle=validation,authoring; facet:surface=docs;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Test and specification guard change only. Runtime behavior and policy contents do not change.
