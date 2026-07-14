# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Coordination Carriers Stay Context-Bounded

Agent-facing coordination projections MUST keep continuation payloads bounded while separating
active work, retained evidence, and disposable runtime residue.

#### Scenario: coordination status reports lifecycle storage health

- GIVEN an agent asks for autonomy coordination status before continuing a long-running batch
- WHEN the status payload is emitted
- THEN it MUST include a read-only storage health summary for preservation bundles, repo-local
  runtime storage, and sibling `di-effect*` directory residue
- AND it MUST report duplicate preservation evidence as reclaimable storage rather than active work
- AND it MUST keep retained `extraction corpus` worktree state as monitor-only unless another dirty
  task worktree is present

### Requirement: Explicit Task Ref Archive Cleanup Preserves Recovery

Task-branch closeout preservation MUST keep local recovery evidence for deleted task refs while
providing bounded maintenance for duplicate evidence.

#### Scenario: preservation GC removes only duplicate task-head evidence

- GIVEN multiple preservation batches contain the same task archive directory and the same
  `branch-head.txt` value
- WHEN `di-effect repo task-branch preservation-gc --apply` runs
- THEN it MUST keep the newest matching task/head preservation entry
- AND it MAY remove older duplicate task directories and any now-empty batch directories
- AND it MUST NOT remove unique task/head preservation evidence
