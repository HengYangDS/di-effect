# Tasks

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-05-23

## 1. Implementation

- [x] 1.1 Add the shared hosted policy cache surface initializer script.
- [x] 1.2 Replace duplicated GitLab cache initialization with the shared script.
- [x] 1.3 Replace duplicated GitHub cache initialization with the shared script.
- [x] 1.4 Re-run the initializer from hosted finalization paths before cache save/upload.
- [x] 1.5 Restrict hosted GitLab policy cache writes to the policy job.
- [x] 1.6 Make repo-owned policy cache keys repository-relative.
- [x] 1.7 Make persistent repo-owned policy cache fingerprints content-based and checkout-neutral.

## 2. Verification

- [x] 2.1 Update focused tests for initializer ownership, finalization calls, and shfmt-stable cache
  keep-file assertions.
- [x] 2.2 Update focused tests for hosted GitLab cache single-writer semantics.
- [x] 2.3 Add focused worktree-neutral cache-key and fingerprint tests.
- [x] 2.4 Run template sync check, focused tests, OpenSpec validation, and fast policy.

## Status

Archived. Implementation and verification are complete.
