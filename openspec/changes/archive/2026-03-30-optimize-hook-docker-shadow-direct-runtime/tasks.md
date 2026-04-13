# Tasks: Optimize hook Docker shadow direct runtime

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope stays limited to serial hook shadow hot paths and shared lifecycle adapters.
- [x] 0.2 Route the change to `proof-lane-execution` and keep the CLI/manual boundary explicit.
- [x] 0.3 Record the cross-boundary design because the change touches hook entrypoints and shared runtime helpers.

______________________________________________________________________

## Implementation

- [x] 1.1 Add direct host-side shadow runtime helpers in `scripts.run.run_docker_shadow_exec` without removing the CLI path.
- [x] 1.2 Route serial `pre-commit` Docker shadow execution through the direct runtime while preserving streamed output and retry semantics.
- [x] 1.3 Route shared shadow prepare/cleanup and serial `pre-push` Docker shadow steps through the same direct runtime.
- [x] 1.4 Update affected tests to assert direct-runtime behavior instead of wrapper command text.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted unit tests for `pre-commit`, `pre-push`, and `run_docker_shadow_exec`.
- [x] 2.2 Run `python -m ruff check` on changed hook/runtime/test files.
- [x] 2.3 Run `python -m scripts.run.run_policy --mode fast --changed-only` and record the remaining repo-level blockers plus direct-vs-wrapper hot-path measurements.
- [x] 2.4 Commit, push, and hand off the separate task-worktree gitfile shadow-materialization follow-up if it remains unresolved.
