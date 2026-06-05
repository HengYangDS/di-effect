# Proposal: agent-harness-text-boundary-closeout

---

## Why

The agent harness external vocabulary guard scans agent-entrypoint and active-directive authority
text. That scan must stay inside the repository text IO boundary so governance checks do not
reintroduce ad hoc text parsing while enforcing authority vocabulary rules.

---

## What Changes

In scope:

- Route the external vocabulary drift scan through the canonical line-oriented text reader.
- Keep existing line-numbered diagnostics for forbidden external analogue vocabulary.
- Route the human agent harness status report through the canonical structured report emission
  lifecycle.
- Align the CLI framework policy default test with the declared Cyclopts pilot command list.

Out of scope:

- Changing the vocabulary terms or target surface selection.
- Adding a new command-plane surface.
- Broadening the agent harness doctor beyond authority text validation.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-text-boundary-closeout; reuse=extend;
  change=agent harness doctor reads authority text through canonical line readers while preserving
  external vocabulary drift diagnostics; facet:surface=governance; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
  - `docs/_meta/catalog.json`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - No public command changes.
  - Existing agent harness diagnostics keep the same authority boundary and line-numbered shape.
