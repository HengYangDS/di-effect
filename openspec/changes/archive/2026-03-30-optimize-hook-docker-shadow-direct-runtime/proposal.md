# Proposal: Optimize hook Docker shadow direct runtime

______________________________________________________________________

## Why

Serial Docker-backed hook lanes still pay one extra host Python startup for each shadow action by
spawning `python -m scripts.run.run_docker_shadow_exec` from an already-running hook interpreter.
That wrapper preserves behavior, but it adds avoidable startup and import latency to `pre-commit`
and serial `pre-push` work without increasing proof coverage.

This change removes that redundant wrapper from hot serial hook paths while keeping the CLI entrypoint
available for manual and non-hook callers.

______________________________________________________________________

## What Changes

In scope:

- add direct host-side shadow runtime APIs in `scripts.run.run_docker_shadow_exec`
- route serial `pre-commit` shadow execution through the direct runtime while preserving streamed
  output, index-lock retry, sync-back, and autofix detection behavior
- route shared shadow prepare and cleanup plus serial `pre-push` shadow steps through the same direct runtime
- keep CLI wrapper construction available for manual use and for the existing parallel capture path

Out of scope:

- redesigning parallel `pre-push` capture isolation
- changing Docker shadow proof coverage or weakening gate semantics
- fixing the separate task-worktree gitfile shadow-materialization limitation discovered during benchmarking

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=serial Docker-backed hook shadow lanes execute through direct host
  runtime adapters while preserving the retained CLI/manual boundary and proof semantics;
  facet:lifecycle=validation; facet:surface=git-hooks,cli; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `scripts/run/run_docker_shadow_exec.py`
  - `.githooks/_docker_gate.py`
  - `.githooks/_shadow_batch.py`
  - `.githooks/_pre_commit_runtime.py`
  - `.githooks/_pre_commit_execution.py`
  - `.githooks/pre-commit`
  - `.githooks/_pre_push_execution.py`
  - `.githooks/pre-push`
  - `tests/unit/scripts/test_pre_commit_hook.py`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `tests/unit/scripts/test_run_docker_shadow_exec.py`

- Interfaces, migrations, or operational risks:

  - low: serial hook lanes now call shared direct adapters instead of shelling back into a second
    Python wrapper process
  - low: parallel `pre-push` capture lanes intentionally keep the existing wrapper boundary
  - medium: full hot-path benchmarking from a linked task worktree is still blocked by the separate
    gitfile-based shadow materialization limitation, which predates this change
