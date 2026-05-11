# Tasks: Harden host env self-heal

---

## Status

- State: completed
- Progress: 9/9 completed
- Last Updated: 2026-05-11

---

## Change Preparation

- [x] 0.1 Identify the half-initialized pixi env failure mode.
- [x] 0.2 Route the contract change to `runtime-readiness`.

---

## Implementation

- [x] 1.1 Make `di-effect env python --ensure` synchronize locked dev requirements.
- [x] 1.2 Make the root `di-effect` wrapper self-heal canonical pixi env startup without system
  Python fallback.
- [x] 1.3 Update docs and regression tests for the stronger ensure contract.

---

## Validation

- [x] 2.1 Run focused host-env, command-surface, and doctor command tests.
- [x] 2.2 Run OpenSpec checks for the active change and spec deltas.
- [x] 2.3 Run shell, layout, MCP, and control-plane closeout checks.

---

## Closeout

- [x] 3.1 Archive the OpenSpec change after the implementation lands.
