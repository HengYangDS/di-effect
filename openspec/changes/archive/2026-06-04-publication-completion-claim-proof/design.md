# Design: publication-completion-claim-proof

---

## Decision

`publication_complete` is ready only when all of the following local facts hold:

- `local_task_complete` is ready.
- The current checkout is a Git checkout and is clean.
- The task branch exists.
- The task branch is an ancestor of `origin/dev` and `origin/master`.
- `var/evidence/ci/remote-pipelines.events.jsonl` contains retained successful remote CI
  observations for the current published `origin/dev` and `origin/master` SHAs.

---

## Rationale

This matches the branch-role contract: `task/*` is local-only, `submit/*` is remote review, and
`dev`/`master` are the public publication refs. It also matches the existing remote CI evidence
model, which deliberately compares retained success observations against local remote-tracking refs
without fetching or calling provider APIs.

The dirty checkout check prevents a local worktree with uncommitted changes from borrowing success
evidence for an older public SHA. Missing proof is reported as a claim gap, not silently promoted.
