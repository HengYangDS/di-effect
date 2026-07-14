# Proposal: Remote Recovery Governance Deletion

---

## Why

Changed-scope materialization treated deleted paths as if they still required target-side
activation-contract coverage. This made a legitimate deletion of the retired `.node-version`
selector fail publication gates even though the current activation contract and its archived
rationale intentionally leave that absent path unmatched.

The changed-scope runtime must model the target tree: additions, copies, modifications, renames, and
type changes can be materialized; deletions cannot.

---

## What Changes

In scope:

- Exclude deleted entries from commit-root changed-scope materialization.
- Lock the target-side diff-filter contract with a focused regression test.
- Record the required agent-harness review-trigger exclusion for the mapped test surface.

Out of scope:

- Reintroducing `.node-version` or changing its unmatched activation contract.
- Relaxing activation-contract coverage for paths that still exist in the target tree.
- Changing GitLab publication, branch, or task-worktree governance.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=target-side-changed-scope-materialization; reuse=extend;
  change=commit-root changed-scope materialization excludes deleted paths while retaining explicit
  target-side scope attribution; facet:lifecycle=implementation,validation; facet:surface=cli;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/scope_materialization.py
    ```

  - `tests/unit/di_effect_tooling/repo/changed_scope/test_materialization.py`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `docs/_meta/catalog.json`
  - `docs/_meta/fact_ledger.json`

- Interfaces, migrations, or operational risks:

  - Commit-root scope will no longer send deleted paths to target-side activation resolution.
  - Working-tree and explicit-path scope behavior remains unchanged.
