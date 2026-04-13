# Modern Tooling Replacement Matrix

- **Status**: Active
- **Last Updated**: 2026-04-13
- **Reference map**: [Architecture Map and Progress Ledger](eco-004-architecture-map-and-progress-ledger.md)

______________________________________________________________________

## Purpose

Evaluate which repo-local environment and tooling mechanisms should remain custom kernel, which
should collapse into thin adapters, and which should be replaced by mature external tooling.

______________________________________________________________________

## First-Principles Boundary

- `tao`: invariants such as SSOT, DRY, MECE, SOLID, worktree-first execution, local-only
  `task/*` branches, and Docker-first runtime boundaries. This layer is repo-owned and
  non-replaceable.
- `kernel`: tracked contracts that the repo must own, such as branch/worktree policy, change
  governance, bootstrap order, and the selection of the canonical local environment authority.
  This layer is repo-owned and non-replaceable.
- `projection`: tools that evaluate, activate, or render local environments and task surfaces. This
  layer is replaceable, but only if it does not introduce a second authority.
- `surface`: CLI wrappers, shell hooks, IDE sync, devcontainers, and remote projections. This
  layer is freely replaceable if expression and enforcement improve.

Rule: a framework may replace projection or surface, but it must not silently become a shadow
kernel.

______________________________________________________________________

## Current Repo State

Canonical local-environment authority currently lives in:

- [`.config/tooling/repo/host_env.toml`](../../../.config/tooling/repo/host_env.toml)
- [`.config/tooling/conda/environment.yml`](../../../.config/tooling/conda/environment.yml)
- [`env_management.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/env_management.py)

Thin or residual shells currently live in:

- [`manage_host_env.py`](../../../scripts/env/manage_host_env.py)
- [`install_requirements.py`](../../../scripts/env/install_requirements.py)
- [`requirements_management.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements_management.py)
- [`justfile`](../../../justfile)

The substrate is now singular again, but the projection layer is still fragmented across legacy
requirements wrappers and task shells.

______________________________________________________________________

## Evaluation Criteria

1. No second authority for Python, PATH, or dependency semantics.
1. Reproducible across worktrees, machines, CI, and local repair flows.
1. Compatible with the repo's multi-worktree local collaboration model.
1. Keeps Docker as runtime/service authority unless a stronger replacement is explicitly chosen.
1. Reduces repo-owned code instead of merely relocating duplication.
1. Preserves or improves IDE, MCP, and automation interoperability.

______________________________________________________________________

## Replacement Matrix

| Tool                | Best role in this repo                            | Can replace                                                                                                         | Must not replace                                                                       | Verdict                                                                                                 |
| ------------------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `mise`              | Developer-global tool/runtime projection          | ad hoc tool pinning, selected task wrappers, generated shell/devcontainer helpers                                   | canonical host env authority, Python/PATH ownership for the repo, local secrets policy | Useful as an optional projection, not as the repo's upper authority                                     |
| `direnv` / `.envrc` | Local shell auto-activation and local env loading | shell boilerplate for local `.env` files and optional activation hooks                                              | canonical Python environment ownership, shared PATH policy, repo task semantics        | Useful only as a subordinate activation layer                                                           |
| `pixi`              | Project environment authority candidate           | current conda env creation flow, requirements lock/install wrappers, some task orchestration, compatibility exports | repo governance kernel, worktree policy, Docker runtime policy                         | Strongest candidate for authoritative replacement                                                       |
| `devenv`            | Full Nix-based environment platform               | environment, tasks, services, git hooks, containers, secret loading                                                 | repo governance kernel; should not silently absorb Docker/runtime authority            | Powerful but too large a worldview shift for the current migration stage                                |
| `devbox`            | Simpler Nix-based shell/service platform          | local shells, scripts, services, `.env` loading, generated devcontainers/dockerfiles/direnv files                   | repo governance kernel, canonical runtime policy                                       | Better than hand-rolled shell bootstrap, but weaker fit than `pixi` for current conda-aligned substrate |

______________________________________________________________________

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

`direnv` is not an environment authority. It is a shell hook that loads directory-local state. It
is valuable for untracked local secrets or automatic activation, but if it owns Python or PATH
semantics directly then the repo acquires a second control plane.

In this repo, `.envrc` is acceptable only when it does one of two things:

- loads untracked local env files
- activates an already canonical environment via the environment tool's own shell hook

Anything stronger would recreate the `.venv` / `poetry` / `uv` fragmentation that the current
convergence work is removing.

### `pixi`

`pixi` is the only evaluated tool that is close to a real authority replacement rather than a
second surface. It aligns with the repo's current conda-compatible direction while also solving
several current custom layers at once:

- one manifest and one lock model
- conda plus PyPI resolution
- multi-environment and multi-platform workspaces
- export back to `environment.yml` for compatibility
- tasks that already understand environment selection

This means `pixi` could replace:

- most of the logic in [`requirements_management.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements_management.py)
- most of the logic in [`install_requirements.py`](../../../scripts/env/install_requirements.py)
- much of the custom environment-install contract currently encoded via conda plus generated lock
  files
- part of the task runner surface now spread across [`justfile`](../../../justfile)

`pixi` still must not replace repo governance, branch/worktree semantics, or Docker runtime policy.
It replaces environment projection and solving, not the repo's `tao` or kernel.

### `devenv`

`devenv` is elegant and expressive, but it is a bigger replacement than this repo currently needs.
If promoted to primary authority, it would not just replace local environment setup. It would also
pull in Nix as a new lower substrate for packages, tasks, services, tests, git hooks, and
containers.

That breadth is powerful, but it also risks violating "if not necessary, do not add entities" by
turning a current environment convergence problem into a total worldview migration.

### `devbox`

`devbox` is lighter than `devenv` and has good projection features, especially around isolated
shells, scripts, services, `.env` loading, and generated outputs. It is a credible replacement for
shell bootstrap clutter, but it is still fundamentally a Nix-shell platform rather than a
convergence of the repo's current conda-compatible authority.

For this repo, `devbox` is more interesting as a local developer convenience surface than as the
canonical project environment kernel.

______________________________________________________________________

## Recommendation

### Decision

`mise + .envrc` should not become the repo's upper replacement.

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

1. Keep `manage_host_env.py` as the canonical thin wrapper until a `pixi` pilot proves equivalent
   or stronger onboarding, repair, and CI flows.

1. Build a `pixi` pilot that covers:

   - Python + non-Python tool bootstrap
   - lock discipline
   - multi-environment tasks
   - `environment.yml` export compatibility
   - shell activation

1. If the pilot passes, retire repo-owned requirements install logic and collapse `just` env/task
   wrappers around `pixi run`.

______________________________________________________________________

## Current Working Rule

Until a `pixi` migration is proven:

- current host env contract remains authoritative
- retired bootstrap recipe surfaces must not be reintroduced
- `mise` and `.envrc` must not be introduced as a second authority plane
