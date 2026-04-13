# Proposal: Refresh cached shadow runtime

______________________________________________________________________

## Why

The current Docker-backed shadow runtime still pays repeated materialization and command-entry overhead even when consecutive hook or script invocations can prove they are operating on the same repo-scoped shadow cache. That wastes time in the proof lane without improving correctness.

This change captures the stricter reuse contract now implemented in the runtime: a repo-stable cached shadow root may be refreshed and reused only when the runtime can prove the source repo state, git metadata, and Docker alternates contract still match. The change also records the equivalent direct `docker exec` fast path used once the gate container is already running.

______________________________________________________________________

## What Changes

In scope:

- add one package-owned Docker exec helper for running commands against an already-resolved gate container id
- add repo-local shadow state and transfer helpers that support cached shadow-root refresh and fallback
- update Docker-backed hook and script execution to reuse one repo-stable cached shadow root only behind explicit refresh semantics
- add regression coverage for cached shadow roots, refresh fallback, and direct Docker exec command assembly

Out of scope:

- introducing a new long-lived cache service or daemon outside the tracked repo runtime
- changing host-mode break-glass behavior or non-Docker proof-lane execution
- redefining the capability owner away from `proof-lane-execution`

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=docker-backed shadow execution MUST permit repo-stable cached shadow roots only when refresh state proves the next git-aware step still observes the correct source snapshot, and MAY reuse a resolved gate container id when command semantics remain equivalent; facet:lifecycle=runtime,validation; facet:surface=cli,docs; facet:execution=host,container; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/docker_exec.py`](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docker_exec.py)
  - [`scripts/run/docker_shadow_materialization.py`](../../../../scripts/run/docker_shadow_materialization.py)
  - [`scripts/run/docker_shadow_state.py`](../../../../scripts/run/docker_shadow_state.py)
  - [`scripts/run/docker_shadow_transfer.py`](../../../../scripts/run/docker_shadow_transfer.py)
  - [`scripts/run/run_docker_shadow_exec.py`](../../../../scripts/run/run_docker_shadow_exec.py)
  - [`.githooks/_docker_gate.py`](../../../../.githooks/_docker_gate.py)
  - [`.githooks/_pre_commit_execution.py`](../../../../.githooks/_pre_commit_execution.py)
  - [`tests/unit/scripts/test_pre_commit_hook.py`](../../../../tests/unit/scripts/test_pre_commit_hook.py)
  - [`tests/unit/scripts/test_pre_push_hook.py`](../../../../tests/unit/scripts/test_pre_push_hook.py)
  - [`tests/unit/scripts/test_run_docker_shadow_exec.py`](../../../../tests/unit/scripts/test_run_docker_shadow_exec.py)
  - [`tests/unit/di_effect_tooling/repo/test_docker_exec.py`](../../../../tests/unit/di_effect_tooling/repo/test_docker_exec.py)

- Interfaces, migrations, or operational risks:

  - cached shadow roots now retain repo-scoped state under tracked cache directories, so stale-state deletion and refresh fallback must remain mandatory on mismatch or refresh failure
  - direct `docker exec` reuse is an implementation optimization only; the observable proof-lane command contract must remain equivalent to the compose-based path
