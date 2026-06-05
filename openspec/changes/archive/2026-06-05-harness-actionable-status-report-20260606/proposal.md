# Proposal: Harness Actionable Status Report

---

## Why

The harness status JSON already carries external mechanism coverage, review triggers, maintenance
posture, and feedback-loop rows. The default human report still mostly renders counts. That makes
the operator-facing view less useful precisely when it should prevent local narrowing: a reader can
miss which external mechanisms are covered, which trigger action applies, or which test-first
feedback loop governs a behavior-changing harness task.

This change keeps the report read-only and derived, but makes its human rendering actionable.

---

## What Changes

In scope:

- Render external mechanism coverage rows in the human harness status report.
- Render review trigger required actions in the human harness status report.
- Render feedback-loop failure and implementation signals in the human harness status report.
- Keep JSON payload shape and schema version unchanged.

Out of scope:

- Adding another harness authority or lifecycle.
- Fetching external reference material during status rendering.
- Changing the checked harness map schema.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-actionable-status-report; reuse=extend; change=agent
  harness human status reports render actionable mechanism, trigger, and feedback-loop rows while
  remaining derived projections; facet:surface=cli; facet:consumer=agent;
  facet:authority=repo-local; facet:lifecycle=runtime,validation

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

- Validation:

  - focused agent harness CLI tests
  - OpenSpec validation
  - docs and policy gates
