# Design: Tighten handoff proof routing

______________________________________________________________________

## Context

The governance kernel deliberately allows proof selection to cross claim boundaries when a proof
set declares matching `path_scopes`.

That mechanism is not the problem here. The problem is the data bound to it:

- `collaboration-runtime` currently attaches `handoff-recovery-contract`;
- the proof scope still includes stale or over-broad paths such as `scripts/**` and
  `var/tools/agents/**`; and
- `run_policy` already uses a narrower handoff surface tied to the handoff generator, checker, and
  handoff report roots.

That mismatch makes the universal gate claim resolver look semantically wrong even though the
resolver itself is behaving as designed.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- keep handoff proof routing limited to handoff-specific surfaces;
- align universal-gate routing with the current agent-neutral handoff roots; and
- add regression coverage that protects the intended routing behavior.

**Non-Goals:**

- redesign `governance_kernel.py` proof-selection semantics;
- invent a new collaboration-runtime proof model in the same change; and
- broaden the universal gate from observe mode into a new execution authority.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - change-local proposal, design, tasks, and delta spec artifacts

- Repo-local extensions retained:

  - `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml` as the tracked governance-kernel snapshot
  - `scripts/run/run_universal_gate.py` as the observe-mode compiler entrypoint
  - targeted repo-local regression tests for routing behavior

- Rejected parallel workflow:

  - special-casing handoff proof selection inside `governance_kernel.py` instead of correcting the
    tracked registry snapshot data

______________________________________________________________________

## Decisions

- Keep cross-claim proof selection and fix the proof scope data instead.
- Treat `var/reports/agent_session_handoffs/**` and `var/artifacts/handoffs/**` as the canonical
  handoff state surfaces for universal-gate routing.
- Remove stale `var/tools/agents/**` handoff scope from the kernel registry snapshot.
- Stop using handoff proof as a proxy commit-stage proof for generic collaboration-runtime config
  files.
- Keep handoff-specific script wiring in scope so generator/checker and related policy wiring still
  trigger the handoff proof.

______________________________________________________________________

## Risks / Trade-offs

- Risk: generic `.config/tooling/agents/**` edits may no longer trigger any commit-stage proof.
  Mitigation: accept that temporary gap explicitly and follow with a dedicated
  collaboration-runtime proof change instead of keeping the wrong proof attached.
- Risk: handoff routing could become too narrow and miss real handoff-wiring edits.
  Mitigation: include the generator, checker, and handoff-specific policy wiring files in the
  narrowed scope and protect them with regression tests.

______________________________________________________________________

## Migration Plan

- Add a scoped OpenSpec change for the routing correction.
- Narrow `handoff-recovery-contract` path scopes in `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`.
- Add governance-kernel and universal-gate regression tests for positive and negative routing
  cases.
- Validate the targeted routing and bootstrap checks before leaving the change active.

______________________________________________________________________

## Open Questions

- Which dedicated proof set should eventually govern generic `collaboration-runtime` paths such as
  `.config/tooling/agents/**` and `packages/di-effect-cli/src/di_effect_cli/agents/**` at commit
  stage?
