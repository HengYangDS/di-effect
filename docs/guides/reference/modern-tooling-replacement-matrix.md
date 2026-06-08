---
Status: stable
Date: 2026-04-14
---

# Modern Tooling Replacement Matrix

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Host Environment Governance][planning-architecture-ledger]

---

## Purpose

Evaluate which repo-local environment and tooling mechanisms should remain custom kernel, which
should collapse into thin adapters, and which should be replaced by mature external tooling.

---

## First-Principles Boundary

- `tao`: invariants such as SSOT, DRY, MECE, SOLID, worktree-first execution, local-only `task/*`
  branches, and Docker-first runtime boundaries. This layer is repo-owned and non-replaceable.
- `kernel`: tracked contracts that the repo must own, such as branch/worktree policy, change
  governance, bootstrap order, and the selection of the canonical local environment authority. This
  layer is repo-owned and non-replaceable.
- `projection`: tools that evaluate, activate, or render local environments and task surfaces. This
  layer is replaceable, but only if it does not introduce a second authority.
- `surface`: CLI wrappers, shell hooks, IDE sync, devcontainers, and remote projections. This layer
  is freely replaceable if expression and enforcement improve.

Rule: a framework may replace projection or surface, but it must not silently become a shadow
kernel.

---

## Current Repo State

Canonical local-environment authority now lives in:

- [`.config/tooling/repo/host_env.toml`](../../../.config/tooling/repo/host_env.toml)
- [`pixi.toml`](../../../pixi.toml)
- [`pixi.lock`](../../../pixi.lock)
- [`reconciliation.py`][implementation-host-reconciliation]

Thin or residual shells live in:

- [`manage_host_env.py`][implementation-host-env-cli]
- [`install_requirements.py`][implementation-requirements-cli]
- [`installation.py`][implementation-requirements-installation]
- [`justfile`](../../../justfile)

The substrate is singular again. `pixi` now owns materialized host environments; the remaining
repo-owned residue is the lock-first requirements sync wrapper and a thin CLI surface.

---

## Evaluation Criteria

1. No second authority for Python, PATH, or dependency semantics.
1. Reproducible across worktrees, machines, CI, and local repair flows.
1. Compatible with the repo's multi-worktree local collaboration model.
1. Keeps Docker as runtime/service authority unless a stronger replacement is explicitly chosen.
1. Reduces repo-owned code instead of merely relocating duplication.
1. Preserves or improves IDE, MCP, and automation interoperability.

---

## Replacement Matrix

| Tool                | Best role in this repo                            | Can replace                                                                                       | Must not replace                                                                       | Verdict                                                                                                 |
| ------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `mise`              | Developer-global tool/runtime projection          | ad hoc tool pinning, selected task wrappers, generated shell/devcontainer helpers                 | canonical host env authority, Python/PATH ownership for the repo, local secrets policy | Useful as an optional projection, not as the repo's upper authority                                     |
| `direnv` / `.envrc` | Local shell auto-activation and local env loading | shell boilerplate for local `.env` files and optional activation hooks                            | canonical Python environment ownership, shared PATH policy, repo task semantics        | Useful only as a subordinate activation layer                                                           |
| `pixi`              | Project environment authority                     | prior host-env creation flow, requirements lock/install wrappers, some task orchestration         | repo governance kernel, worktree policy, Docker runtime policy                         | Selected authority; remaining work is residue collapse, not candidate evaluation                        |
| `devenv`            | Full Nix-based environment platform               | environment, tasks, services, git hooks, containers, secret loading                               | repo governance kernel; should not silently absorb Docker/runtime authority            | Powerful but too large a worldview shift for the current migration stage                                |
| `devbox`            | Simpler Nix-based shell/service platform          | local shells, scripts, services, `.env` loading, generated devcontainers/dockerfiles/direnv files | repo governance kernel, canonical runtime policy                                       | Better than hand-rolled shell bootstrap, but weaker fit than `pixi` for current conda-aligned substrate |

---

## Tool-by-Tool Judgment

### `mise`

Use `mise` only if the problem is "install or pin developer-facing tools" rather than "define the
project's canonical environment". It is strong at versioned tools, env vars, tasks, and generated
auxiliary surfaces, but that is still projection, not kernel.

In this repo, `mise` is a good candidate for machine-local tool convenience only, for example:

- pinning non-Python global tools that should not live inside the repo
- generating convenience surfaces for shells or devcontainers
- replacing part of `justfile` only after the environment authority is already singular

It is not a good candidate for canonical repo environment authority because the repo needs explicit
workspace semantics, dependency solving, lock discipline, and exportable compatibility with the
current conda-oriented baseline.

### `direnv` / `.envrc`

`direnv` is not an environment authority. It is a shell hook that loads directory-local state. It is
valuable for untracked local secrets or automatic activation, but if it owns Python or PATH
semantics directly then the repo acquires a second control plane.

In this repo, `.envrc` is acceptable only when it does one of two things:

- loads untracked local env files
- activates an already canonical environment via the environment tool's own shell hook

Anything stronger would recreate the `.venv` / `poetry` / `uv` fragmentation that the current
convergence work is removing.

### `pixi`

`pixi` is now the selected environment authority. The repo no longer treats a conda-style external
env as canonical. Instead, each worktree materializes its own tracked host env under `.pixi/`, while
`pixi.lock` plus the global pixi package cache preserve reproducibility and parallelism.

- one manifest and one lock model
- conda plus PyPI resolution
- multi-environment and multi-platform workspaces
- tasks that already understand environment selection

This means `pixi` could replace:

- most of the logic in [`installation.py`][implementation-requirements-installation]
- most of the logic in [`install_requirements.py`][implementation-requirements-cli]
- much of the custom environment-install contract encoded via conda plus generated lock files
- part of the task runner surface now spread across [`justfile`](../../../justfile)

`pixi` still must not replace repo governance, branch/worktree semantics, or Docker runtime policy.
It replaces environment projection and solving, not the repo's `tao` or kernel.

### `devenv`

`devenv` is elegant and expressive, but it is a bigger replacement than this repo needs. If promoted
to primary authority, it would not just replace local environment setup. It would also pull in Nix
as a new lower substrate for packages, tasks, services, tests, git hooks, and containers.

That breadth is powerful, but it also risks violating "if not necessary, do not add entities" by
turning a current environment convergence problem into a total worldview migration.

### `devbox`

`devbox` is lighter than `devenv` and has good projection features, especially around isolated
shells, scripts, services, `.env` loading, and generated outputs. It is a credible replacement for
shell bootstrap clutter, but it is still fundamentally a Nix-shell platform rather than a
convergence of the repo's current host-env authority.

For this repo, `devbox` is more interesting as a local developer convenience surface than as the
canonical project environment kernel.

---

## Recommendation

### Decision

`mise + .envrc` must not become the repo's upper replacement.

Reason:

- it would split authority between tool/runtime projection (`mise`) and shell activation (`direnv`)
- it still would not solve the project-level environment and lock model cleanly
- it would reintroduce PATH and Python ownership ambiguity

### Preferred Target Shape

1. Keep repo governance, worktree policy, and Docker runtime boundaries repo-owned.
1. Treat `pixi` as the only serious candidate to replace the current environment substrate.
1. If `direnv` is used, restrict it to `pixi shell-hook` activation or local env file loading.
1. Keep `mise` optional and machine-local only, or do not adopt it at all.

### Practical Migration Order

1. Keep `manage_host_env.py` as the canonical thin wrapper over `pixi` until any remaining residue
   is collapsed into native pixi tasks or retired.
1. Remove obsolete conda assumptions from docs, checks, and bootstrap flows.
1. Evaluate whether the current requirements-sync wrapper can be collapsed further into pixi-native
   dependency surfaces without creating a second SSOT.

---

## Current Working Rule

Current working rule:

- the pixi-backed host env contract is authoritative
- retired conda bootstrap surfaces must not be reintroduced
- `mise` and `.envrc` must not be introduced as a second authority plane

[implementation-host-env-cli]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py
[implementation-host-reconciliation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/runtime/reconciliation.py
[implementation-requirements-cli]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/__main__.py
[implementation-requirements-installation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/runtime/installation.py
[planning-architecture-ledger]: ../../planning/archive/ecosystem/eco-004-architecture-map-and-progress-ledger.md
