# Proposal: Refresh cached shadow runtime

---

## Why

The current Docker-backed shadow runtime still pays repeated materialization and command-entry
overhead even when consecutive hook or script invocations can prove they are operating on the same
repo-scoped shadow cache. That wastes time in the proof lane without improving correctness.

This change captures the stricter reuse contract now implemented in the runtime: a repo-stable
cached shadow root may be refreshed and reused only when the runtime can prove the source repo
state, git metadata, and Docker alternates contract still match. The change also records the
equivalent direct `docker exec` fast path used once the gate container is already running.

---

## What Changes

In scope:

- add one package-owned Docker exec helper for running commands against an already-resolved gate
  container id
- add repo-local shadow state and transfer helpers that support cached shadow-root refresh and
  fallback
- update Docker-backed hook and script execution to reuse one repo-stable cached shadow root only
  behind explicit refresh semantics
- add regression coverage for cached shadow roots, refresh fallback, and direct Docker exec command
  assembly

Out of scope:

- introducing a new long-lived cache service or daemon outside the tracked repo runtime
- changing host-mode break-glass behavior or non-Docker proof-lane execution
- redefining the capability owner away from `proof-lane-execution`

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=docker-backed shadow execution MUST permit repo-stable cached
  shadow roots only when refresh state proves the next git-aware step still observes the correct
  source snapshot, and MAY reuse a resolved gate container id when command semantics remain
  equivalent; facet:lifecycle=runtime,validation; facet:surface=cli,docs;
  facet:execution=host,container; facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker` `exec.py`
    ([source][ref-1])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/workspace/materialize.py` ([source][ref-2])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/state.py` ([source][ref-3])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/transfer.py` ([source][ref-4])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/__main__.py` ([source][ref-5])
  - [`.githooks/_hook/runtime/docker_gate.py`][ref-6]
  - [`.githooks/_pre_commit/runtime/execution.py`][ref-7]
  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces` `test_execution_boundary.py`
    ([source][ref-8])
  - [`tests/unit/di_effect_tooling/repo/`][ref-9]
  - [`tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/shadow/`][ref-10]
  - [`tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/test_exec.py`][ref-11]

- Interfaces, migrations, or operational risks:

  - cached shadow roots now retain repo-scoped state under tracked cache directories, so stale-state
    deletion and refresh fallback must remain mandatory on mismatch or refresh failure
  - direct `docker exec` reuse is an implementation optimization only; the observable proof-lane
    command contract must remain equivalent to the compose-based path

[ref-1]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/exec.py
[ref-10]: ../../../../tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/shadow/
[ref-11]: ../../../../tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/test_exec.py
[ref-2]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/workspace/materialize.py
[ref-3]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/state.py
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/transfer.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/__main__.py
[ref-6]: ../../../../.githooks/_hook/repo/surfaces/docker.py
[ref-7]: ../../../../.githooks/_pre_commit/runtime/groups/execution.py
[ref-8]: ../../../../tests/unit/di_effect_tooling/repo/policy/checks/surfaces/test_execution_boundary.py
[ref-9]: ../../../../tests/unit/di_effect_tooling/repo/
