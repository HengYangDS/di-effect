# Proposal: terminal-style-governance-fact-membrane

---

## Why

Terminal implementation style pilot rows are architecture evidence, not control-plane transport
owners. A pilot row that spells governance-fact environment variable names projects transport
details into an architecture record and violates the governance-fact access contract.

This change keeps the pilot row useful while preserving the membrane: architecture rows may name the
semantic binding role, but raw governance-fact transport literals stay inside sanctioned owner and
projection modules.

## What Changes

In scope:

- Replace raw governance-fact environment variable names in terminal style pilot evidence with
  semantic binding refs.
- Prove that the governance-fact access contract rejects no architecture pilot records after the
  change.
- Update the agent-surface contract with the pilot-row membrane rule.

Out of scope:

- Changing governance-fact materialization behavior.
- Adding new allowlist entries for architecture records.
- Renaming the canonical control-plane environment variables.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-style-governance-fact-membrane; reuse=extend;
  change=implementation style pilot rows must use semantic handler binding refs instead of raw
  governance-fact transport literals; facet:lifecycle=validation; facet:surface=docs,schema;
  facet:authority=repo-local

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/style_pilots.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/test_governance_fact_access.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/agent-surface-contracts/spec.md
    ```
