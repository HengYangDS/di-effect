# Design: mechanize-lifecycle-storage-health

---

## Decision

Treat lifecycle storage as a first-class coordination surface with two separate responsibilities:

- `repo task-branch preservation-gc` owns off-repo preservation maintenance.
- `repo autonomy coordination-status` owns bounded read-only projection for agent continuation.

---

## Preservation GC Boundary

The safe mutation rule is intentionally narrow: two preservation entries are duplicates only when
they have the same task archive directory name and the same `branch-head.txt` value. The newest batch
directory is kept; older duplicate task directories may be removed when `--apply` is set. Empty
batch directories left behind by duplicate cleanup may also be removed.

Unique task/head evidence is retained even when old. Age-based deletion is intentionally not part of
the first mutation surface because preservation bundles are the local recovery proof for deleted
task refs.

---

## Coordination Health Boundary

Coordination status remains read-only and bounded. It reports:

- registered worktree count and dirty state,
- off-repo preservation size, batch count, task entry count, and duplicate reclaim estimate,
- repo-local `var` and cache sizes,
- sibling `di-effect*` directories that are not registered worktrees.

This lets agents distinguish active blockers from monitor-only retained design work and disposable
storage pressure.
