# Proposal: Tighten handoff proof routing

______________________________________________________________________

## Why

The compiled universal gate currently routes `handoff-recovery-contract` too broadly.

`system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` still treats all `scripts/**`, all `.config/tooling/agents/**`, and the stale
runtime root `var/tools/agents/**` as handoff-proof surfaces. That diverges from the narrower
handoff wiring already used by `run_policy`, and it no longer matches the agent-neutral handoff
defaults under `var/reports/agent_session_handoffs` and `var/artifacts/handoffs`.

The result is incorrect proof selection:

- unrelated proof-fabric scripts trigger the handoff proof; and
- generic collaboration-runtime config paths are treated as handoff-specific work.

______________________________________________________________________

## What Changes

In scope:

- narrow `handoff-recovery-contract` path scopes in `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` to handoff-specific
  scripts and handoff report/artifact roots;
- align universal-gate routing with the current agent-neutral handoff defaults; and
- add targeted regression coverage for governance plan and universal-gate proof selection.

Out of scope:

- redesigning cross-claim proof selection in `governance_kernel.py`;
- introducing a new commit-stage proof set for generic `collaboration-runtime` surfaces; and
- making the universal gate authoritative beyond the current observe-mode routing surface.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=observe-mode universal gate selects handoff recovery proof only
  for handoff-specific surfaces and keeps handoff path scopes aligned with agent-neutral handoff
  report and artifact roots; facet:lifecycle=validation; facet:surface=cli,schema;
  facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml](../../../../system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml)
  - [tests/unit/di_effect_tooling/test_governance_kernel.py](../../../../tests/unit/di_effect_tooling/test_governance_kernel.py)
  - [tests/unit/scripts/test_run_universal_gate.py](../../../../tests/unit/scripts/test_run_universal_gate.py)

- Interfaces, migrations, or operational risks:

  - generic `.config/tooling/agents/**` paths may temporarily have no commit-stage proof until the
    repository models a dedicated `collaboration-runtime` proof set
