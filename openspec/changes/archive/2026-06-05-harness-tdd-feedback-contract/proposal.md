# Proposal: Harness TDD Feedback Contract

---

## Why

The agent harness map already validates surfaces, residue, maintenance questions, and status
projection, but it still treats executable proof mainly as closeout evidence. That misses the user's
explicit critique: for behavior-changing harness work, the first executable artifact should be a
failing expectation that shapes the implementation.

This change makes the test-first feedback loop a first-class machine-readable harness row while
keeping Tao and OpenSpec as the existing authority surfaces.

---

## What Changes

In scope:

- Add required `feedback_loops` rows to the harness surface map.
- Validate the required `test-first-feedback-loop` row, its red/green/refactor fields, and bounded
  repository proof refs.
- Project feedback-loop counts and rows through the read-only harness status report.
- Record the TDD feedback-loop closure in coverage findings and residue status.

Out of scope:

- Replacing OpenSpec lifecycle semantics with a generic TDD workflow.
- Requiring every non-behavioral documentation correction to create a failing unit test.
- Adding a new harness runtime, command authority, or task lifecycle.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-feedback-loop; reuse=extend; change=agent harness
  maps and derived status reports must carry the test-first feedback loop as machine-readable row
  content; facet:surface=docs,cli

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/row_content.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`

- Interfaces, migrations, or operational risks:

  - The harness status JSON gains `summary.feedback_loop_count` and `feedback_loops`.
  - Existing valid map fixtures must include the feedback loop because the doctor now treats it as
    required harness row content.
