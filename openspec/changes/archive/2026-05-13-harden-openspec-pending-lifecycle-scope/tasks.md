# Tasks: Harden OpenSpec Pending Lifecycle Scope

---

## Status

- State: in-progress
- Progress: 6/6 completed
- Last Updated: 2026-05-13

---

## Diagnosis

- [x] 0.1 Confirm the remote/pre-push warning is caused by bound changed-scope archive paths, not a
  dirty workspace.
- [x] 0.2 Classify external package-manager warnings separately from repo-owned OpenSpec warnings.

---

## Implementation

- [x] 1.1 Limit OpenSpec pending lifecycle detection to real worktree/index/untracked state.
- [x] 1.2 Add focused unit coverage proving bound changed-scope manifests are not consumed for this
  diagnostic.
- [x] 1.3 Update OpenSpec validation semantics and CI drift guidance.

---

## Validation

- [x] 2.1 Run focused tests, OpenSpec validation checks, local GitLab emulator proof, and GitHub act
  proof before archiving this change.
