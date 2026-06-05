# Proposal: agent-harness-status-cli-field-spacing

---

## Why

The agent harness status CLI emits through the canonical structured report lifecycle. Shared report
rendering may adjust label padding as report fields change, so CLI tests should verify the public
status field and value without pinning a specific spacing width.

---

## What Changes

In scope:

- Make the invalid status CLI test assert the `Status` field and `invalid` value independent of
  report label padding.
- Capture the spacing-independent status assertion in the agent surface contract.

Out of scope:

- Changing status report output fields.
- Changing invalid-report exit behavior.
- Changing structured report rendering.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-status-cli-field-spacing; reuse=extend;
  change=status CLI tests validate the status field and value without binding structured report
  label padding; facet:surface=cli; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Test assertion repair only.
  - No public command or JSON contract change.
