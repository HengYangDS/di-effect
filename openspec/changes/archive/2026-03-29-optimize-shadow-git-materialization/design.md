# Design: Optimize shadow git materialization

______________________________________________________________________

## Context

The repository already proved that container-local shadow worktrees are the right execution
surface for Docker-backed hooks. The remaining cost is inside shadow setup itself:

- tracked and untracked file discovery was already collapsed into one git probe
- sync-back delta discovery was already collapsed into one porcelain-status probe
- the shadow runtime used to copy the full `.git` object store into each materialized
  shadow root
- even after alternates removed that bulk metadata copy, hook entrypoints still repeated the
  remaining full repo snapshot transfer when consecutive Docker-backed steps shared the same
  host-visible repo state

That remaining cost is still disproportionately large because the snapshot contains roughly
`22 MB` of repo content across `4.6k` paths, while many hook steps only need one already-
prepared shadow root for the current invocation boundary.

`pre-push` already reuses prepared roots for safe serial or parallel segments. `pre-commit`
still re-materializes between the universal-gate mirror and the first hook-stage run, and any
future reuse must keep git index semantics correct after host-side `git add` during autofix
retries.

The invariant stays unchanged: proof coverage, git-aware behavior, and host/container parity
must remain intact.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- reduce shadow materialization I/O by avoiding repeated `.git/objects` copies
- reduce same-invocation snapshot transfer by reusing one prepared explicit shadow root when
  the hook still operates on the same host-visible repo state
- keep `.githooks/pre-commit` and `.githooks/pre-push` as thin orchestration surfaces
- preserve git-aware behavior for both local-container and host-driven docker execution
- retain a correctness-preserving fallback path when alternates cannot be resolved
- refresh reused shadow roots before later git-aware reruns that follow host-side git/index
  mutations

**Non-Goals:**

- introducing a persistent object cache service
- changing hook routing or proof selection rules
- removing the existing full-copy behavior when the environment cannot support alternates
- reusing stale shadow git metadata after the host repo has changed inside the same hook
  invocation

______________________________________________________________________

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

______________________________________________________________________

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

- Decision: reuse explicit shadow roots only within one hook invocation and one unchanged
  host-visible repo snapshot boundary.

  - Rationale: the prepared root is valid only while the host repo state observed by later
    git-aware commands remains equivalent to the prepared snapshot.

- Decision: allow a sync-back writer step to consume the prepared root as the final step of
  that shared boundary.

  - Rationale: a read-only mirror and the first write-capable proof step can share one
    prepared snapshot when no host mutation occurs between them; sync-back happens only after
    the writer finishes.

- Decision: rematerialize the explicit shadow root after host-side git/index mutation before
  later reruns.

  - Rationale: autofix retries may call host `git add`, which changes index-sensitive proof
    behavior; reusing stale shadow metadata across that boundary would be incorrect.

- Decision: move shadow prepare/cleanup into one shared helper module.

  - Rationale: `pre-commit` and `pre-push` need the same lifecycle contract, and the hook
    entrypoints should orchestrate rather than reimplement it.

______________________________________________________________________

## Risks / Trade-offs

- Risk: alternates still read some objects from the bind-mounted source repo.

  - Mitigation: the heavy bulk copy disappears, while occasional read-through access keeps
    correctness and is materially cheaper than copying the whole object store every time.

- Risk: aggressive shadow reuse could hide host-side index mutations from later git-aware
  reruns.

  - Mitigation: only the initial same-snapshot segment reuses the prepared root; reruns after
    host mutation rematerialize the same explicit root before execution.

- Risk: non-standard git layouts could break if the runtime assumes a directory-form `.git`.

  - Mitigation: alternates are only used when the object directory resolves cleanly; the
    previous full-copy path remains the fallback.

- Risk: host-driven docker execution could drift from local-container execution.

  - Mitigation: both paths resolve object directories explicitly and use matched regression
    coverage.

______________________________________________________________________

## Migration Plan

- resolve the source git object directory for local-container shadow materialization
- resolve the source git object directory inside the gate container for host-driven runs
- exclude `.git/objects/**` from copied metadata when alternates are available
- write `.git/objects/info/alternates` into the shadow repo after extraction
- extract shared shadow prepare/cleanup helpers from the pre-push execution layer
- reuse one prepared shadow root across eligible pre-commit semantic steps
- rematerialize the same explicit root for autofix reruns after host-side staging
- validate with targeted Ruff and hook-shadow unit tests

______________________________________________________________________

## Open Questions

- Should a later round promote source object reuse into a longer-lived container-local cache
  when some proof lanes become git-object heavy rather than file heavy?
