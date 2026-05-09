# Proposal: Harden agent entry branch-role contract

## Why

The repository already has the right branch-promotion semantics in policy and hooks: `task/*` and
`integration/*` are local-only roles, and `submit/*` is the only developer-publishable remote review
branch. The weak point is the entry layer consumed by agents and host adapters.

If entrypoint guidance mentions only "use a linked `task/*` worktree" but does not also restate the
branch-role contract, a host can still synthesize the wrong advice and tell contributors to publish
`task/*` directly. That creates a second, lower-authority workflow dialect at the exact point where
operators expect canonical instructions.

---

## What Changes

- Elevate branch-role semantics into the tracked agent entry contract: `task/*` and `integration/*`
  stay local-only, and `submit/*` is the only developer-publishable remote branch.
- Require tracked entrypoints and thin host adapters to direct remote review publication to
  `di-effect repo task-branch export-submit task/<task-id> --push` and local closure to
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`.
- Harden the agent-guide contract check so required markers are matched semantically instead of by
  fragile line wrapping.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=tracked agent and host entrypoint guidance MUST mirror the
  branch role contract used by local hooks and hosted promotion policy; `task/*` and `integration/*`
  MUST remain local-only publication roles, `submit/*` MUST remain the only developer-publishable
  remote review branch, and tracked remediation guidance MUST point to the explicit export/closeout
  repo commands; facet:lifecycle=execution,validation; facet:surface=docs,script;
  facet:consumer=agent,human; facet:authority=repo-local

---

## Impact

- [`AGENTS.md`](../../../../AGENTS.md)
- [`rules/agents/agents.md`](../../../../rules/agents/agents.md)
- [`.aiassistant/rules/repo-baseline.md`][ref-1]
- [`.aiassistant/rules/self-review.md`](../../../../.aiassistant/rules/self-review.md)
- [`.config/tooling/repo/agent_guide_contract.toml`][ref-2]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance` `guide.py`
  ([source][ref-3])
- `tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_agent_guide.py`
  ([source][ref-4])
- [`docs/onboarding/contributing.md`](../../../../docs/onboarding/contributing.md)
- [`docs/guides/reference/ide-tooling.md`][ref-5]

[ref-1]: ../../../../.aiassistant/rules/repo-baseline.md
[ref-2]: ../../../../.config/tooling/repo/agent_guide_contract.toml
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/checks/guidance/guide.py
[ref-4]: ../../../../tests/unit/di_effect_tooling/repo/control_plane/checks/guidance/test_agent_guide.py
[ref-5]: ../../../../docs/guides/reference/ide-tooling.md
