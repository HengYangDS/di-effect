# Proposal: Harness Status Tao Chain

---

## Why

The harness status report now exposes authority refs, surface boundaries, external models,
maintenance posture, and residue. It still omits the explicit `tao_chain` from the machine-readable
surface map, which means a reader must open the source map to see the first-principles judgment
sequence behind the report.

This change keeps the report derived and projects the Tao chain into both JSON and human status
output.

---

## What Changes

In scope:

- Project `tao_chain` from the harness surface map into the JSON status report.
- Render the Tao chain in the human status report.
- Bump the status report schema version to `5`.

Out of scope:

- Changing Tao chain semantics.
- Changing surface family classification.
- Promoting the status report to a tracked artifact.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-status-tao-chain; reuse=extend; change=agent harness
  status reports project the map's Tao chain as derived first-principles context; facet:surface=cli;
  facet:consumer=agent; facet:authority=repo-local; facet:lifecycle=runtime,validation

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
