# Proposal: repair-openspec-profile-high-history-facets

---

## Why

The profile-repair plan identifies nine high-history recommendation gaps. Each gap is historical
evidence that a valid facet value is repeatedly used for one capability but is absent from that
capability's local profile. The same plan also reports `backend_boundary` and `support_status` as
unused declared axes even though live capability profiles use those axes. That is a false-positive
registry-retention warning: an axis used by a capability profile is not unused topology.

---

## What Changes

In scope:

- Add the high-history recommended facet values to the affected capability-local profiles.
- Treat facet axes referenced by live capability profiles as retained axis usage when deriving
  registry-retention review candidates.
- Keep routing-signal and profile-repair outputs read-only and advisory.
- Preserve direct capability ownership; no central facet-capability matrix is introduced.

Out of scope:

- Rewriting archived proposal history.
- Removing dynamic facet registry axes.
- Turning historical profile pressure into a failing validation gate.
- Publishing a `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-profile-high-history-repair; reuse=extend;
  change=capability-local profiles must absorb confirmed high-history recommended facet values
  without introducing central facet ownership; facet:lifecycle=validation,authoring;
  facet:surface=schema; facet:authority=repo-local; facet:consumer=agent,human
- `openspec-validation`: subject=openspec-profile-axis-retention-signal; reuse=extend;
  change=routing evidence must not create unused-axis registry-retention candidates for dynamic
  facet axes that are referenced by live capability profiles; facet:lifecycle=validation;
  facet:surface=cli,schema; facet:authority=repo-local; facet:consumer=agent,human

---

## Impact

- Affected profile SSOT files:

  - `openspec/specs/agent-surface-contracts/capability.toml`
  - `openspec/specs/control-plane-coordination/capability.toml`
  - `openspec/specs/proof-lane-execution/capability.toml`
  - `openspec/specs/kernel/capability.toml`
  - `openspec/specs/document-lifecycle/capability.toml`
  - `openspec/specs/data-platform/capability.toml`

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/snapshot/build.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/snapshot/facet_pressure.py
    ```

  - focused routing snapshot/profile-repair tests

- Interfaces, migrations, or operational risks:

  - Profile changes reduce advisory pressure but do not change live capability ownership.
  - The routing snapshot payload may include profile-axis usage evidence for registry-retention
    review.
