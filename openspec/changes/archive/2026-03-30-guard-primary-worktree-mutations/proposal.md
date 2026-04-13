# Proposal: Guard primary worktree mutations

## Why

The repository already has half of the worktree rule in executable form:

- the primary checkout must stay on `dev`;
- linked task worktrees carry `task/*` implementation branches; and
- control-plane claim and commit coordination already reject some primary-checkout misuse.

The gap is that the workflow still allows a direct `git add` + `git commit` path from the primary
checkout. That is the failure mode behind agents editing on `dev` directly: the shared coordination
root is still usable as an implementation workspace unless the operator voluntarily stops.

This needs one local-first closure rule. It must work with plain local git, without assuming
GitLab, GitHub, hosted runners, or any remote service exists.

______________________________________________________________________

## What Changes

- add one local mutation check that rejects tracked staged commits from the primary checkout while
  preserving linked task worktree commits
- wire that check into the tracked pre-commit hook so direct git commits and agent-driven commit
  flows fail closed before commit creation
- strengthen tracked agent entry surfaces so implementation work started from the primary checkout
  is redirected into a linked task worktree with the canonical bootstrap command
- add targeted regression coverage for the mutation check and pre-commit integration

Out of scope:

- remote-only enforcement through GitLab, GitHub, or hosted runners
- hard-locking arbitrary human IDE branch switches outside the Agent workflow
- changing the existing promotion rule `task/* -> dev -> master`

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=the primary checkout MUST stay coordination-only for tracked
  repo changes, local commit entrypoints MUST reject staged tracked mutations from that checkout,
  and tracked agent instructions MUST redirect implementation into linked task worktrees;
  facet:lifecycle=implementation,runtime; facet:surface=cli,docs; facet:consumer=agent,hybrid;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- [`scripts/checks/check_primary_worktree_mutation.py`](../../../../scripts/checks/check_primary_worktree_mutation.py)
- [`.githooks/pre-commit`](../../../../.githooks/pre-commit)
- [`tests/unit/scripts/test_check_primary_worktree_mutation.py`](../../../../tests/unit/scripts/test_check_primary_worktree_mutation.py)
- [`tests/unit/scripts/test_pre_commit_hook.py`](../../../../tests/unit/scripts/test_pre_commit_hook.py)
- [`AGENTS.md`](../../../../AGENTS.md)
- [`rules/agents/agents.md`](../../../../rules/agents/agents.md)
- [`docs/guides/reference/ide-tooling.md`](../../../../docs/guides/reference/ide-tooling.md)
- [`docs/guides/reference/runbook-registry.md`](../../../../docs/guides/reference/runbook-registry.md)
- [`.aiassistant/rules/repo-baseline.md`](../../../../.aiassistant/rules/repo-baseline.md)
