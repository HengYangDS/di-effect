# Design: Remote Recovery Governance Deletion

---

## Context

The changed-scope runtime feeds governance-fact materialization and downstream policy selection. For
a commit-root diff, it must enumerate paths that exist in the target tree. The previous `ACDMRT`
filter included deleted entries, causing an absent retired selector to be checked against the
current target-side activation contract.

---

## Goals / Non-Goals

**Goals:**

- Preserve explicit, attributable changed-scope proof while removing paths absent from the target
  tree.
- Keep the correction local to canonical changed-scope materialization and its focused test.
- Preserve the existing unmatched `.node-version` activation boundary.

**Non-Goals:**

- Reclassify deleted paths as covered activation inputs.
- Add compatibility aliases, fallback contracts, or publication bypasses.
- Change working-tree-scope semantics.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`, validation, and archive lifecycle through the canonical repository
    adapter.

- Repo-local extensions retained:

  - The `proof-lane-execution` changed-scope contract and agent-harness trigger check remain
    repository-owned validation surfaces.

- Rejected parallel workflow:

  - A special activation-contract exception for deleted selectors was rejected because the
    changed-scope runtime is the single owner of target-side diff semantics.

---

## Decisions

- Use `--diff-filter=ACMRT` for commit-root materialization. These statuses identify paths that
  remain materializable in the target tree; `D` does not.
- Retain the fail-closed activation-contract rule for all selected target paths. The fix narrows
  selection only; it does not weaken coverage.
- Record an explicit harness exclusion in the canonical dossier because the focused regression test
  lies under the mapped `tests` proof-lane surface but changes no agent-harness behavior.

---

## Risks / Trade-offs

- A diff filter is compact and central, so an accidental future widening could reintroduce deleted
  paths. The focused assertion pins both the selected paths and exact Git invocation.
- Deletion-aware consumers that genuinely need historical paths must obtain them from a dedicated
  historical diff surface rather than this target-side materializer.

---

## Migration Plan

- Run the focused materialization regression and real remote-ref materialization.
- Run changed-scope fast policy with the task worktree scope.
- Archive through the official OpenSpec lifecycle once validation and task evidence are complete.

---

## Open Questions

None.
