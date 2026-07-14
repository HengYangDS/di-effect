# Proposal: advance-transition-runtime-and-coordination

## Summary

Advance the shared transition kernel after gates 1-4 by landing controlled execution envelopes,
current-LTS scenario presets, and bounded coordination briefs.

## Motivation

The previous transition profile flow could explain, check, plan, and run side-effect-free
observe/advise projections, but it did not expose the runtime transaction boundary as a first-class
contract. Agents also still needed to inspect larger coordination payloads to recover the active
parallel-work picture.

## Scope

- Add pack-level `effect_levels`.
- Add controlled transition execution envelopes and fail-closed `apply` behavior.
- Add profile-template scenarios for external projects and quant data-platform capability planning.
- Add bounded `coordination_brief` projection to sync-state.
- Keep all current LTS behavior runtime floor compatible and side-effect-free unless a future pack
  explicitly adds execution closure.

## Non-Goals

- Do not execute proofs, providers, evidence writes, Chronicle writes, projections, or mutations.
- Do not claim target data-platform backends as current support.
- Do not alter archived extraction evidence worktree state.
