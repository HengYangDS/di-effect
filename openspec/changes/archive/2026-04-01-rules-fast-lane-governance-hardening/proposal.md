# Proposal: Rules Fast-Lane Governance Hardening

______________________________________________________________________

## Why

Several repository rules were already enforced, but some governance surfaces still behaved like
soft guidance or noisy checks. Repo-root layout, agent entry guidance, workflow summaries, handoff
contracts, and generated doc surfaces could drift without producing deterministic remediation, and
Windows-local config-layout validation still had known path-length false failures.

This change hardens those surfaces into proof contracts. Fast policy and doc lanes should either
pass, or fail with concrete evidence and explicit next steps instead of relying on manual cleanup
or host-specific exceptions.

______________________________________________________________________

## What Changes

In scope:

- hard-enforce repo-root layout and agent-guide contracts in fast governance lanes
- require actionable `evidence_refs` and `next_steps` in workflow and handoff proof artifacts
- stabilize Windows-local config-layout proof fixtures without weakening the governed allowlist
- restore doc fast-lane synchronization for generated registry and auto-block surfaces

Out of scope:

- redesign OpenSpec lifecycle semantics or replace official `openspec` change workflows
- widen governance ownership beyond the existing proof-lane capability surface
- change business behavior outside governance, docs, workflow, and handoff proof artifacts

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=fast governance lanes MUST enforce actionable repo, doc,
  workflow, and handoff proof contracts instead of allowing soft or noisy drift;
  facet:lifecycle=commit,fast-lane; facet:surface=policy,docs,workflow,handoff;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/repo/repo_root_layout.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/agent_guide_contract_policy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_root_layout_policy.py`
  - `scripts/checks/check_agent_guide_contract.py`
  - `scripts/checks/check_agentic_workflow_summary_contract.py`
  - `scripts/checks/check_handoff_recovery_contract.py`
  - `scripts/checks/check_repo_root_layout.py`
  - `scripts/maintenance/generate_handoff_recovery_contract.py`
  - `scripts/run/doc_checks_plan.py`
  - `scripts/run/policy/step_catalog.py`
  - `scripts/run/run_agentic_workflow.py`
  - `tests/unit/scripts/test_check_config_layout.py`
  - `tests/unit/scripts/test_check_handoff_recovery_contract.py`
  - `tests/unit/scripts/test_generate_handoff_recovery_contract.py`

- Interfaces, migrations, or operational risks:

  - workflow and handoff artifacts now fail validation unless they carry actionable evidence and
    remediation guidance
  - generated docs surfaces must be synchronized before fast doc lanes can pass
  - no product/runtime business semantics change outside governance proof surfaces
