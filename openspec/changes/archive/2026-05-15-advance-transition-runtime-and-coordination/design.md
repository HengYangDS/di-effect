# Design: advance-transition-runtime-and-coordination

## Fact Boundary

This change was implemented from `task/transition-runtime-and-coordination`, based on `dev` after
`97ff0adb6 feat(tooling): complete transition gates one through four`.

Current code evidence:

- Path:

  ```text
  packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/profiles.py
  ```

- `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/running.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/execution.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/scenarios.py`
- Path:

  ```text
  packages/di-effect-cli/src/di_effect_cli/control_plane/state/views/coordination/sync_state/brief.py
  ```

Documentation evidence:

- `openspec/specs/kernel/spec.md`
- `openspec/specs/data-platform/spec.md`
- `openspec/specs/control-plane-coordination/spec.md`

## Decisions

### Effect Levels Are Pack Contract

`effect_levels` belongs on `TransitionPackManifest` because execution support is a pack capability,
not a caller guess. Current packs declare `dry-run` and `advise` only.

### Apply Fails Closed

`transition run --effect-level apply` now produces a blocked transaction envelope unless the pack
supports `apply` and does not mark provider execution, persistence, or mutation unsupported.

### Scenario Presets Are Current-LTS UX, Not Target Claims

`profile-template --scenario quant-data-platform` selects the current `data-pipeline` capability
pack and states that target backends remain downstream. This makes quant platform onboarding easier
without inflating current support claims.

### Coordination Brief Is A Hotset

`sync-state` now includes `coordination_brief`, a bounded active hotset with omission counts and an
archive policy. It is a small resume card, not a replacement for Chronicle or runtime records.
