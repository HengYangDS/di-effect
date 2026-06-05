# Proposal: require-proposal-facet-coverage

---

## Why

Capability profiles now have machine-readable facet coverage policy, but active SDD proposals can
still omit the same coverage at the routing entry point. That leaves lifecycle, surface, or
authority context implicit until active change review.

---

## What Changes

In scope:

- Reuse the tracked dynamic facet coverage policy for active proposal capability bullets.
- Make active change completeness fail when a proposal bullet omits required facet coverage.
- Keep archived proposal history readable without retroactively failing old metadata.
- Share the coverage-axis check between capability profiles and proposal validation.

Out of scope:

- Introducing a second SDD facet registry.
- Rewriting archived proposal text.
- Requiring every dynamic facet axis on every proposal.
- Changing dynamic facet axis values.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=active-proposal-facet-coverage; reuse=extend;
  change=active change completeness must require proposal capability bullets to declare dynamic
  facet metadata covering the tracked required axes and one configured authority coverage axis;
  facet:lifecycle=validation; facet:surface=cli,schema; facet:authority=repo-local;
  facet:consumer=agent,human
- `taxonomy-governance`: subject=sdd-facet-coverage-ssot; reuse=extend; change=taxonomy governance
  must treat active proposal facet coverage as a projection of the tracked dynamic facet coverage
  policy rather than as a second SDD registry; facet:lifecycle=authoring,validation;
  facet:surface=schema,docs; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/model/proposal_contract/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/model/snapshot.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/validation.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/capability_profiles/validation.py
    ```

  - focused proposal-contract, dynamic-facet, capability-profile, and active-change aggregate tests

- Interfaces, migrations, or operational risks:

  - Future active proposals must declare `facet:lifecycle`, `facet:surface`, and at least one
    authority coverage axis from the policy group.
  - Archived proposals remain preserved evidence; the stricter rule is active-change validation.
