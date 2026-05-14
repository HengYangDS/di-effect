# Proposal: Fix coordination carriers and preflight

---

## Why

The local-first control plane already records shared task state, leases, handoffs, presence, and
Chronicle events, but several carriers could still grow beyond useful agent context. Large Chronicle
reference lists, unbounded board projections, and stale presence files make the coordination surface
harder to trust because agents must scan too much historical or irrelevant state before acting.

The same gap appears at mutation time. A current agent can have a locally valid command path while a
peer task worktree is dirty or a task-worktree bootstrap has failed in a way that should disable
further mutation. Those cases need fail-closed readiness before this repository can be used as the
coordination root for broader capability and governance work.

---

## What Changes

In scope:

- Bound high-cardinality Chronicle reference fields when new rows are projected.
- Bound legacy Chronicle rows at load time so old large rows do not flood read surfaces.
- Add an explicit dry-run-capable `di-effect control-plane compact` operation that archives the
  original Chronicle file before physical rewrite.
- Bound generated board task file previews.
- Archive stale file-backed presence records before live coordination awareness is computed.
- Fail closed for mutating control-plane readiness when peer worktrees are dirty.
- Persist and enforce a current-worktree mutation-disabled marker after task-worktree post-create
  bootstrap failure.
- Cover the changed behavior with focused unit tests and command smoke checks.

Out of scope:

- Performing the real shared Chronicle compaction while another task worktree remains dirty.
- Replacing the local-first control-plane authority model with implicit provider writes.
- Designing the final DI+Effect dual-rail capability and governance architecture.
- Introducing a second coordination ledger or a separate compatibility surface.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=coordination-carriers-and-mutation-preflight; reuse=extend;
  change=coordination carriers are bounded by default and mutating readiness fails closed when
  shared worktree context is unsafe; facet:surface=cli,docs; facet:lifecycle=runtime,validation;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `di-effect control-plane compact`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/compact.py`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/control/convergence.py`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/control/worktrees/intent.py
    ```

  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/runtime/presence.py`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/views/_board_tasks.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/compaction.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/envelopes.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/loading.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/control_plane/convergence.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/cli/worktree/create.py`
  - `tests/unit/di_effect_cli/test_control_plane_board_tasks.py`
  - `tests/unit/di_effect_cli/test_control_plane_compact.py`
  - `tests/unit/di_effect_cli/test_control_plane_presence.py`
  - `tests/unit/di_effect_cli/test_control_plane_worktree_intent.py`
  - `tests/unit/di_effect_tooling/repo/chronicle/test_compaction.py`

- Interfaces, migrations, or operational risks:

  - `di-effect control-plane compact --dry-run --json` reports byte savings and truncation counts
    without rewriting the shared Chronicle.
  - `di-effect control-plane compact` rewrites the Chronicle only after archiving the original file.
  - Mutating readiness becomes stricter when peer worktrees are dirty; read-only inspection remains
    available.
  - Stale presence files move to archive rather than being deleted, preserving recovery evidence.
