# Proposal: Harness Context Status Projection

---

## Why

The harness map already records conversation constraints, first-principles completeness tests, and
coverage findings, but the status report does not expose those rows. That leaves the most direct
evidence for "did this cover the full AI chat request?" hidden in the machine map instead of visible
through the derived harness status surface.

This change makes the status report project the context ledger, completeness tests, and coverage
findings without creating a new authority.

---

## What Changes

In scope:

- Project `conversation_constraints`, `completeness_tests`, and `coverage_findings` into the JSON
  harness status report.
- Add summary counts for conversation constraints and completeness tests.
- Render the same context, completeness, and coverage rows in the human harness status report.
- Bump the status report schema version to `3`.

Out of scope:

- Changing the checked harness map schema.
- Reclassifying coverage findings or residue status.
- Turning the status report into a tracked generated artifact.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-context-status-projection; reuse=extend; change=agent
  harness status reports project the conversation constraint ledger, completeness tests, and
  coverage findings as derived context proof; facet:surface=cli; facet:consumer=agent;
  facet:authority=repo-local; facet:lifecycle=runtime,validation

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
  - OpenSpec validation
  - docs and policy gates
