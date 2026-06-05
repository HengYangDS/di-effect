# Proposal: align-openspec-authoring-facet-coverage

---

## Why

Active proposal facet coverage is enforced by `change-completeness`, but the authoring README and
proposal template still described facet metadata as optional dynamic context. That leaves the write
path behind the validation path and causes contributors to learn the coverage contract only from a
failing gate.

---

## What Changes

In scope:

- Update OpenSpec authoring guidance to present active proposal facet coverage as mandatory.
- Update the project-local proposal template so new and modified capability bullets include
  lifecycle, surface, and authority coverage placeholders.
- Update live OpenSpec specs so validation and taxonomy requirements no longer describe active
  proposal facets as optional.
- Add real-file regression coverage for the authoring surfaces.

Out of scope:

- Changing the dynamic facet registry or coverage policy axes.
- Adding a second proposal-specific facet registry.
- Rewriting archived proposal history.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=active-proposal-authoring-facet-coverage; reuse=extend;
  change=OpenSpec validation requirements must treat authoring guidance and proposal templates as
  projections of mandatory active facet coverage; facet:lifecycle=authoring,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=human,agent
- `taxonomy-governance`: subject=authoring-facet-coverage-ssot; reuse=extend; change=taxonomy
  governance must keep authoring surfaces aligned with the tracked dynamic facet coverage policy
  without creating a second proposal facet registry; facet:lifecycle=authoring,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=human,agent

---

## Impact

- Affected code/tests:

  - `openspec/changes/README.md`
  - `openspec/changes/template.md`
  - `openspec/schemas/di-effect-spec-driven/templates/proposal.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/test_authoring_surfaces.py`

- Interfaces, migrations, or operational risks:

  - Authoring guidance changes only. Runtime enforcement remains the active
    `di-effect repo openspec check change-completeness` gate.
