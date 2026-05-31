# Proposal: Bounded Session Output

---

## Why

The agent rules require a comprehensive Next Steps section in every response, even after a task has
completed local validation, archive closeout, remote push, and hosted CI observation. That turns
closure summaries into artificial open roadmaps and works against Tao's compression and convergence
goals.

This is a rules-system gap, not a need for another rules surface. The existing agent guide contract
already checks required reporting markers, so the fix should update that owner and its focused proof
instead of adding a parallel checker.

---

## What Changes

In scope:

- Make session output state-sensitive: complete work closes with completion evidence, while blocked,
  planning, or residual work gets bounded next steps.
- Keep comprehensive multi-phase plans only for explicit planning requests or real residual work.
- Update the tracked agent guide contract marker so `di-effect control-plane check guide` protects
  the new rule.
- Align autonomous execution guidance with the same state-sensitive closure rule.
- Add focused contract-policy regression coverage.

Out of scope:

- Changing machine workflow summary artifacts that intentionally require `next_steps`.
- Adding a new output checker or a second rule authority.
- Changing control-plane task, lease, or GitLab projection semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-session-output; reuse=extend; change=session output
  guidance becomes state-sensitive so proven closeout does not manufacture open-ended Next Steps

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `rules/README.md`
  - `rules/agents/agents.md`
  - `rules/agents/protocol/autonomy.md`
  - `docs/guides/reference/autonomous-execution.md`
  - `tests/unit/di_effect_tooling/repo/test_agent_guide_contract_policy.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - The public guide check remains `di-effect control-plane check guide`.
  - Agentic workflow and handoff summary artifacts may still require machine-readable `next_steps`;
    this change governs user-facing session closeout guidance.
