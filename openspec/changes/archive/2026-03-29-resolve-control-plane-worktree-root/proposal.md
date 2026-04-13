# Proposal: Resolve control-plane worktree root from the current checkout

______________________________________________________________________

## Why

The control-plane CLI currently derives its repository root from the installed package path.
In an isolated `git worktree`, that points back at the canonical checkout instead of the
current checkout root. The result is incorrect `task.files`, incorrect branch context, and
control-plane state written under the wrong worktree even though the operator launched the
command from the isolated checkout.

The invariant is straightforward: when the control-plane runs inside one repo checkout, it
must bind to that checkout's root and state paths. Falling back to the installed-package root
is only acceptable when the current working directory is not a recognizable repository checkout.

______________________________________________________________________

## What Changes

In scope:

- make control-plane path resolution prefer the current checkout root when the command runs
  inside a repo-like checkout
- fix the shared repo-root helper used by control-plane-adjacent commands so current checkout
  context wins over an older installed checkout
- preserve fallback to the canonical installed-package root when the current working directory
  does not resolve to a recognizable checkout
- add regression coverage for nested isolated worktree execution and the non-checkout fallback

Out of scope:

- redesigning global `di_effect_tooling.repo.root.repo_root()` semantics for all tooling
- changing control-plane claim, task, or branch policies beyond root selection
- changing `AGENTS_DIR` override behavior

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=control-plane commands MUST bind their repo root and
  default `var/tools/agents` state paths to the current checkout root when launched inside an
  isolated worktree or other repo checkout, while preserving canonical fallback outside a
  recognizable checkout; facet:lifecycle=runtime,coordination; facet:surface=cli;
  facet:execution=host; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/root.py`
  - [`packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py`](../../../../packages/di-effect-cli/src/di_effect_cli/agents/io/paths.py)
  - [`tests/unit/di_effect_cli/test_agents_core.py`](../../../../tests/unit/di_effect_cli/test_agents_core.py)
  - [`tests/unit/di_effect_tooling/test_repo_root.py`](../../../../tests/unit/di_effect_tooling/test_repo_root.py)
  - [`openspec/changes/archive/2026-03-29-resolve-control-plane-worktree-root/`](./)

- Interfaces, migrations, or operational risks:

  - isolated worktrees now resolve control-plane state relative to the checkout they were run from
  - callers outside a recognizable checkout still fall back to the canonical installed-package root
