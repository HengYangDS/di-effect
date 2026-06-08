# Proposal: Harness Status Thesis Freshness

---

## Why

The harness status report now projects the Tao chain, surface boundaries, external models, residue,
and maintenance posture. It still omits the map thesis and map update date, so the reader cannot see
the core harness definition or freshness marker from the derived status surface.

This change keeps the report read-only and projects the existing map thesis and update date into
JSON and human status output.

---

## What Changes

In scope:

- Project `thesis` from the harness surface map into the JSON status report.
- Project map `last_updated` as `map_last_updated`.
- Render the thesis and map update date in the human status report.
- Bump the status report schema version to `6`.

Out of scope:

- Changing the harness map schema.
- Changing the thesis text.
- Promoting the status report to a tracked artifact.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-status-thesis-freshness; reuse=extend; change=agent
  harness status reports project the map thesis and freshness marker as derived context;
  facet:surface=cli; facet:consumer=agent; facet:authority=repo-local;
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
