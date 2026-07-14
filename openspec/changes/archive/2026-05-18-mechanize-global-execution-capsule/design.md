# Design: Mechanize Global Execution Capsule

---

## Context

The repository already has compact continuation pieces:

- `di-effect repo autonomy coordination-status` summarizes worktrees, active OpenSpec changes,
  storage, and long-run checkpoint attention.
- `di-effect repo transition readiness --capsule` exposes the governance next slice.
- `di-effect repo transition readiness --capsule --rail capability` exposes capability-pack
  continuation refs.
- `di-effect repo task-branch extraction corpus-slices` exposes the archived extraction evidence
  queue without mutating the archived extraction worktree.
- `di-effect repo autonomy longrun` records bounded phase checkpoints.

The missing layer is not another long document. It is one read-only projection that makes those
surfaces visible together before a long-running agent chooses the next implementation slice.

---

## Decisions

1. Put the command under `repo autonomy`.

   This is an agentic execution control surface, not a transition runtime, task-branch mutation, or
   OpenSpec lifecycle command.
1. Keep the capsule read-only.

   The command may inspect repository state and build in-memory projections, but it must not write
   artifacts, mutate worktrees, execute proof commands, run providers, or close branches.
1. Prefer deep refs over embedded reports.

   The capsule includes compact refs and summary rows, then points to canonical commands for full
   coordination status, readiness, capability readiness, and extraction corpus slice details.
1. Treat coordination attention as the first gate.

   If coordination status reports an attention-required state, the capsule blocks autocontinuation
   before selecting governance, capability, or extraction corpus work.
1. Keep dual rails visible in the same payload.

   The capsule carries both governance and capability readiness refs so a coordinator does not
   collapse the roadmap into only mutation work or only capability work.

---

## Consequences

- Agents get one low-token global hotset before continuing.
- The existing specialized reports remain authoritative for detailed inspection.
- This does not promote mutation support; it only makes the next mutation-gate work safer to select.
- This does not absorb extraction corpus material; it exposes the bounded queue and keeps deletion
  false.
