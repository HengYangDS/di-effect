# Design: YouTrack Runtime Manager Recovery

______________________________________________________________________

## Context

The repo already had two adjacent local YouTrack surfaces:

1. `scripts.maintenance.manage_youtrack_runtime` for stack lifecycle commands
1. `scripts.run.run_youtrack_admin_recovery` for Hub admin-login repair

They were not actually one runtime contract. The stack registry still treated `youtrack` like a
Compose-only surface, so `doctor` / `recover` did not share one authoritative execution path.
At the same time, the recovery logic lived only in a script-local module that had already exceeded
the script layout boundary.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep one authoritative runtime-manager path for local YouTrack `doctor` and `recover`.
- Keep the recovery implementation package-owned so maintenance scripts and tool-stack entrypoints
  reuse the same behavior.
- Preserve cross-platform behavior by keeping all recovery surfaces Python-only.

**Non-Goals:**

- Replacing Docker Compose for normal lifecycle commands.
- Introducing a new work-tracking capability or provider policy.
- Adding hidden mutation behavior to `doctor`.
- Pulling in control-plane projection, MCP runtime policy-gate, or IDE sync convergence work that
  depends on the explicit projection/runtime stack instead of the local YouTrack recovery contract.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change youtrack-runtime-manager-recovery`
  - `openspec/specs/runtime-readiness/spec.md`

- Repo-local extensions retained:

  - `.config/tooling/repo/tool_stack_registry.toml` still declares launcher routing for tool stacks.
  - `scripts.maintenance.manage_youtrack_runtime` remains the repo-local runtime-manager wrapper for
    local YouTrack operations.
  - `check-module-layout` still enforces the script/package boundary, which is why the recovery
    implementation moves into a package module.

- Rejected parallel workflow:

  - A separate `docker compose recover` alias was rejected because Compose has no native recovery
    semantic and cannot express provider readiness or Hub admin convergence.

______________________________________________________________________

## Decisions

- Make `di_effect_tooling.work_tracking.youtrack_admin_recovery` the single implementation source.
  The module owns runtime env loading, Hub API access, plan generation, apply behavior, and JSON
  reporting.
- Keep `scripts/run/run_youtrack_admin_recovery.py` as a thin Typer wrapper.
  The wrapper preserves the existing CLI surface and env-prefix behavior while avoiding another
  script-local implementation copy.
- Make `scripts.maintenance.manage_youtrack_runtime` the sole stack-level doctor/recover dispatcher.
  Compose still owns `start`, `stop`, `restart`, and `status`, but `doctor` / `recover` first gate
  provider/runtime readiness and then call the package-owned recovery flow.
- Keep the default operational contract dry-run first.
  `doctor` remains non-mutating; only `recover` sets `apply=True`.

______________________________________________________________________

## Risks / Trade-offs

- Risk: `recover` now performs real Hub mutations through a more visible stack-level path.
  Mitigation: provider/runtime gating stays mandatory, the default command remains `doctor`, and the
  recovery report records both plan and verification status.
- Risk: moving logic into a package module could change env-prefix behavior for CLI defaults.
  Mitigation: the script wrapper still owns `prepare_cli_args(..., script_path=Path(__file__))`.
- Trade-off: the package module keeps several domain-specific orchestration functions.
  Mitigation: the code is now package-owned, lint-clean, and below the module-size threshold, which
  is a better boundary than another large script copy.

______________________________________________________________________

## Migration Plan

- Keep the existing CLI flags for `run_youtrack_admin_recovery` and `manage_youtrack_runtime`.
- Switch the `youtrack` tool-stack registry entry to the runtime-manager launcher without changing
  the user-facing `doctor` / `recover` verbs.
- Re-run targeted tests plus live local smokes so the new routing proves both dry-run and noop/apply
  paths.

______________________________________________________________________

## Open Questions

- Should other provider-specific recovery flows adopt the same package-owned implementation plus thin
  wrapper pattern, or is YouTrack the only local runtime that needs state convergence semantics today?
