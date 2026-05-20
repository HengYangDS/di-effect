# Design: Post-LTS Transition Pack Selection

---

## Context

Current-LTS governance and capability slices have landed, and Python support has moved to the
3.12-3.14 window. The remaining design-prep work is not current support; it is post-LTS quarry for
future target capability, tooling, proof, example, taxonomy, and narrative work.

The existing deferred pack ledger groups that quarry but does not choose the next bounded work
package. That gap pushes coordination back into prompt history, which is exactly the context growth
the execution capsule is meant to prevent.

---

## Goals / Non-Goals

**Goals:**

- Select one deterministic post-LTS transition candidate from the deferred pack ledger.
- Carry candidate id, suggested task branch, prerequisites, and evidence refs through the capsule.
- Preserve fail-closed semantics: deferred packs remain non-current support until a governed owner
  task implements and proves them.

**Non-Goals:**

- Execute provider or target backend behavior.
- Convert all deferred docs into live taxonomy in this task.
- Delete the locked design-prep worktree.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `agent-surface-contracts` remains the live capability owner for bounded agent continuation
    payloads.
  - OpenSpec archive lifecycle remains the change truth for this behavior change.

- Repo-local extensions retained:

  - The deferred pack ledger remains a repo-local projection over design-prep resolution facts.
  - Python 3.12 epoch readiness remains a read-only governance projection.

- Rejected parallel workflow:

  - A new transition scheduler is rejected. The capsule already owns global continuation; adding
    another owner would split authority.

---

## Decisions

- Rank `post-lts/target-capability-proposals` first because it closes target capability, backend,
  provider, and Rust hot-path boundaries before large taxonomy or narrative migrations.
- Keep ranking in the deferred pack ledger so every consumer sees the same ordered candidates.
- Carry only compact evidence refs and path previews; deeper retained design-prep history stays
  behind JSON report refs.
- Expose the selected candidate in both the capsule and Python 3.12 epoch readiness so governance
  and agent continuation agree.

---

## Risks / Trade-offs

- Ranking can become stale as strategy changes: pin it in tests and make future reordering an
  explicit OpenSpec change.
- Selecting a target capability proposal first may defer visible docs cleanup: this is intentional
  because docs taxonomy depends on the target boundary vocabulary.

---

## Migration Plan

- Add additive JSON fields to the deferred pack ledger.
- Update capsule and epoch readiness projections to consume those fields.
- Archive this OpenSpec change after focused proof and generated artifact sync.

---

## Open Questions

- None for this bounded selector. The selected next pack will open separate owner tasks for actual
  post-LTS capability implementation.
