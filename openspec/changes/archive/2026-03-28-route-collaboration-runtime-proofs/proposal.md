# Proposal: Route collaboration runtime proofs

______________________________________________________________________

## Why

After narrowing the handoff proof, two important collaboration-runtime surfaces still lack
commit-stage proof routing in the universal gate:

- `skills/**` and related agent-facing workflow entrypoints; and
- shared-worktree-sensitive agent git profiles such as `interactive.toml`,
  `unattended.toml`, `git.toml`, and `git.unattended.toml`.

The repository already has existing checks that are close to the needed semantics:

- `check_agent_backend_contract.py` validates backend-neutral workflow guidance and canonical skill
  interface usage; and
- `check_execution_boundary.py` already validates unattended git policy and Docker-first gate
  constraints.

What is missing is proof routing and one small extension of the execution-boundary contract so the
shared-worktree-sensitive profiles are validated by the same proof surface they invoke.

______________________________________________________________________

## What Changes

In scope:

- add a dedicated universal-gate proof set for backend-neutral agent workflow surfaces using the
  existing `check_agent_backend_contract.py` check;
- extend `check_execution_boundary.py` so it validates the tracked interactive/unattended
  collaboration git profiles that prepend universal-gate commit routing and preserve shared-worktree
  guardrails;
- route those profile files through the existing `execution-boundary` proof set; and
- add targeted regression coverage for the new routing and profile-contract behavior.

Out of scope:

- redesigning `supervised.toml`, `docs-governance-batch.toml`, `score.toml`, or the team role-matrix
  template;
- introducing a new execution authority beyond the existing universal-gate observe mode and current
  proof leaves; and
- broadening this change into package-level control-plane runtime tests for every
  `packages/di-effect-cli/src/di_effect_cli/agents/**` module.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=universal-gate commit routing selects dedicated collaboration proof
  leaves for backend-neutral agent workflow surfaces and for shared-worktree-sensitive collaboration
  git profiles instead of leaving those paths unproved; facet:lifecycle=validation;
  facet:surface=cli,schema; facet:consumer=agent,human; facet:authority=repo-local
- `control-plane-coordination`: change=tracked interactive and unattended collaboration git profiles
  preserve universal-gate commit routing and shared-worktree safety alignment under execution-boundary
  validation; facet:lifecycle=implementation,validation; facet:surface=cli,schema;
  facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml](../../../../system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml)
  - [scripts/checks/check_execution_boundary.py](../../../../scripts/checks/check_execution_boundary.py)
  - [tests/unit/scripts/test_check_execution_boundary.py](../../../../tests/unit/scripts/test_check_execution_boundary.py)
  - [tests/unit/di_effect_tooling/test_governance_kernel.py](../../../../tests/unit/di_effect_tooling/test_governance_kernel.py)
  - [tests/unit/scripts/test_run_universal_gate.py](../../../../tests/unit/scripts/test_run_universal_gate.py)

- Interfaces, migrations, or operational risks:

  - this change intentionally covers only the collaboration-runtime paths that already have clear
    backend-neutral or shared-worktree contracts; other collaboration config surfaces remain for a
    later pass
