# Proposal: Optimize shadow git materialization

______________________________________________________________________

## Why

Docker-backed hook lanes already avoid the slow bind-mounted worktree, and the first round of
this change already removed the largest repeated `.git/objects` copy by switching safe layouts
to git alternates.

The next dominant cost is still structural rather than semantic: the hook runtime repeatedly
re-materializes the same shadow repo snapshot inside one hook invocation even when consecutive
Docker-backed steps share the same host-visible repo state. In the current repository that
still means transferring roughly `22 MB` / `4.6k` paths for each repeated snapshot.

`pre-push` already proves that some same-invocation shadow reuse is safe for serial or parallel
segments. `pre-commit` still pays for at least one redundant snapshot between the universal-gate
mirror and the first hook-stage execution, and autofix retries need a principled refresh rule so
index-sensitive reruns stay correct.

The proof lane needs the same git-aware behavior with less repeated I/O and an explicit
same-invocation shadow-boundary contract.

______________________________________________________________________

## What Changes

In scope:

- split shadow git materialization into a copied control plane and a reused object store
- resolve the source git object directory for both local-container and host-driven docker
  execution paths
- skip `.git/objects/**` during snapshot transfer when the source object directory can be
  resolved safely
- write `.git/objects/info/alternates` inside the shadow repo so git-aware commands can
  reuse the source object store without losing correctness
- extract one shared hook shadow lifecycle helper so hook entrypoints stay thin while reusing
  the same prepare/cleanup contract
- allow one hook invocation to reuse one prepared explicit shadow root across consecutive
  Docker-backed steps that share the same host-visible repo snapshot boundary
- refresh the same explicit shadow root after host-side git/index mutations before later
  git-aware reruns reuse that location
- extend `pre-commit` to reuse one prepared shadow root across its eligible semantic batch
- keep an automatic fallback to the previous full-copy behavior when object-directory
  resolution is unavailable
- add regression tests for alternates wiring, same-invocation shadow reuse, and refresh-after-
  mutation behavior

Out of scope:

- persistent cross-invocation shadow caches
- changing proof scope or weakening hook coverage
- weakening host/container parity checks

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=shadow repo materialization may replace copied
  `.git/objects` payloads with alternates-backed object access and may reuse one explicit
  shadow root across same-invocation hook steps when the runtime preserves the same
  host-visible repo boundary or rematerializes after host mutation;
  facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=host,container; facet:consumer=human,agent;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.githooks/_shadow_batch.py`
  - `.githooks/pre-commit`
  - `.githooks/_pre_commit_execution.py`
  - `.githooks/_pre_commit_flow.py`
  - `.githooks/_pre_push_execution.py`
  - `scripts/run/run_docker_shadow_exec.py`
  - `tests/unit/scripts/test_run_docker_shadow_exec.py`
  - `tests/unit/scripts/test_pre_commit_hook.py`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `openspec/changes/optimize-shadow-git-materialization/`

- Interfaces, migrations, or operational risks:

  - Git alternates reuse the source object store only when the object directory can be
    resolved safely.
  - Same-invocation shadow reuse is limited to explicitly prepared roots and must stop or
    rematerialize before any later step that depends on host mutations made after the prepared
    snapshot.
  - Resolution failures preserve correctness by falling back to the previous full-copy path.
