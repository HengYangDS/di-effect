# Design: Optimize hook Docker shadow direct runtime

______________________________________________________________________

## Context

The repository already has one canonical Docker shadow runtime in
`script.run.run_docker_shadow_exec`, but serial git-hook paths were not reusing it directly.
Instead, hooks built wrapper commands that launched a second host Python interpreter only to parse
arguments and call back into the same runtime.

That layering kept behavior correct but violated the intended thin-hook boundary and left measurable
hot-path startup overhead in serial Docker-backed `pre-commit` and `pre-push` execution.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- remove redundant host Python wrapper startup from serial hook shadow execution
- keep hooks thin by pushing the behavior into shared runtime and adapter layers
- preserve streamed output, retry semantics, shadow-root reuse, and sync-back behavior
- keep CLI/manual compatibility and the existing parallel capture boundary intact

**Non-Goals:**

- redesigning parallel `pre-push` worker capture or concurrency semantics
- changing Docker shadow materialization behavior or proof coverage
- introducing a separate host-only proof lane

______________________________________________________________________

## Decisions

- Decision: `run_docker_shadow_exec` remains the single runtime authority.
  The CLI entrypoint still uses it, but hooks now also reuse direct host-side helpers from the same module.
- Decision: `.githooks/_docker_gate.py` stays the hook-local adapter boundary.
  Hooks call thin direct adapters there instead of importing runtime details broadly.
- Decision: shared shadow lifecycle helpers depend on prepare/cleanup behavior injection rather than
  on CLI wrapper command builders.
- Decision: pre-commit keeps index-lock retry and streamed-output capture by lifting retry from a
  command-only helper to a generic completed-operation helper.
- Decision: parallel `pre-push` worker execution keeps the wrapper-command path for now because its
  deterministic output capture isolation is a separate concern.

______________________________________________________________________

## Risks / Trade-offs

- Risk: direct serial execution could lose autofix retry detection if stdout capture changed.
  Mitigation: keep the completed-process contract and regression tests for scoped autofix reruns.
- Risk: direct execution could regress hook retry semantics.
  Mitigation: reuse the same index-lock conflict detection via a new operation-level retry helper.
- Risk: optimization work could drift into broader shadow-materialization redesign.
  Mitigation: keep the discovered task-worktree gitfile issue explicitly out of scope for this change.

______________________________________________________________________

## Validation Plan

- run targeted unit tests for `pre-commit`, `pre-push`, and `run_docker_shadow_exec`
- run `ruff check` on changed hook/runtime/test files
- run `python -m scripts.run.run_policy --mode fast --changed-only` and record the remaining
  repo-level blockers separately from code regressions
- compare retained wrapper and new direct hot-path execution in a reuse benchmark

______________________________________________________________________

## Open Questions

- Should a follow-up change normalize gitfile-based linked worktrees during shadow materialization so
  task-worktree Docker benchmarks and first-use prepare flows become reliable?
