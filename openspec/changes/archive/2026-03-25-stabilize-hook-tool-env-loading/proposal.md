# Proposal: Stabilize Hook Tool Env Loading

______________________________________________________________________

## Why

Git hooks currently start Docker-backed gate services by pointing `docker compose` at
the autonomy compose file, but they do not resolve the repository's canonical tools env
file first. On machines without a populated process env, compose interpolation fails on
tracked autonomy variables, which forces contributors to bypass the hook chain with
`--no-verify`.

The repository already has a canonical env-resolution contract in
`di_effect_tooling.repo.env`. This change should reuse that contract inside the hook
entrypoints so commit and push flows stay deterministic without introducing a second
default source.

______________________________________________________________________

## What Changes

In scope:

- Route Docker-backed git hook startup through the canonical tools env resolver with the existing `.env.tools.local` to `.env.tools.example` fallback chain.
- Update hook compose invocations and setup hints to use the resolved env file consistently for `ps`, `up`, and `exec`.
- Add a live quality requirement covering canonical env resolution for Docker-backed hook lanes.

Out of scope:

- Changing autonomy compose service topology or tracked env keys.
- Replacing Docker-backed gates with host-mode execution.
- Redesigning general tool launcher behavior outside git hooks.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `quality`: primary invariant=git hook proof lanes must stay runnable through canonical repository env resolution; via=proof-lane-execution; change=require Docker-backed hook gates to resolve the canonical tools env file before compose startup.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.githooks/pre-commit](../../../../.githooks/pre-commit)
  - [.githooks/pre-push](../../../../.githooks/pre-push)
  - [.githooks/\_repo_env.py](../../../../.githooks/_repo_env.py)
  - [tests/unit/scripts/test_pre_commit_hook.py](../../../../tests/unit/scripts/test_pre_commit_hook.py)
  - [tests/unit/scripts/test_pre_push_hook.py](../../../../tests/unit/scripts/test_pre_push_hook.py)

- Interfaces, migrations, or operational risks:

  - Hook behavior changes only in env-file resolution order and should preserve the existing `.env.tools.local` override path.
