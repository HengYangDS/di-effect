# Design: Experiment Lane Governance

---

## Context

Current repository governance already defines the major workflow surfaces:

- OpenSpec owns normative change modeling and archive state.
- The local control plane owns task state, leases, handoffs, and completion claims.
- Linked `task/*` worktrees are the local mutation substrate.
- `integration/*` refs are local proof state.
- `submit/*` is the only developer-publishable review branch.

The missing layer is not another branch role. The missing layer is a repeatable experiment protocol
that lets maintainers and agents run multiple bounded candidates against one question, compare them
with retained evidence, and then absorb only the selected path into the normal task closeout flow.

---

## Goals / Non-Goals

**Goals:**

- Provide a bounded Experiment Lane model for PoC work that avoids speculative-only design.
- Keep every candidate tied to one OpenSpec change, one experiment brief, and one candidate task.
- Require a common baseline, metrics, proof commands, and rejection or winner dispositions.
- Make winning candidates absorbable through the existing task branch workflow.
- Preserve rejected candidates as evidence without leaving dirty or hidden worktrees.
- Provide read-only status, comparison, and closure-audit reports before winner absorption.
- Provide bounded mutation commands that reuse existing task-worktree creation, task closeout,
  retirement, and archive policies instead of creating experiment-specific cleanup paths.

**Non-Goals:**

- Do not add a fourth branch role or publish candidate branches remotely.
- Do not replace OpenSpec change lifecycle, task worktrees, control-plane leases, Chronicle, or
  GitLab projection.
- Do not make local `var/` artifacts normative decision records.
- Do not automatically select winners or silently delete non-winning candidate state.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/changes/<slug>/proposal.md`, `design.md`, `tasks.md`, and delta specs remain the
    change artifact graph.
  - Official OpenSpec validation and archive semantics remain the lifecycle authority.

- Repo-local extensions retained:

  - `control_plane` remains the local executable task authority.
  - `task/*`, `integration/*`, and `submit/*` keep their existing branch-role meanings.
  - `var/evidence/experiments/<slug>/` and `var/artifacts/experiments/<slug>/` may retain raw proof
    logs and generated comparison matrices.
  - Chronicle and closeout claims remain the durable execution evidence surfaces.

- Rejected parallel workflow:

  - A new `poc/*` or `experiment/*` branch namespace is rejected because it duplicates the current
    branch-role model and would need a second publication and cleanup policy.
  - A standalone experiment tracker is rejected because it would compete with `control_plane` task
    state.
  - Untracked scratch worktrees are rejected because they hide proof, assumptions, and rejection
    reasons from closeout.

---

## Decisions

- Experiment Lane is a task-worktree mode, not a new branch role. Candidate branches use
  `task/<experiment>/candidate/<name>` or equivalent `task/*` names because `task/*` already means
  local execution state.
- Every experiment starts with an experiment brief in the OpenSpec change design. The brief records
  the question, baseline ref, candidate list, timebox, metrics, required proof commands, and
  promotion criteria.
- Each candidate owns one task and one linked worktree. Candidate tasks should share the same
  `context_refs`, point at the same experiment brief, and declare non-overlapping or explicitly
  shared file scope.
- Candidate proof must write retained evidence and a generated comparison matrix. Chat summaries and
  transient terminal output are not enough to choose a winner.
- Only the selected candidate may be absorbed into the normal implementation branch. Losing
  candidates close as `rejected`, `superseded`, or `deferred` evidence with a reason and evidence
  reference.
- Future tooling should start read-only: report experiment status, comparison matrices, and closure
  readiness before it creates, absorbs, retires, or preserves worktrees.
- The first command surface lives beside existing `repo task-branch` reporting commands as
  experiment status/comparison, closure audit, and bounded mutation commands, because candidates
  remain task branches rather than a new top-level workflow authority.
- Candidate creation delegates to task-worktree bootstrap for `task/<experiment>/candidate/<name>`.
  Winner absorption delegates to task closeout after a read-only closure audit checks retained
  evidence, remote publication gaps, selected winner presence, and loser dispositions. Losing
  candidate disposition writes canonical JSON evidence first, then only calls retirement or archive
  helpers when explicit cleanup flags are supplied.

---

## Risks / Trade-offs

- Risk: experiments become a dumping ground for broad speculative work. Mitigation: require a
  bounded brief, timebox, baseline, and candidate list before candidate mutation.
- Risk: multiple candidates touch overlapping files and block each other. Mitigation: require
  explicit shared-file ownership or sequential candidate execution when file scope overlaps.
- Risk: a rejected candidate retains useful facts copied into accepted work without context.
  Mitigation: keep rejection and deferred dispositions with evidence refs, mirroring the extraction corpus
  terminal account pattern.
- Risk: local proof evidence is mistaken for accepted architecture. Mitigation: require the winner
  decision to be recorded in OpenSpec, ADR, or DEC before final closeout when contract authority
  changes.

---

## Migration Plan

- Phase 1: Land this OpenSpec governance contract and use manual task worktrees for the next PoC
  that needs candidate comparison.
- Phase 2: Add read-only reports that discover experiment candidate tasks, summarize worktree
  status, audit closeout readiness, and render retained JSON status/comparison/audit reports under
  `var/artifacts/experiments/<slug>/`.
- Phase 3: Add bounded mutation commands for candidate worktree creation, winner absorption, loser
  disposition evidence, and explicit cleanup after the read-only shape proves stable.
- Phase 4: Add policy gates that reject remote publication of candidate branches and stale candidate
  worktrees without a disposition.

---

## Open Questions

- Should future candidate task ids use a required `experiment/<slug>/<candidate>` convention, or is
  `context_refs` plus `task_branch` enough?
- Should the first read-only report live under `repo task-branch` beside extraction corpus reports, or
  under a new `repo experiment` command group from the start?
