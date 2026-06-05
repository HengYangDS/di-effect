# Proposal: clarify-authority-coverage-group-wording

---

## Why

The tracked dynamic facet coverage policy models authority coverage as an axis group: active
proposals and capability profiles must declare at least one axis from the group. Some authoring
surfaces still said "one authority coverage axis," which can read as an exact-one requirement even
though the validator accepts one or more axes from the group.

---

## What Changes

In scope:

- Update OpenSpec project configuration, schema instructions, and proposal template text to say "at
  least one authority coverage axis."
- Add regression coverage preventing authoring surfaces from reverting to exact-one wording.
- Add OpenSpec scenarios that require authoring guidance to preserve authority coverage group
  semantics.

Out of scope:

- Changing dynamic facet policy contents.
- Changing proposal or capability profile validation behavior.
- Renaming dynamic facet axes or coverage policy fields.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=authority-coverage-group-authoring-guidance; reuse=extend;
  change=OpenSpec validation guidance must describe authority coverage as an at-least-one group
  rather than exact-one wording; facet:lifecycle=authoring,validation; facet:surface=schema,docs;
  facet:authority=repo-local; facet:consumer=agent,human
- `taxonomy-governance`: subject=authority-coverage-group-taxonomy-guidance; reuse=extend;
  change=taxonomy guidance must preserve the tracked dynamic facet authority coverage group as an
  at-least-one choice set in authoring surfaces; facet:lifecycle=authoring,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `openspec/config.yaml`
  - `openspec/schemas/di-effect-spec-driven/schema.yaml`
  - `openspec/schemas/di-effect-spec-driven/templates/proposal.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`

- Interfaces, migrations, or operational risks:

  - Documentation and regression test change only. Runtime validation behavior is unchanged.
