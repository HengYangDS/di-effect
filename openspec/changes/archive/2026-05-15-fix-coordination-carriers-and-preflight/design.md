# Design: Fix coordination carriers and preflight

---

## Context

The repository uses the primary checkout as the coordination root and linked `task/*` worktrees for
tracked changes. Shared runtime state under `var/tools/control_plane/` and Chronicle rows under
`var/system/chronicle.jsonl` are intentionally local-first, but the carriers must stay compact
enough for agents to load safely.

The immediate failure mode was not a missing provider adapter. It was a local coordination carrier
problem: old Chronicle rows and board projections could carry too much detail, stale presence could
keep obsolete edges alive, and mutation checks did not fully account for dirty peer worktrees or
bootstrap failure residue.

---

## Goals / Non-Goals

**Goals:**

- Keep coordination read surfaces bounded enough for agent context.
- Preserve complete recovery evidence when physical compaction rewrites a shared runtime file.
- Fail closed before mutating coordination state when another worktree makes global state unsafe.
- Make task-worktree bootstrap failures visible as a durable local mutation-disabled marker.

**Non-Goals:**

- Do not add a second coordination ledger.
- Do not make provider projection implicit.
- Do not close out this change while another task worktree is dirty.
- Do not solve the final capability plus governance architecture in this maintenance change.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folder under `openspec/changes/fix-coordination-carriers-and-preflight/`.
  - Delta spec routed to the existing `control-plane-coordination` capability.

- Repo-local extensions retained:

  - Runtime state remains under `var/tools/control_plane/`.
  - Chronicle remains the shared judged execution log under `var/system/chronicle.jsonl`.
  - Task worktree branch roles remain local-first: `task/*` and `integration/*` stay local-only.

- Rejected parallel workflow:

  - A separate coordination ledger was rejected because it would split authority from the existing
    control-plane and Chronicle truth surfaces. The better fix is bounded projection plus
    fail-closed preflight on the current canonical carriers.

---

## Decisions

- Bound at write time and read time: new Chronicle rows preview high-cardinality fields, while
  loaders compact legacy rows in memory so old history cannot flood current read surfaces.
- Preserve counts and truncation metadata: previews do not pretend to be complete lists.
- Keep physical compaction explicit: `di-effect control-plane compact` supports dry-run reporting
  and archives the original Chronicle before rewrite.
- Treat peer dirty worktrees as mutation blockers: shared coordination state is global, so mutating
  it while another task worktree has unresolved changes risks stale or contradictory closeout.
- Treat post-create bootstrap failure as durable local state: a failed task worktree setup writes
  `var/tools/control_plane/MUTATION_DISABLED.json`, and readiness enforces it for the current
  worktree.
- Archive stale presence before live edge computation: stale files move under `presence/archive/`
  and no longer create live coordination awareness.
- Keep board details as bounded previews: the board should point at relevant state, not become a
  second unbounded data dump.

---

## Risks / Trade-offs

- Truncation can hide individual references from the default read surface. The mitigation is to
  preserve full counts, explicit truncation flags, and archived originals for physical compaction.
- Dirty peer worktrees can pause otherwise local work. The mitigation is explicit fail-closed
  reporting; operators can inspect or close the peer worktree before mutation resumes.
- A fixed stale-presence threshold can be imperfect. The mitigation is archive-not-delete behavior,
  keeping the historical record available for recovery.

---

## Migration Plan

- Land bounded write-time and load-time Chronicle projection.
- Land the explicit compact command and dry-run reporting.
- Land board, presence, and mutation readiness guardrails.
- Re-run focused tests, lint, changed-only runtime floor portability, and whitespace checks.
- Keep final closeout pending until the dirty CI task worktree is resolved.
- After closeout, run a fresh compact dry-run from the appropriate checkout; perform physical
  compaction only when the workspace is globally clean enough for runtime-state mutation.

---

## Open Questions

- Should the stale presence threshold become a tracked configuration value after this fix proves
  stable?
