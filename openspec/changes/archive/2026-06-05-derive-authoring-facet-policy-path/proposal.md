# Proposal: derive-authoring-facet-policy-path

---

## Why

Authoring-surface regression coverage derives dynamic facet coverage axes from the tracked loader,
but it still matched the policy file by hard-coded filename. That allows guidance to mention a
similarly named file without pointing contributors to the canonical tracked policy path.

---

## What Changes

In scope:

- Derive the expected OpenSpec dynamic facet policy path from the dynamic facet loader constant.
- Require authoring surfaces to reference the full canonical policy path.
- Add OpenSpec scenarios preserving the policy path as loader-derived SSOT evidence.

Out of scope:

- Changing the dynamic facet policy path.
- Changing dynamic facet axes, values, or coverage policy contents.
- Changing proposal validation behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=authoring-facet-policy-path-regression; reuse=extend;
  change=OpenSpec validation regression coverage must derive the authoring policy path from the
  dynamic facet policy loader rather than a filename-only literal; facet:lifecycle=validation;
  facet:surface=schema; facet:authority=repo-local; facet:consumer=agent
- `taxonomy-governance`: subject=authoring-facet-policy-path-projection; reuse=extend;
  change=taxonomy guidance must keep authoring-surface policy path checks tied to the tracked
  dynamic facet policy path constant; facet:lifecycle=authoring,validation; facet:surface=docs;
  facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Test and specification guard change only. Runtime behavior is unchanged.
