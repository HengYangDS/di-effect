# Proposal: Land Tao System Kernel

______________________________________________________________________

## Why

The repository already has the target kernel language, but the active convergence branch is still
too large and too mixed to close safely. Architecture text, package extraction, runtime policy,
proof hardening, OpenSpec updates, and docs compaction are currently traveling together as one
oversized staged set.

That shape violates the kernel itself. The branch needs one explicit program-level change that owns
the full Tao-system landing, forces semantic fracture, and keeps the branch explainable without
hidden chat memory.

______________________________________________________________________

## What Changes

In scope:

- bind the branch-wide Tao-system landing to one active program-level change
- require oversized kernel-convergence work to close through semantic slices with explicit proof
  closure instead of one mixed mega-batch
- frontload continuity, proof, runtime, and owner-topology rules required to finish the landing
- keep worktree-first local collaboration, GitLab projection, Temporal execution, and Docker-first
  governed local runtime as the canonical mainline

Out of scope:

- replacing OpenSpec, Temporal, Git, or GitLab with new platforms
- finishing every package fold or every doc compaction step in one increment
- changing accepted `di-effect-core` semantic ADRs outside the repo kernel and package ontology
  boundaries

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=kernel-convergence-program; reuse=extend; change=oversized
  kernel-convergence work MUST bind to one active program-level change and close through semantic
  slices with explicit proof closure instead of one mixed mega-batch
- `control-plane-coordination`: subject=worktree-continuity-kernel; reuse=extend; change=task
  worktree continuity surfaces MUST record the active change, active slice, proof closure, and next
  action so cross-chat recovery does not depend on hidden session history
- `proof-baseline`: subject=kernel-left-shifted-guardrails; reuse=extend; change=kernel landing
  slices MUST run changed-scope blocking proof for encoding, markdown, package deployment, package
  metadata, and governed residue before broader structural folding continues
- `runtime-readiness`: subject=governed-local-runtime; reuse=extend; change=repo-owned canonical
  local runtime services MUST stay Docker-first, including Temporal support services and governed
  PostgreSQL ownership when that database is part of the canonical stack
- `taxonomy-governance`: subject=canonical-owner-topology; reuse=extend; change=package and
  documentation surfaces MUST converge on one canonical owner per subject and retire parallel
  constitutional or explanatory surfaces before new owners are introduced

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `system/tao.md`
  - `system/README.md`
  - `system/charter.md`
  - `docs/operations/blueprint/bp-026-tao-system-full-landing-plan.md`
  - `docs/operations/blueprint/bp-027-kernel-convergence-batch-fracture-plan.md`
  - `openspec/specs/change-lifecycle/spec.md`
  - `openspec/specs/control-plane-coordination/spec.md`
  - `openspec/specs/proof-baseline/spec.md`
  - `openspec/specs/runtime-readiness/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`
  - package, script, test, and docs surfaces that participate in the detached convergence slices

- Interfaces, migrations, or operational risks:

  - the branch now carries one explicit program-level OpenSpec owner for the Tao-system landing
  - detached closeout batches must be explained by semantic slice rather than by directory or timing
    alone
  - continuity artifacts must record active slice and next action as part of normal closeout
  - broader package and docs compaction may still require additional narrow sibling changes when one
    slice grows beyond one proof closure
