# Proposal: Close Primary Worktree Escape Hatches

______________________________________________________________________

## Why

The repository already documents one stable local workflow: the primary checkout stays on `dev`,
tracked implementation happens in linked `task/*` worktrees, and `master` is promoted only from
`dev`. That invariant still leaks in practice because the current local guardrail only blocks
ordinary staged commits from the primary checkout. A successful `git cherry-pick`, merge commit, or
rebase commit can still create tracked history from the primary checkout without ever passing
through the current `pre-commit` mutation guard.

The repository also lacks one local-first integration entrypoint that agents can use instead of raw
Git. When task work reaches the integration step, operators fall back to ad hoc `checkout`,
`cherry-pick`, or branch switching in the primary checkout. That is the real root cause: the safe
workflow is documented, but the unsafe path is still the easiest executable path.

______________________________________________________________________

## What Changes

In scope:

- Add one commit-creation hook entrypoint that enforces the existing primary-worktree mutation guard
  for `commit`, `cherry-pick`, merge-commit, and rebase commit creation paths.
- Add one local-first integration workflow that creates or reuses a dedicated linked integration
  worktree, applies a source branch there, fast-forwards `dev` from that result, and optionally
  promotes `master` from `dev` without switching the primary checkout away from `dev`.
- Update repo docs, runbook entries, and targeted regression coverage so the new local workflow is
  the canonical agent path.

Out of scope:

- Changing the hosted CI branch-promotion rule that already enforces `dev -> master` for merge or
  pull requests.
- Replacing the existing `task/*` worktree model, claim model, or PyCharm bootstrap contract.
- Requiring GitLab, a runner, or any hosted remote to complete the local branch-integration flow.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=the primary checkout commit-isolation contract must cover
  commit-creation paths beyond pre-commit and local branch promotion must run through a dedicated
  linked integration worktree while the primary checkout stays pinned to `dev`;
  facet:lifecycle=implementation,runtime; facet:surface=cli,docs; facet:consumer=agent,hybrid;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.githooks/`
  - `.config/tooling/repo/section_governance.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/`
  - `scripts/git/`
  - `tests/unit/di_effect_tooling/`
  - `tests/unit/scripts/`

- Interfaces, migrations, or operational risks:

  - Local contributors must keep repo hooks installed through `core.hooksPath=.githooks`.
  - Integration automation must fail closed on dirty integration state so it does not hide conflicts
    or overwrite task work.
