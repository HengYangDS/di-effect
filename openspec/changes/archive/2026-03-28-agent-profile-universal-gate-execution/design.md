# Design: Agent Profile Universal Gate Execution

______________________________________________________________________

## Context

`run_universal_gate` now has an explicit `--execute` mode that delegates compiled proof-set
commands in deterministic order and stops on the first failure. The tracked shared-worktree agent
profiles still call the universal gate without that flag, so the earliest agent-managed commit
boundary still only observes routing instead of enforcing it.

The live owner for that command shape is `control-plane-coordination`, because it defines which
tracked collaboration profile command is allowed to participate in shared-worktree commit flow.
`proof-lane-execution` already owns what `--execute` means, so this change should reuse that
existing behavior instead of creating a second semantic owner.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make tracked shared-worktree agent profiles fail fast on routed proof errors at the first
  profile-managed commit boundary.
- Keep `run_universal_gate` default behavior observe-only and preserve explicit execution as an
  opt-in caller choice.
- Preserve the existing downstream scoped checks after the universal gate command.

**Non-Goals:**

- Changing git hooks or CI mirrors to execute proof sets.
- Adding source-based implicit execution rules inside `run_universal_gate`.
- Reworking proof routing, telemetry shape, or agent commit orchestration.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change agent-profile-universal-gate-execution`
  - `openspec instructions <artifact> --change agent-profile-universal-gate-execution --json`
  - `openspec validate --changes agent-profile-universal-gate-execution`

- Repo-local extensions retained:

  - `.config/tooling/agents/profiles/*.toml` stays the canonical source for agent commit
    `pre_commit_commands`.
  - `.config/tooling/repo/execution_boundary.toml` and
    `scripts/checks/check_execution_boundary.py` continue to pin the exact collaboration-profile
    command contract.

- Rejected parallel workflow:

  - Implicitly auto-enabling execution inside `run_universal_gate` for specific `--source` values
    was rejected because it would hide authority, blur observe-versus-execute semantics, and make
    profile intent harder to audit.

______________________________________________________________________

## Decisions

- The first `pre_commit_commands` entry in both tracked shared-worktree agent profiles will become
  `python -m scripts.run.run_universal_gate --stage commit --execute --source ...`.
- `control-plane-coordination` owns the exact profile command contract, while
  `proof-lane-execution` continues to own the semantics of explicit universal-gate execution.
- The execution-boundary policy will pin that exact command string so config drift fails before an
  agent commit lane relies on a stale profile.
- Agent commit orchestration remains generic and continues to execute configured pre-commit commands
  in order without special handling for the universal gate.
- Hook, CI, and manual CLI defaults remain observe-only until a separate change explicitly widens
  rollout.

______________________________________________________________________

## Risks / Trade-offs

- Earlier failures can increase commit friction:

  - Mitigation: the universal gate already routes proof sets from changed paths, so the extra work
    stays scoped.

- Exact command strings are duplicated across config and tests:

  - Mitigation: keep the string pinned in execution-boundary policy and focused tests so drift is
    caught immediately.

- Rollout only covers agent profiles:

  - Mitigation: that asymmetry is intentional so the first production use stays narrow and
    observable before widening to other entrypoints.

______________________________________________________________________

## Migration Plan

- Add the change-local proposal, design, tasks, and control-plane delta spec.
- Update the tracked agent profiles and execution-boundary expectations to use explicit execution.
- Update focused unit tests that assert canonical profile commands and command expansion order.
- Run targeted validation plus real execute smoke on interactive and unattended profile paths.

______________________________________________________________________

## Open Questions

- Whether git hooks or CI mirrors should later adopt explicit universal-gate execution remains
  deferred to a follow-up change after this narrower rollout proves stable.
