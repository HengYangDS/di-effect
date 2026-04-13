# Proposal: Agent Profile Universal Gate Execution

______________________________________________________________________

## Why

The universal gate already supports explicit proof execution with fast-fail behavior, but the tracked
shared-worktree agent profiles still pin the observe-only command shape. That leaves the agent
commit lane discovering routing without enforcing the routed proof set at the first profile-managed
boundary.

This change closes that gap where the live contract actually lives: the control-plane profile
wiring. The profile should choose explicit execution at the earliest safe commit boundary, while the
universal gate itself remains observe-only by default for every other caller.

______________________________________________________________________

## What Changes

In scope:

- Switch the tracked `interactive` and `unattended` agent profiles to call
  `run_universal_gate --stage commit --execute` as the first pre-commit command.
- Update the shared-worktree collaboration profile contract and focused tests so the explicit
  execute form becomes the canonical tracked command.
- Validate that agent commit orchestration still runs the remaining scoped checks after the
  universal gate command.

Out of scope:

- Git hook, CI, or manual CLI default behavior changes.
- New proof routing, new proof authorities, or new source-driven implicit execution semantics.
- Universal-gate report or telemetry aggregation changes beyond the existing execution events.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=shared-worktree collaboration profiles pin explicit
  universal-gate execution as the first commit guardrail; facet:lifecycle=runtime;
  facet:consumer=agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/agents/profiles/interactive.toml](../../../../.config/tooling/agents/profiles/interactive.toml)
  - [.config/tooling/agents/profiles/unattended.toml](../../../../.config/tooling/agents/profiles/unattended.toml)
  - [.config/tooling/repo/execution_boundary.toml](../../../../.config/tooling/repo/execution_boundary.toml)
  - [tests/unit/di_effect_cli/test_agent_profiles.py](../../../../tests/unit/di_effect_cli/test_agent_profiles.py)
  - [tests/unit/di_effect_cli/test_agents_commands.py](../../../../tests/unit/di_effect_cli/test_agents_commands.py)
  - [tests/unit/scripts/test_check_execution_boundary.py](../../../../tests/unit/scripts/test_check_execution_boundary.py)

- Interfaces, migrations, or operational risks:

  - Agent-managed commit lanes may fail earlier and take slightly longer because they now execute
    routed proofs instead of only compiling a plan.
  - Hook and CI mirrors remain observe-only, so rollout scope stays narrow and reversible.
