# Proposal: Harness Human Evidence Posture

---

## Why

The harness status report now exposes surface boundaries in both JSON and human output, but the
human report still compresses authority refs and maintenance questions into either hidden JSON
fields or summary counts. That leaves the reader without the immediate evidence chain for the report
and without the concrete decided or deferred maintenance posture that should guide the next agent.

This change keeps the status report derived and on-demand while making its human output carry the
same authority and maintenance evidence already present in the report payload.

---

## What Changes

In scope:

- Render the report authority refs in the human harness status report.
- Render maintenance question rows in the human harness status report, including optional decision
  date, revisit trigger, and proof refs when present.
- Keep the JSON report schema unchanged.

Out of scope:

- Changing the harness map schema.
- Adding new maintenance question rows.
- Promoting the status report to a tracked artifact.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-human-evidence-posture; reuse=extend; change=agent
  harness status human output renders the authority refs and concrete maintenance posture already
  present in the derived report payload; facet:surface=cli; facet:consumer=agent;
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
  - OpenSpec validation and archive
  - docs and policy gates
