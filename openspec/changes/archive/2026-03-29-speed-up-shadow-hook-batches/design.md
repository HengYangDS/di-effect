# Design: Speed up shadow hook batches

______________________________________________________________________

## Context

The repository already proved one important first-principles point: Docker bind mounts are
the bottleneck, so the right execution surface is a container-local shadow repo instead of
the live bind-mounted worktree. That removed the slowest filesystem path, but the hook
runtime still kept paying repeated setup costs around the shadow repo:

- parallel hook batches could reuse one prepared shadow root, but consecutive serial
  Docker-backed steps could not
- every shadow materialization asked git for tracked files and untracked files in separate
  subprocess calls before building the tar stream
- every `sync_back='worktree'` run asked the shadow repo for modified, deleted, and
  untracked paths through three separate git subprocesses before it could copy results back

The invariant is unchanged: proof coverage and scope must stay the same. Only the repeated
snapshot work should shrink.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- reuse one prepared shadow root across consecutive serial hook steps when the steps are
  Docker-backed, read-only, and explicitly marked safe for reuse
- keep `.githooks/pre-push` as a thin planner and move lifecycle details into the private
  execution helper
- reduce one redundant git subprocess from each shadow materialization without changing the
  selected snapshot set
- reduce shadow sync-back delta discovery to one git subprocess while preserving modified,
  deleted, untracked, and rename semantics

**Non-Goals:**

- reuse shadow roots across `sync_back='worktree'` flows
- introduce persistent caching between hook invocations
- change hook routing, proof scope, or host-safe policy decisions

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change <slug>`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `.githooks/pre-push`
  - `.githooks/_pre_push_execution.py`
  - `scripts.run.run_docker_shadow_exec`

- Rejected parallel workflow:

  - reusing the same shadow root across `pre-commit` autofix retries, because
    `sync_back='worktree'` changes the correctness model and needs a separate design

______________________________________________________________________

## Decisions

- Decision: serial shadow reuse is a segment-level execution concern.

  - Rationale: the entrypoint should keep planning and timing aggregation, while the helper
    owns prepare, reuse, and cleanup behavior.

- Decision: only consecutive eligible serial steps may share one shadow root.

  - Rationale: crossing a host-executed or non-reusable step would risk carrying a stale
    snapshot across a semantic boundary.

- Decision: reuse stays opt-in through `shared_shadow_safe`.

  - Rationale: the planner already carries the read-only safety decision; the executor
    should not invent a second truth surface.

- Decision: snapshot enumeration should collapse duplicate tracked and untracked probes.

  - Rationale: one combined `git ls-files --cached --others --exclude-standard -z` query
    returns the same file universe with one less subprocess per materialization.

- Decision: sync-back delta discovery should use one porcelain-status parser as the single
  truth surface.

  - Rationale: `git status --porcelain=v1 -z --untracked-files=all` can describe modified,
    deleted, untracked, and rename states in one pass, which removes duplicate probing and
    centralizes path classification logic.

- Decision: `pre-commit` remains unchanged in this round.

  - Rationale: `sync_back='worktree'` means host state and shadow state can diverge between
    autofix retries, so a correct reuse strategy needs a separate design.

______________________________________________________________________

## Risks / Trade-offs

- Risk: serial reuse could cross an unsafe boundary and hide repo mutations.

  - Mitigation: restrict reuse to consecutive steps that are both Docker-backed and
    `shared_shadow_safe=True`, and clean immediately when the segment ends.

- Risk: the optimization may have little immediate impact while all current runnable
  `pre-push` steps are host-safe.

  - Mitigation: still land the executor capability now, because it removes a known full-path
    bottleneck whenever Docker-backed serial proof steps are reintroduced or forced.

- Risk: collapsing git probes could miss one file class.

  - Mitigation: retain the same metadata and extra artifact collection, and cover the merged
    probe with unit tests.

______________________________________________________________________

## Migration Plan

- add serial shared-shadow execution to `.githooks/_pre_push_execution.py`
- route `.githooks/pre-push` serial groups through the helper
- collapse snapshot file discovery to one combined git probe
- collapse sync-back delta discovery to one porcelain-status probe and one shared parser
- validate with targeted Ruff and hook-shadow unit tests

______________________________________________________________________

## Open Questions

- Should a later round design a correctness-preserving shadow reuse strategy for
  `pre-commit` autofix retries with `sync_back='worktree'`?
