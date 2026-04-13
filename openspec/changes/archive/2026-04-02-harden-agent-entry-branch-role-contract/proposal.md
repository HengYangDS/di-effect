# Proposal: Harden agent entry branch-role contract

## Why

The repository already has the right branch-promotion semantics in policy and hooks: `task/*` and
`integration/*` are local-only roles, and `submit/*` is the only developer-publishable remote
review branch. The weak point is the entry layer consumed by agents and host adapters.

If entrypoint guidance mentions only "use a linked `task/*` worktree" but does not also restate the
branch-role contract, a host can still synthesize the wrong advice and tell contributors to publish
`task/*` directly. That creates a second, lower-authority workflow dialect at the exact point where
operators expect canonical instructions.

______________________________________________________________________

## What Changes

- Elevate branch-role semantics into the tracked agent entry contract: `task/*` and
  `integration/*` stay local-only, and `submit/*` is the only developer-publishable remote branch.
- Require tracked entrypoints and thin host adapters to direct remote review publication to
  `python -m scripts.git.export_submit_branch task/<task-id> --push` and local closure to
  `python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.
- Harden the agent-guide contract check so required markers are matched semantically instead of by
  fragile line wrapping.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=tracked agent and host entrypoint guidance MUST mirror the
  branch role contract used by local hooks and hosted promotion policy; `task/*` and
  `integration/*` MUST remain local-only publication roles, `submit/*` MUST remain the only
  developer-publishable remote review branch, and tracked remediation guidance MUST point to the
  explicit export/closeout repo commands; facet:lifecycle=execution,validation;
  facet:surface=docs,script; facet:consumer=agent,human; facet:authority=repo-local

______________________________________________________________________

## Impact

- [`AGENTS.md`](../../../../AGENTS.md)
- [`rules/agents/agents.md`](../../../../rules/agents/agents.md)
- [`.aiassistant/rules/repo-baseline.md`](../../../../.aiassistant/rules/repo-baseline.md)
- [`.aiassistant/rules/self-review.md`](../../../../.aiassistant/rules/self-review.md)
- [`.config/tooling/repo/agent_guide_contract.toml`](../../../../.config/tooling/repo/agent_guide_contract.toml)
- [`scripts/checks/check_agent_guide_contract.py`](../../../../scripts/checks/check_agent_guide_contract.py)
- [`tests/unit/scripts/test_check_agent_guide_contract.py`](../../../../tests/unit/scripts/test_check_agent_guide_contract.py)
- [`docs/onboarding/contributing.md`](../../../../docs/onboarding/contributing.md)
- [`docs/guides/reference/ide-tooling.md`](../../../../docs/guides/reference/ide-tooling.md)
