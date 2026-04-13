# Design: Env Hardening

______________________________________________________________________

## Context

This change crosses three adjacent but distinct behavior families:

- contributor bootstrap now converges on one tracked host environment contract rather than a mix of
  inline `pip`, `uv`, `conda`, or per-worktree baseline recipes;
- mutable control-plane state must stay bound to the active linked checkout even when a claim starts
  from the primary checkout; and
- proof surfaces that discover CLI apps must understand package-owned entrypoint boundaries after
  governed Typer/config migrations.

The branch already carries the implementation work. The remaining gap is to record the capability
ownership cleanly enough that OpenSpec and policy gates can validate the change as one coherent
hardening slice.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep one canonical contributor host env (`di-effect` on Python `3.12`) and one shared install
  surface for governed bootstrap flows.
- Keep task claims, executions, and worktree bootstrap aligned on the active linked checkout and
  shared agents runtime directory.
- Keep CLI inventory, completion, smoke, and changed-only policy targeting aligned on the real
  package-owned CLI app roots.

**Non-Goals:**

- Introduce new supported long-lived contributor baselines.
- Change remote publication or archive lifecycle policy.
- Redesign package topology beyond the repairs needed to keep governed CLI entrypoints discoverable.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - the active-change lifecycle under `openspec/changes/`
  - the live `runtime-readiness`, `control-plane-coordination`, and `proof-lane-execution`
    capability specs

- Repo-local extensions retained:

  - `scripts.env.manage_host_env`, `scripts.env.install_requirements`, and
    `scripts.ops.bootstrap_local_workspace` as the governed local bootstrap layer
  - `scripts.sync.sync_pycharm_sdk` as the optional IDE alignment surface
  - the checkout-aware execution registry and CLI inventory/completion helpers under
    `packages/di-effect-tooling/` and `packages/di-effect-cli/`

- Rejected parallel workflow:

  - keeping docs, CI, IDE sync, and control-plane mutation on separate inline env/state
    assumptions, because that preserves the drift this hardening slice is removing

______________________________________________________________________

## Decisions

- Decision: the tracked host-env contract lives in `.config/tooling/repo/host_env.toml`, and
  governed bootstrap surfaces reuse that contract rather than re-declaring env names, Python
  minors, or forbidden local env paths inline.
- Decision: governed install surfaces call `python -m scripts.env.install_requirements` instead of
  duplicating lockfile selection logic across CI templates, docs, justfile shortcuts, and host-env
  apply flows.
- Decision: claim bootstrap from the primary checkout re-runs inside the canonical linked task
  worktree before mutable claim/execution state is persisted, and execution-registry resolution is
  keyed by the active runtime context rather than by one process-global path assumption.
- Decision: CLI proof surfaces discover package-owned entrypoints through shared inventory and
  doctor-entry helpers after Typer migrations, so helper modules remain implementation details
  instead of standalone smoke/completion targets.

______________________________________________________________________

## Risks / Trade-offs

- Risk: a single canonical host env raises the bar on hosts that do not have a conda-compatible
  manager installed. Mitigation: `bootstrap_env --tool legacy` still exposes compatibility recipes
  without making them the authoritative contributor path.
- Risk: a shared execution registry can leak stale state across worktrees if runtime resolution is
  wrong. Mitigation: claims persist checkout metadata, runtime helpers normalize the state root, and
  targeted tests cover execution lookup and worktree binding.
- Risk: stricter CLI entrypoint discovery can miss future commands if they bypass the inventory
  helpers. Mitigation: completion, smoke, and inventory checks all reuse the same discovery layer.

______________________________________________________________________

## Migration Plan

- Land the OpenSpec change alongside the existing code and generated-artifact updates in the task
  worktree.
- Keep the change active until `python -m scripts.run.run_policy --mode fast` passes again.
- Archive the change during normal task closeout after live-spec synchronization is ready.

______________________________________________________________________

## Open Questions

- None.
