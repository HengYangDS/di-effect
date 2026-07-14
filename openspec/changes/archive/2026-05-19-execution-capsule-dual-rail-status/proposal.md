# Proposal: Execution Capsule Dual Rail Status

---

## Why

The governance and capability readiness slices now have current-LTS implementation evidence, but the
global execution capsule still treats them as open implementation work. That makes the next action
stale and forces agents to infer progress from chat history or broad repo search.

The capsule should carry bounded landed/evidence/blocker refs for both rails and then select the
next safe action from remaining extraction corpus or future-gated work.

---

## What Changes

In scope:

- Mark the governance mutation-gate and capability authoring slices with current-LTS landed status,
  evidence refs, and remaining blocker refs.
- Teach the global execution capsule to skip landed slices when selecting the next action.
- Add bounded coordination summary fields for omitted/dirty worktrees and storage residue so agent
  continuation does not depend on long coordination transcripts.

Out of scope:

- Marking mutation, block, auto, provider execution, provider persistence, or target backends as
  current support.
- Deleting or mutating the archived extraction worktree worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=execution-capsule-dual-rail-status; reuse=extend; change=global
  execution capsule must expose landed slice evidence and bounded coordination summary before
  selecting the next action; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - JSON payloads gain additive status/evidence fields.
  - Summary output remains compact; detailed refs stay behind deep context commands.
