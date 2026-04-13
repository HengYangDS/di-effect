# Design: Close Primary Worktree Escape Hatches

______________________________________________________________________

## Context

The repo already has three strong pieces of the model:

- the primary checkout should stay on `dev`;
- tracked implementation belongs in linked `task/*` worktrees; and
- `master` should only promote from `dev`.

What failed was execution closure, not policy wording. The primary mutation guard lives on the
`pre-commit` hook path, so raw Git entrypoints that create commits without `pre-commit` still leave
an escape hatch. At the same time, there is no tracked local integration command that agents can
prefer over manual `checkout`, `merge`, or `cherry-pick` in the primary checkout.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Block tracked primary-checkout commit creation for ordinary commits, `cherry-pick`, merge commits,
  and rebase-created commits.
- Give agents one local-first integration command that keeps the primary checkout on `dev` while
  integrating a source branch into `dev` and optionally promoting `master` from `dev`.
- Keep task worktree and primary checkout responsibilities sharply separated.

**Non-Goals:**

- Replace hosted CI promotion checks or remote MR policy.
- Invent a second branching model beyond `task/* -> dev -> master`.
- Auto-resolve merge conflicts or preserve arbitrary dirty integration worktrees.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, delta specs, and the normal archive lifecycle.

- Repo-local extensions retained:

  - `.githooks/*` for local Git enforcement.
  - `scripts.git.create_task_worktree` and the existing primary-checkout guard scripts.
  - Branch-promotion policy helpers under `di_effect_tooling.repo`.

- Rejected parallel workflow:

  - Manual primary-checkout integration or remote-only promotion. That would keep the unsafe path
    simpler than the safe path and would fail in local-only Git environments.

______________________________________________________________________

## Decisions

- Use `prepare-commit-msg` as the missing commit-entry guard.
  Git commit creation flows for `cherry-pick`, merge commits, and rebase-created commits pass
  through `prepare-commit-msg` even when they bypass `pre-commit`. Reusing the existing branch and
  mutation guards there closes the proven escape hatch without changing the mutation-check logic.
- Keep `pre-commit` as fast feedback.
  `prepare-commit-msg` closes the bypass path; `pre-commit` still gives earlier feedback for normal
  staged commits. The two hooks are complementary, not redundant.
- Introduce one dedicated linked integration worktree.
  The integration step gets its own canonical sibling worktree and its own non-primary branch so the
  primary checkout never needs to leave `dev`.
- Promote locally first, push optionally.
  The integration script must complete local `task/* -> dev -> master` coordination without hosted
  CI, GitLab, or runner state. Remote push stays optional and additive.
- Fail closed on dirty or ambiguous integration state.
  The integration worktree must be clean before reset or replay. Source branches with merge commits
  are rejected so the promotion path remains deterministic and reviewable.

______________________________________________________________________

## Risks / Trade-offs

- More local structure: one extra hook and one extra linked worktree.
  Mitigation: both are canonical, fixed-path surfaces rather than ad hoc operator state.
- Integration script complexity: branch replay and promotion logic add more Git automation.
  Mitigation: keep the script local-first, fast-forward-oriented, and covered by targeted unit tests.
- Hook strictness: a new guard could surprise users who previously relied on manual cherry-pick in
  the primary checkout.
  Mitigation: failure messages will point directly to the task worktree or integration-worktree
  commands.

______________________________________________________________________

## Migration Plan

- Add the new hook entrypoint and wire it to the shared primary-worktree guards.
- Add the integration-worktree helper plus the local integration script.
- Update docs and runbook entries so the new integration command becomes the default path.
- Validate with targeted unit tests, OpenSpec change completeness, and the relevant fast policy or
  script-level checks.

______________________________________________________________________

## Open Questions

- None currently. The remaining work is implementation and validation, not design discovery.
