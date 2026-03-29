# Proposal: Optimize shadow git materialization

---

## Why

Docker-backed hook lanes already avoid the slow bind-mounted worktree, but one large copy
still remains inside `scripts.run.run_docker_shadow_exec`: every shadow materialization
copies the full `.git` object store into the shadow root before any proof command runs.

In the current repository, `git count-objects -v` reports a packed object payload above
`66 MB`. Re-copying that payload per shadow materialization is a structural cost, not a
proof requirement.

The proof lane needs the same git-aware behavior with less repeated I/O.

---

## What Changes

In scope:

- split shadow git materialization into a copied control plane and a reused object store
- resolve the source git object directory for both local-container and host-driven docker
  execution paths
- skip `.git/objects/**` during snapshot transfer when the source object directory can be
  resolved safely
- write `.git/objects/info/alternates` inside the shadow repo so git-aware commands can
  reuse the source object store without losing correctness
- keep an automatic fallback to the previous full-copy behavior when object-directory
  resolution is unavailable
- add regression tests for alternates wiring and fallback behavior

Out of scope:

- persistent cross-invocation shadow caches
- changing hook ordering, proof scope, or sync-back semantics
- weakening host/container parity checks

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=shadow repo materialization may replace copied
  `.git/objects` payloads with alternates-backed object access while preserving the same
  git-visible proof surface and automatic fallback semantics;
  facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=host,container; facet:consumer=human,agent;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:
  - `scripts/run/run_docker_shadow_exec.py`
  - `tests/unit/scripts/test_run_docker_shadow_exec.py`
  - `tests/unit/scripts/test_pre_commit_hook.py`
  - `tests/unit/scripts/test_pre_push_hook.py`
  - `openspec/changes/optimize-shadow-git-materialization/`
- Interfaces, migrations, or operational risks:
  - Git alternates reuse the source object store only when the object directory can be
    resolved safely.
  - Resolution failures preserve correctness by falling back to the previous full-copy path.
