# Proposal: Rules Fast-Lane Governance Hardening

---

## Why

Several repository rules were already enforced, but some governance surfaces still behaved like soft
guidance or noisy checks. Repo-root layout, agent entry guidance, workflow summaries, handoff
contracts, and generated doc surfaces could drift without producing deterministic remediation, and
Windows-local config-layout validation still had known path-length false failures.

This change hardens those surfaces into proof contracts. Fast policy and doc lanes should either
pass, or fail with concrete evidence and explicit next steps instead of relying on manual cleanup or
host-specific exceptions.

---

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

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=fast governance lanes MUST enforce actionable repo, doc, workflow,
  and handoff proof contracts instead of allowing soft or noisy drift;
  facet:lifecycle=commit,fast-lane; facet:surface=policy,docs,workflow,handoff;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/agent_guide_contract.toml`
  - `.config/tooling/repo/repo_root_layout.toml`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/agent_guide_contract_policy.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_root_layout_policy.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/workflow_summary.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/runtime/handoff_recovery.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/repo_root.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/reporting/cli/evidence/handoff_recovery.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/planning.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
    ```

  - `tests/unit/di_effect_tooling/repo/config/`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/control_plane/checks/runtime/test_handoff_recovery.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/governance_kernel/reporting/cli/test_handoff_recovery_contract.py
    ```

- Interfaces, migrations, or operational risks:

  - workflow and handoff artifacts now fail validation unless they carry actionable evidence and
    remediation guidance
  - generated docs surfaces must be synchronized before fast doc lanes can pass
  - no product/runtime business semantics change outside governance proof surfaces
