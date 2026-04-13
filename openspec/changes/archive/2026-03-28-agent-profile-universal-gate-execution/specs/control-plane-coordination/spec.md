# Delta for control-plane-coordination

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Shared-Worktree Collaboration Profiles Preserve Guardrail Wiring

Tracked collaboration git profiles that participate in shared-worktree commit flow MUST keep the
universal-gate pre-commit entrypoint and shared-worktree safety guardrails in the tracked files.

#### Scenario: interactive and unattended profiles prepend explicit universal gate execution

- GIVEN the tracked interactive and unattended collaboration git profiles
- WHEN the repository validates their contract
- THEN `interactive.toml` MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_interactive`
  in `pre_commit_commands`
- AND `unattended.toml` MUST prepend
  `python -m scripts.run.run_universal_gate --stage commit --execute --source agent_profile_unattended`
  in `pre_commit_commands`

#### Scenario: unattended profile stays aligned with unattended git policy semantics

- GIVEN `.config/tooling/agents/git.unattended.toml`
- AND `.config/tooling/agents/profiles/unattended.toml`
- WHEN the repository validates their shared-worktree safety contract
- THEN the tracked unattended profile MUST preserve the same values for
  `branch_strategy`, `auto_include_unrelated`, `auto_include_untracked`, `auto_commit`, `auto_push`,
  `protect_shared_worktree_branch_switch`, and `push_cooldown_seconds`
- AND `git.toml`, `git.unattended.toml`, `interactive.toml`, and `unattended.toml` MUST keep
  `protect_shared_worktree_branch_switch = true`
