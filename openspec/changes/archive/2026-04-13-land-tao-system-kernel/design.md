# Design: Land Tao System Kernel

______________________________________________________________________

## Context

The repository now has the correct kernel direction:

`tao -> subject -> transition -> chronicle`

But the active `task/kernel-convergence` worktree is still semantically over-broad. It mixes:

1. constitutional kernel text,
1. continuity and chronicle convergence,
1. MCP and command-surface splits,
1. package topology and metadata policy,
1. Temporal and Docker runtime policy,
1. OpenSpec and docs compaction.

That mixed state creates one immediate problem: the branch is no longer cleanly explained by the
current active OpenSpec changes.

This change exists to restore one explicit program boundary before the repository continues deeper
destructive convergence.

## Goals / Non-Goals

### Goals

- bind branch-wide Tao-system landing to one active program-level change
- require semantic fracture before further branch widening
- keep the landing aligned with `tao`, ADR-039, ADR-041, and DEC-009
- frontload proof and continuity rules needed to survive chat loss, operator handoff, and long
  execution windows

### Non-Goals

- fully implement every detached slice in this single OpenSpec increment
- redefine official OpenSpec lifecycle semantics
- introduce new truth centers for policy, eventing, or runtime orchestration

## Official vs Repo-Local Boundary

Official OpenSpec lifecycle remains the authority for:

1. active change existence,
1. delta specs,
1. archive semantics.

Repo-local layers remain additive only:

1. Tao text and blueprint planning,
1. changed-scope proof scripts,
1. continuity capsules and handoff projections,
1. package and docs compaction tooling.

This change therefore reuses official OpenSpec semantics and adds no second lifecycle dialect.

## Decisions

### 1. One program-level change owns the branch-wide Tao-system landing

The branch currently exceeds the scope of the narrow active changes already present in the
workspace.

Therefore one explicit program-level change is required to own:

1. the full semantic landing story,
1. the fracture plan,
1. the remaining detached slices.

### 2. Oversized convergence work closes through semantic slices

Directory-based or time-based batching is not enough.

Each detached slice must have:

1. one dominant semantic center,
1. one owner map,
1. one proof closure,
1. one explainable staging boundary.

### 3. `tao` remains the only constitutional source text

The branch already trends in the correct direction by deleting `system/charter.md` and expanding
`system/tao.md`.

That direction is accepted:

1. `tao` owns constitutional source text,
1. ADR owns durable architecture,
1. DEC owns durable collaboration and tooling policy,
1. specs own live behavioral requirements.

### 4. Canonical local runtime remains worktree-first, Temporal-backed, and Docker-first

The landing does not reopen platform selection.

It keeps:

1. `git worktree` as local mutation substrate,
1. GitLab as remote projection,
1. Temporal as durable transition executor,
1. Docker-first runtime ownership for canonical local services, including PostgreSQL when it is
   part of the governed stack.

### 5. One subject must converge on one owner across packages and docs

The landing only succeeds if repeated code hosts and repeated explanation surfaces are forced to
converge.

This means:

1. package extraction must reduce owner duplication,
1. doc compaction must reduce topic duplication,
1. new owners must not be added until reuse or extraction has been judged explicitly.

## Risks / Trade-offs

### Risk: umbrella change becomes another vague bucket

Mitigation:

- the umbrella change is valid only because `BP-027` constrains it to semantic slices
- each slice still needs its own proof closure and closeout discipline

### Risk: the branch remains too large during transition

Mitigation:

- detach known-ready slices first
- stop widening branch scope outside the selected slice
- keep continuity artifacts current after each detached batch

### Risk: proof costs become too high

Mitigation:

- enforce changed-scope proof first
- reserve repo-wide proof for slice boundaries that truly need it

## Migration Plan

1. publish the full landing plan and fracture plan

1. repair active OpenSpec completeness regressions already present in the workspace

1. bind the branch to this program-level change

1. detach known-ready slices first:

   1. MCP and command-surface convergence
   1. chronicle and transition runtime substrate
   1. handoff and continuity projection surfaces

1. land constitutional, proof, runtime, docs, and package slices in that order unless evidence
   forces reprioritization

1. archive the change only after the branch is no longer a mixed mega-batch

## Open Questions

- what exact package-fold order inside the shared substrate slice minimizes proof cost the most
- which changed-scope proof gates should become fully blocking before the largest package folds
- whether docs index refresh should happen per slice or once after the normative docs slice closes
