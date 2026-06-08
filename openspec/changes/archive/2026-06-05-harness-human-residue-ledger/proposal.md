# Proposal: Harness Human Residue Ledger

---

## Why

The harness status report exposes open residue in human output, but accepted and closed residue rows
are only visible through JSON. When the report status is `closed`, the human reader sees counts but
not the evidence ledger that explains what was accepted, closed, rejected, or still actionable.

This change keeps the report derived and makes the complete residue ledger visible in the human
status surface.

---

## What Changes

In scope:

- Render all `residue_status` rows in the human harness status report.
- Include each residue id, status, owner surface, summary, source finding ids, and optional proof
  refs, next action, or rationale.
- Keep the JSON report schema unchanged.

Out of scope:

- Changing residue status semantics.
- Adding new residue rows.
- Promoting the status report to a tracked artifact.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-human-residue-ledger; reuse=extend; change=agent
  harness status human output renders the full residue ledger already present in the derived report
  payload; facet:surface=cli; facet:consumer=agent; facet:authority=repo-local;
  facet:lifecycle=runtime,validation

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

- Validation:

  - focused agent harness CLI tests
  - OpenSpec validation and archive
  - docs and policy gates
