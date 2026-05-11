# P6 Archive Candidate Queue and Execution Checklist

- **Status**: Archived
- **Last Updated**: 2026-03-19

## Goal

Move the `Archive Candidate` marker in `planning/02` from passive wording to an executable queue so
that subsequent archive actions remain auditable, reversible, and batchable.

---

## 2. Queue Scope

| Document                                               | Current Role               | Queue Status         | Archive Trigger Condition                                              |
| ------------------------------------------------------ | -------------------------- | -------------------- | ---------------------------------------------------------------------- |
| `04-enterprise-agentic-full-picture-blueprint.md`      | Removed from `planning/02` | Archived (Finalized) | Blueprints `02/03/05` cover all operational entrypoints with evidence  |
| `10-authority-lock-gitlab-single-master-plan.md`       | Removed from `planning/02` | Archived (Finalized) | Blueprints `02/03/12` cover authority-lock operations and rollback     |
| `13-information-architecture-canonicalization-plan.md` | Removed from `planning/02` | Archived (Finalized) | Blueprints `01/02/08` cover DocOS and structure-governance entrypoints |
| `07-enterprise-agentic-master-execution-plan.md`       | Removed from `planning/02` | Archived (Finalized) | Blueprints `02/03/07` cover execution overview and batch progression   |

---

## Wave-1 Apply Results (2026-03-19)

1. The three historical topics `04/10/13` were moved into `docs/ssot/planning/00/archive/`.
1. The original paths kept temporary pointers during Wave-1 and Wave-2, and those pointers were
   fully removed in Wave-3.
1. `planning/02/README.md` converged on `Archived (Finalized)` and now includes the archive entry
   paths.

---

## Wave-2 Apply Results (2026-03-19)

1. The historical overview in `07` was moved into `docs/ssot/planning/00/archive/`.
1. The original path used a migration-window pointer during Wave-2 and that pointer was removed in
   Wave-3.
1. `planning/02/README.md` and the registry were synchronized to the `Archived (Finalized)` mapping.

---

## Wave-3 Cleanup Results (2026-03-19)

1. Migration-window pointers were removed directly instead of being kept for an extended observation
   period.
1. Every active entrypoint in `planning/02` and its related documents now links to `00/02_ARCHIVE`
   or to the blueprint authority documents.
1. The queue status converged on `Archived (Finalized)`.

---

## 3. Execution Batch Template

Every archive batch uses the same template:

1. `precheck`: verify that authority pointers, archive-candidate conditions, and README mappings
   agree.
1. `dry-run`: run documentation gates and confirm that references do not break.
1. `apply`: execute `git mv` to move the body into the archive and update index pointers.
1. `validate`: rerun `di-effect docs check fast` and
   `di-effect policy run --mode fast --working-tree-scope`.
1. `release`: commit and push, then record evidence and rollback pointers.

---

## Recommended Command Skeleton

```powershell
# precheck
di-effect docs sync archive-candidate-queue --no-run-gates
di-effect docs check fast
di-effect policy run --mode fast --working-tree-scope

# apply (execute queue items one by one)
# - move candidate document bodies into docs/ssot/planning/00/archive/
# - update docs/ssot/planning/02/README.md authority mappings
# - finalize directly by default; keep temporary pointers only for high-risk topics with an explicit exemption

# format changed docs
di-effect docs format markdown docs/ssot/planning docs/local-first-decoupling-blueprint

# validate
di-effect docs sync archive-candidate-queue
di-effect docs check fast
di-effect policy run --mode fast --working-tree-scope
```

---

## 5. Evidence and Rollback

Each batch must record:

1. Batch time, operator, and commit SHA.
1. The migration document list (`source -> target`).
1. Gate results plus any failure / retry record.
1. Rollback commands (`git revert <sha>` or reverse `git mv` by file).

Rollback rules:

1. Restore indexes and entrypoints before restoring historical bodies.
1. Roll back only the current batch, not previously validated batches.

---

## Acceptance Criteria

1. Every queued document declares `Current Authority` and `Archive Candidate` metadata.
1. After every archival move, `planning/02/README.md` still keeps a readable mapping and no broken
   links appear.
1. Documentation and policy gates remain green throughout the process.
