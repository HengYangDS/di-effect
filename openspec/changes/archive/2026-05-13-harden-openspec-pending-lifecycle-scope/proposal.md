# Proposal: Harden OpenSpec Pending Lifecycle Scope

---

## Why

Hosted and pre-push policy runs can bind a changed-scope manifest that describes the committed diff
being validated. The OpenSpec change-completeness checker reused that generic changed-scope surface
when deciding whether archived lifecycle paths were still pending in the workspace. That made a
clean push CI checkout report a misleading advisory: archived OpenSpec paths from the commit diff
looked like a post-archive, pre-commit workspace.

The warning is repo-owned signal, so it must distinguish real workspace/index/untracked pending
state from CI diff scope.

---

## What Changes

In scope:

- Read OpenSpec pending lifecycle mutations from the real worktree/index/untracked state only.
- Ignore command-plane or CI bound changed-scope manifests for the pending lifecycle diagnostic.
- Keep duplicate active/archive slug checks unchanged.
- Add focused unit coverage for the scope boundary.
- Record the warning classification rule in CI drift guidance and OpenSpec validation semantics.

Out of scope:

- Relaxing active-change completeness requirements.
- Suppressing genuine post-archive, pre-commit advisories in a dirty local worktree.
- Changing official OpenSpec CLI lifecycle semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-pending-lifecycle-scope; reuse=extend; change=OpenSpec
  workspace consistency diagnostics must treat pending lifecycle mutations as real
  worktree/index/untracked state and must not infer pending workspace state from CI or command-plane
  bound changed-scope manifests; facet:lifecycle=validation; facet:surface=cli;
  facet:execution=host,container; facet:consumer=agent,human; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/surface/workspace_consistency.py
    ```

  - `tests/unit/di_effect_tooling/repo/openspec_change/surface/test_workspace_consistency.py`
  - `openspec/specs/openspec-validation/spec.md`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`

- Operational risks:

  - A genuine dirty post-archive local workspace must still produce the advisory before commit.
  - Push/hosted CI should not emit the advisory solely because archive paths are present in the
    commit diff.
