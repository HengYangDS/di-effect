# Design: Optimize shadow git materialization

---

## Context

The repository already proved that container-local shadow worktrees are the right execution
surface for Docker-backed hooks. The remaining cost is inside shadow setup itself:

- tracked and untracked file discovery was already collapsed into one git probe
- sync-back delta discovery was already collapsed into one porcelain-status probe
- the shadow runtime still copied the full `.git` object store into each materialized
  shadow root

That last cost is disproportionately large because `.git/objects` is the dominant part of
the transferred metadata, while most hook commands only need readable object access, not a
fresh private copy of every packed object.

The invariant stays unchanged: proof coverage, git-aware behavior, and host/container parity
must remain intact.

---

## Goals / Non-Goals

**Goals:**

- reduce shadow materialization I/O by avoiding repeated `.git/objects` copies
- keep `.githooks/pre-commit` and `.githooks/pre-push` as thin orchestration surfaces
- preserve git-aware behavior for both local-container and host-driven docker execution
- retain a correctness-preserving fallback path when alternates cannot be resolved

**Non-Goals:**

- introducing a persistent object cache service
- changing hook routing or proof selection rules
- removing the existing full-copy behavior when the environment cannot support alternates

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:
  - `openspec new change <slug>`
  - `openspec validate --changes`
- Repo-local extensions retained:
  - `scripts.run.run_docker_shadow_exec`
  - hook entrypoints that already call the shadow runtime
- Rejected parallel workflow:
  - hard-coding the container repo root path into the shadow runtime, because object-dir
    resolution should keep following git truth rather than a second invented path contract

---

## Decisions

- Decision: copy git control files separately from git object storage.
  - Rationale: the shadow repo needs its own `HEAD`, index, refs, and transient state, but
    it does not need a fresh copy of immutable packed objects every time.
- Decision: prefer git alternates when the source object directory can be resolved.
  - Rationale: alternates preserve git object visibility while removing the largest repeated
    transfer from shadow setup.
- Decision: keep the local `.git/objects` directory writable inside the shadow root.
  - Rationale: git alternates are read-through for source objects while still allowing the
    shadow repo to create new local objects if a proof command needs them.
- Decision: preserve a full-copy fallback when object resolution fails.
  - Rationale: correctness is the hard boundary; unsupported layouts must keep working even
    if they lose the optimization.
- Decision: resolve object directories through git instead of filesystem guesses.
  - Rationale: `git rev-parse --path-format=absolute --git-path objects` handles git’s own
    layout semantics better than duplicated path logic.

---

## Risks / Trade-offs

- Risk: alternates still read some objects from the bind-mounted source repo.
  - Mitigation: the heavy bulk copy disappears, while occasional read-through access keeps
    correctness and is materially cheaper than copying the whole object store every time.
- Risk: non-standard git layouts could break if the runtime assumes a directory-form `.git`.
  - Mitigation: alternates are only used when the object directory resolves cleanly; the
    previous full-copy path remains the fallback.
- Risk: host-driven docker execution could drift from local-container execution.
  - Mitigation: both paths resolve object directories explicitly and use matched regression
    coverage.

---

## Migration Plan

- resolve the source git object directory for local-container shadow materialization
- resolve the source git object directory inside the gate container for host-driven runs
- exclude `.git/objects/**` from copied metadata when alternates are available
- write `.git/objects/info/alternates` into the shadow repo after extraction
- validate with targeted Ruff and hook-shadow unit tests

---

## Open Questions

- Should a later round promote source object reuse into a longer-lived container-local cache
  when some proof lanes become git-object heavy rather than file heavy?
