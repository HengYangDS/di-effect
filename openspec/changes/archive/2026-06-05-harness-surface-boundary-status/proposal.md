# Proposal: Harness Surface Boundary Status Projection

---

## Why

The harness status report now exposes external mechanisms, context proof rows, and feedback-loop
signals, but its `surface_families` projection still hides the row-level role, gap, and
`must_not_own` boundary that make the map TAO-aligned. That leaves a maintainer able to see that a
surface exists, but not what it is allowed to carry or what authority it must refuse.

This change keeps the status report derived and read-only while projecting the surface boundary
facts already present in the machine-readable harness map.

---

## What Changes

In scope:

- Project each surface family's `role`, `gap`, and `must_not_own` fields into the JSON harness
  status report.
- Render surface boundary rows in the human harness status report.
- Bump the status report schema version to `4`.
- Correct the live status-report schema expectation from older scenario text to the current
  schema-version lineage.

Out of scope:

- Changing the harness map schema.
- Reclassifying any surface family.
- Turning the status report into a tracked artifact or new authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-surface-boundary-status; reuse=extend; change=agent
  harness status reports project each surface family's positive role, gap, and negative authority
  boundary as derived evidence; facet:surface=cli; facet:consumer=agent; facet:authority=repo-local;
  facet:lifecycle=runtime,validation

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

- Validation:

  - focused agent harness status report tests
  - focused agent harness CLI tests
  - OpenSpec validation and archive
  - docs and policy gates
