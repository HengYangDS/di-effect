# Proposal: Integration Mutation Signing Isolation

---

## Why

The dedicated integration worktree already isolates hooks for internal replay and fast-forward
operations. It still inherits a developer's global `commit.gpgsign=true`, so a synthetic
`cherry-pick` or archive-normalization commit can fail when the host signing provider is not
available. That blocks otherwise clean local closeout without improving the provenance of an
internal integration mutation.

---

## What Changes

In scope:

- Scope signing disablement to the existing internal hook-isolated task-branch mutation path.
- Preserve ordinary developer commit signing and all global Git configuration.
- Add regression coverage for the complete internal Git invocation shape.

Out of scope:

- Changing user, repository, or global Git signing configuration.
- Disabling signing for direct developer commits, submit-branch publication, or remote actions.
- Introducing a second integration workflow.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=internal-integration-mutation-signing-isolation;
  reuse=extend; change=hook-isolated replay and promotion mutations also disable commit signing
  locally; facet:lifecycle=runtime; facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/lifecycle/runtime.py`
  - task-branch lifecycle and integration workflow unit tests
  - `openspec/specs/control-plane-coordination/spec.md`

- Operational risk: only internal mutations receive the process-local override; failures in normal
  developer signing remain visible and unchanged.
