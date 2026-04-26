---
Status: stable
Date: 2026-04-23
---

# BP-032: Convergence Velocity and Close-First Execution Protocol

- **Status**: Active
- **Last Updated**: 2026-04-23
- **Reference map**: [Blueprint Index](README.md)
- **Depends on**:

  - [system/tao.md](../../../system/tao.md)
  - [DEC-009](../../dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)
  - [BP-021](bp-021-problem-triggered-execution-and-handoff-hardening-plan.md)
  - [BP-025](bp-025-kernel-convergence-and-residue-erasure.md)
  - [BP-026](bp-026-tao-system-full-landing-plan.md)

## Purpose

Define the execution law that optimizes for convergence speed, bounded replay cost, and closeout
readiness during the `KC-LTS` landing program.

This blueprint exists because the current repository does not mainly fail on missing ideas. It
fails when task closure takes longer than task creation, and when closeout work is treated as a
tail chore instead of part of implementation.

---

## Executive Judgment

The root failure is now convergence velocity.

At repository level:

`task creation rate > task closure rate`

Inside each task:

`closure cost > implementation cost`

That produces the same recurring residue:

1. local work accumulates faster than it is judged,
2. proof and projection work pile up behind each batch,
3. handoff prose grows while recovery quality falls, and
4. large task worktrees become backlog lakes instead of integration units.

The correct operating law is:

`close faster than you create`

This blueprint does not replace [BP-026](bp-026-tao-system-full-landing-plan.md). It makes
`freeze -> fracture -> close` executable by turning it into start/stop/close rules.

---

## First-Principles Diagnosis

### A task is only real when it becomes judged fact

Implementation without proof, replayability, and integration is residue, not durable progress.

### Closeout is part of implementation, not a tail step

If a slice starts without a known closeout path, it will expand until it becomes backlog.

### Projection tax is real

Source changes, docs, generated inventories, and reports do not move at the same cadence. Forcing
them into one batch by default makes closure slow and replay expensive.

### Replay cost must stay bounded

If a paused slice cannot be resumed from one capsule plus one manifest, the slice is too large.

### Velocity beats batch size theater

The correct optimization target is not "touch more files per task". It is:

`minimum start -> proof -> integrate latency under full semantic fidelity`

---

## Core Metrics

| Metric            | Meaning                                                     | Desired direction |
| ----------------- | ----------------------------------------------------------- | ----------------- |
| `closure_latency` | time from slice start to judged integration                 | down              |
| `live_wip`        | count of unintegrated landing slices                        | down              |
| `tail_debt`       | near-finished work blocked on manifests, archive, or replay | down              |
| `replay_cost`     | effort to resume or re-land a paused slice                  | down              |

When these metrics move the wrong way, the repository should open fewer slices, not more.

---

## Core Protocol

### Law 1: No start without closeout path

Each new slice must declare, before implementation:

1. `owner_surface`
2. `proof_closure`
3. `integration_destination`
4. `file_manifest`
5. `rollback_boundary`
6. `projection_policy`

If any field is unknown, the slice is not ready to start.

### Law 2: One slice, one owner, one proof, one destination

One landing slice may have only:

1. one canonical owner surface,
2. one proof closure, and
3. one integration destination.

If a change needs more than one owner surface or more than one proof closure, split it before more
code is written.

### Law 3: Tail-close outranks new expansion

Near-finished slices must close before new slices open on the same owner family.

`near-finished` means implementation mostly exists but archive, replay, changed-only proof, or
closeout wiring is still missing.

### Law 4: Quarry and landing have different roles

`task/kernel-convergence` is a quarry. Its allowed roles are:

1. residue source,
2. evidence source,
3. continuity repair surface, and
4. slice extraction surface.

Fresh `task/*` branches are landing surfaces. Do not merge the quarry wholesale as if it were a
clean future-facing branch.

### Law 5: Source closes before projection regenerates

Default order:

`source -> proof -> integrate -> regenerate projections`

Do not make generated docs, inventories, or reports part of the primary closure path unless the
slice explicitly owns those projections.

### Law 6: Every pause writes a recovery capsule

Every paused or handed-off slice must record:

1. `next_action`
2. `recovery_commands`
3. `spec_refs`
4. `file_manifest`
5. `proof_commands`
6. `closeout_commands`

If any field is missing, the slice is not handoff-ready.

### Law 7: WIP caps attach to owner surfaces

No owner surface may carry more than one unreplayed landing slice at a time.

The point is not agent fairness. The point is to stop one owner family from turning into a new
residue lake.

### Law 8: Closeout readiness is a gate, not a retrospective

A slice is not "almost done" when its changed-only manifest, proof commands, or archive path are
still undefined.

### Law 9: Break-glass stays visible until the debt closes

If a slice uses `--force` to override coordination or closeout debt, that override must remain
visible on the active lease and control-plane read models until the lease is released.

Break-glass is not a historical footnote. It is live debt that must stay observable while it is
still consuming coordination bandwidth.

Raw reason codes are not enough. Every break-glass override must also carry one short operator note
that explains why the override is necessary now, so downstream agents do not have to reverse-engineer
intent from residue alone.

An active break-glass lease enters the same tail-close queue as handoff closeout debt and must
block further scope expansion until it is closed or explicitly re-overridden.

## Execution Surface

This protocol is enforced at the transition-capsule and task-handoff surface, not only in prose.

The active handoff closeout capsule must carry or derive:

1. `owner_surface`
2. `proof_closure`
3. `integration_destination`
4. `projection_policy`
5. `rollback_boundary`
6. `file_manifest`
7. `spec_refs`
8. `recovery_commands`
9. `proof_commands`
10. `closeout_commands`

The active lease surface must also preserve break-glass state when overrides happen:

1. `forced`
2. `force_override_reasons`
3. `force_note`
4. one steady-state board/status projection of active break-glass tasks

Operational focus surfaces must not stop at priority labels. When a selected task carries handoff
or break-glass debt, `focus`, `watch --quiet`, and `autopilot --quiet` must emit one derived
`closeout_plan` that includes:

1. one stable tail-close state/label,
2. `next_action`,
3. `closeout_gap_fields`,
4. `proof_commands`,
5. `closeout_commands`, and
6. the active `force_note` when break-glass is still live.

Default derivation should reduce operator burden instead of duplicating thought:

1. derive `owner_surface` and `proof_closure` from the task transition contract when singular,
2. derive `file_manifest` from task file ownership when explicit slice files are not provided,
3. default `projection_policy` to `source-before-projection`,
4. default `integration_destination` to the primary integration branch, and
5. default `closeout_commands` to the canonical task-branch closeout command when applicable, and
6. inside the active `task/kernel-convergence` quarry, default missing or prose-only
   `proof_commands`/`recovery_commands` to `di-effect test run --kernel-convergence-close-first`.

If the contract cannot be derived or is incomplete, the handoff must fail before execution state is
mutated.

---

## Immediate Application to `task/kernel-convergence`

This worktree is now governed as a `quarry-first` program until `KC-LTS` freeze.

Allowed work inside the quarry:

1. continuity repair,
2. slice manifest extraction,
3. proof backfill,
4. evidence compaction, and
5. source-only fixes required to make replay deterministic.

Disallowed work inside the quarry:

1. new mixed-scope expansion,
2. target-design activation work,
3. projection-first cleanup waves, and
4. wholesale merge preparation.

### Required KC close-first queue

The current residue should be compressed into these replay lanes:

1. `kc-00-recovery-and-snapshot`
2. `kc-01-current-truth-alignment`
3. `kc-02-task-worktree-and-continuity`
4. `kc-03-proof-kernel-extraction`
5. `kc-04-command-plane-runtime-and-reporting`
6. `kc-05-external-orchestrator-compilation`

Each lane must become one landing slice family with explicit proof and closeout paths before new
semantic work continues.

Canonical close-first proof kernel for the current quarry:

1. `di-effect test run --kernel-convergence-close-first`

### KC execution order

1. freeze quarry scope,
2. write recovery capsules plus manifests,
3. close the nearest-finished slice families first,
4. replay slices into fresh `dev`-based landing branches,
5. archive integrated change packs, and
6. only then continue lower-priority convergence.

---

## Risk Controls

| Risk                       | Preventive control                           | Recovery path                                         |
| -------------------------- | -------------------------------------------- | ----------------------------------------------------- |
| giant batch growth         | quarry-only restriction plus WIP caps        | stop, split, and replay from fresh landing branches   |
| handoff loss               | mandatory recovery capsule                   | rebuild only from latest proved capsule and manifest  |
| projection thrash          | source-before-projection law                 | regenerate projections after integration              |
| epoch contamination        | no target-design activation inside quarry    | quarantine future work to the target-design lane      |
| stale near-finished slices | tail-close priority over new expansion       | drain the close-first queue before opening new slices |

---

## Acceptance Criteria

This blueprint is only considered active in practice when all of the following are true:

1. no new slice starts without an explicit closeout path,
2. every paused slice has a complete recovery capsule,
3. `task/kernel-convergence` is treated as a quarry rather than a merge unit,
4. a close-first queue exists for the current residue, and
5. unreplayed owner-surface duplication trends downward instead of upward.
