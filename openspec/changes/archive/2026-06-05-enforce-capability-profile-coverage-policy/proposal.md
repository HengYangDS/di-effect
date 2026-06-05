# Proposal: enforce-capability-profile-coverage-policy

---

## Why

Capability-local profiles already publish decision axes and recommended facets, but the minimum
coverage contract lived only in review practice. That left room for profiles to omit a core routing
facet or the authority dimension without a hard validation failure.

---

## What Changes

In scope:

- Add a machine-readable coverage policy to the tracked dynamic facet registry.
- Validate coverage policy axes against the same dynamic facet registry.
- Make `di-effect repo openspec check capability-profiles` fail when a profile omits required
  coverage axes or lacks an accepted authority coverage axis.
- Repair the one live profile that lacked authority coverage.

Out of scope:

- Introducing a central facet-to-capability ownership matrix.
- Making every facet axis mandatory for every capability.
- Changing proposal facet metadata syntax.
- Automatically editing capability profiles from routing evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=taxonomy-profile-coverage-policy; reuse=extend; change=taxonomy
  governance must treat required profile coverage axes and authority axis groups as dynamic facet
  registry policy while preserving capability-local profile ownership;
  facet:lifecycle=authoring,validation; facet:surface=schema,docs; facet:authority=repo-local;
  facet:consumer=human,agent
- `openspec-validation`: subject=validation-profile-coverage-policy; reuse=extend;
  change=repo-local OpenSpec validation must fail capability-local profiles that omit required
  coverage axes or omit all axes from a configured authority coverage group;
  facet:lifecycle=validation; facet:surface=cli,schema; facet:authority=repo-local;
  facet:consumer=human,agent

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/openspec_dynamic_facets.toml`
  - `openspec/specs/agent-telemetry/capability.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/loading.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/dynamic_facets/validation.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/capability_profiles/validation.py
    ```

  - focused unit tests for dynamic facet loading/validation and capability profile validation

- Interfaces, migrations, or operational risks:

  - The capability profile check becomes stricter for profile metadata gaps.
  - Existing facet axes and proposal metadata syntax remain unchanged.
  - Authority coverage can be represented through `authority`, `support_status`, or
    `backend_boundary`, so specialized capabilities do not need irrelevant facets.
