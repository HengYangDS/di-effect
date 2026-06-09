# Proposal: Execution Capsule Terminal Posture

---

## Why

The current execution capsule already sees that governance and capability current-LTS slices have
landed and that archived extraction evidence has no current-LTS actionable slices. Its selected next action
still falls back to a generic global inspection prompt. That makes agents re-open broad context even
when the machine-readable queue has reached a terminal current-LTS state and only post-LTS deferred
material remains.

The capsule should name that terminal posture directly so continuation logic can stop cleanly
without a long chat-local explanation.

---

## What Changes

In scope:

- Add bounded extraction terminal summary fields to the execution capsule.
- Select an explicit current-LTS terminal next action when extraction corpus has zero current-LTS
  actionable slices and only deferred post-LTS entries remain.
- Keep `autocontinue_allowed=false` while also making `requires_human=false`, because this is a
  machine terminal state rather than a human decision boundary.
- Prove the terminal posture in focused unit tests.

Out of scope:

- Deleting or mutating the archived extraction evidence worktree.
- Promoting deferred post-LTS entries into current-LTS implementation work.
- Provider execution, provider persistence, mutation, rollback, or target backend support.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=execution-capsule-terminal-posture; reuse=extend; change=the
  global execution capsule must expose a machine terminal current-LTS posture when retained
  extraction corpus has no actionable current-LTS slices and only deferred post-LTS material remains;
  facet:lifecycle=coordination

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - JSON output gains additive `extraction corpus` and `next_action` fields.
  - Summary output gains one compact terminal line.
  - No runtime mutation, provider execution, or archived extraction worktree mutation is introduced.
