---
Status: Active
Date: 2026-05-13
---

# Decision Record Governance Closeout Plan

- **Status**: Active
- **Last Updated**: 2026-05-13
- **Scope**: ADR/DEC governance closeout, validation, local archive route, and post-closeout backlog
- **Owner**: Architecture Committee
- **Reference map**: [Decision Record System Audit](decision-record-system-audit.md)

This plan defines the closeout design for the ADR/DEC repair program. It is intentionally stricter
than a migration checklist: it describes the end state that must hold before the OpenSpec change can
be archived and the task branch can be exported for review.

---

## Closeout Thesis

ADR and DEC are the same class of artifact: durable decision records. They differ by authority
surface, not by lifecycle mechanism.

Closeout is reached only when the repository can prove all four properties:

1. **Position**: every decision record family has a clear authority boundary.
1. **Meaning**: every primary record states a current or historical ruling without relying on stale
   prose.
1. **Mechanism**: lifecycle, versioning, supersession, registry role, and implementation links are
   machine-checkable.
1. **Evidence**: generated registries, code-link maps, tests, OpenSpec, and policy gates agree with
   the source records.

If one of these properties is maintained only by memory or review convention, the work is not
closed.

---

## Non-Negotiable End State

| Dimension    | Required End State                                                                  |
| ------------ | ----------------------------------------------------------------------------------- |
| Authority    | ADR owns architecture; DEC owns tooling/process; OpenSpec owns live behavior specs. |
| Lifecycle    | Accepted records live in `accepted/`; superseded records live in `archive/`.        |
| Versioning   | `Decision Version` and `Decision Change Date` match the latest ledger row.          |
| Changelog    | Primary records use `Decision Change Ledger`, not `Version History`.                |
| Review clock | `Record Review Date` records maintenance without changing decision authority.       |
| Frontmatter  | DEC uses `decision_changed` and `record_reviewed`; `updated` is invalid.            |
| Supersession | Supersession edges are bidirectional and acyclic.                                   |
| Code links   | Forward rows are authored; reverse rows are generated and order-stable.             |
| Registry     | DocOS classifies ADR/DEC primary records as `decision` with matching status.        |
| Policy       | Changed-scope policy runs ADR/DEC gates and fails on drift.                         |

---

## Design Layers

### Layer 1: Semantic Authority

The operating model is the source of truth for what ADR and DEC mean. It prevents DEC from becoming
a second ADR and prevents ADR from absorbing process/runbook authority.

Closeout requirement:

- [x] Shared operating model exists.
- [x] ADR/DEC authority boundary is explicit.
- [x] Tao, ADR, DEC, OpenSpec, guide, registry roles are separated.

### Layer 2: Record Shape

Primary records must present one canonical shape. Historical variation is acceptable only outside
primary ADR/DEC files.

Closeout requirement:

- [x] All primary records have canonical file names and H1s.
- [x] All primary records use `Decision Change Ledger`.
- [x] All primary DEC files expose the canonical frontmatter header.
- [x] Deprecated primary fields are absent from ADR/DEC primary records.

### Layer 3: Governance Mechanism

The mechanism must detect the defects that triggered this repair: stale accepted records, missing
DEC maps, ambiguous changelogs, stale registry roles, and hand-maintained reverse links.

Closeout requirement:

- [x] ADR metadata check validates record shape, dates, status, ledger, README/index, and map
  coverage.
- [x] DEC metadata check validates record shape, frontmatter, dates, status, ledger, README, and map
  coverage.
- [x] Decision integrity validates registry status, supersession graph, and cross-family invariants.
- [x] ADR/DEC implementation-link checks validate authored forward rows and derived reverse rows.

### Layer 4: Generated Surfaces

Generated files are not decision authority. They must be reproducible from source records and
registries.

Closeout requirement:

- [x] DocOS registry and catalog are regenerated after DEC archive moves and ledger migration.
- [x] Toctree artifacts are regenerated after new docs and moved DEC files.
- [x] OpenSpec routing signals and change validation pass.

### Layer 5: Review and Archive

Archive is a workflow action, not a design action. It must happen only after a reviewer accepts the
task branch diff and the final policy evidence.

Closeout requirement:

- [x] Final changed-scope policy passes.
- [x] Local closeout route is selected for this batch.
- [x] Run OpenSpec archive command after route confirmation.
- [x] Remote `submit/*` export is not required for this local closeout route.

---

## Complete Landing Route

### Phase A: Stabilize Current Branch

1. Keep the current task branch based on `dev`.
1. Keep the existing pre-rebase stash until review is complete.
1. Do not stage or commit partial subsets of the decision-record migration.
1. Run one final policy pass after any documentation or generated artifact change.

Exit condition: working tree contains one coherent ADR/DEC governance diff and policy passes.

### Phase B: Route Confirmation

Confirmation order:

1. Operating model: confirm ADR/DEC meaning and authority split.
1. Version/changelog schema: confirm `Decision Change Ledger` semantics and old-field removal.
1. Primary records: sample ADR and DEC records for readability and evidence quality.
1. Mechanism: inspect CLI commands, policy slice, tests, and DocOS registry sync.
1. OpenSpec: confirm document-lifecycle delta describes the new contract.

Exit condition: local route confirmation agrees there is no hidden compatibility surface, no split
authority, and no manual-only governance rule.

### Phase C: Commit

Commit as one logical change unless review requests a split. The preferred split, if required, is:

1. document content and generated registry artifacts;
1. decision quality runtime, policy wiring, and tests;
1. OpenSpec change artifacts.

Do not split moved DEC files away from their supersession metadata and generated registry updates.

Exit condition: local commit(s) preserve the same passing policy result.

### Phase D: OpenSpec Archive

After review and commit:

```bash
di-effect repo openspec official validate --changes
di-effect repo openspec check change-completeness
di-effect repo openspec check artifact-paths
di-effect repo openspec official archive repair-decision-record-governance
```

Then regenerate any changed docs artifacts required by the archive operation and run policy again.

Exit condition: the active change folder is archived through official OpenSpec semantics and policy
still passes.

### Phase E: Branch Export or Local Close

Selected route for this batch: local closure.

For remote review only:

```bash
di-effect repo task-branch export-submit task/fix-adr-versioning --push
```

For local closure after integration:

```bash
di-effect repo task-branch closeout task/fix-adr-versioning
```

Do not publish `task/*` or `integration/*` branches.

---

## Validation Matrix

| Gate                                                                                                                               | Purpose                                   | Required for Closeout |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | --------------------- |
| `di-effect docs check quality adr-metadata`                                                                                        | ADR record shape and ledger               | Yes                   |
| `di-effect docs check quality dec-metadata`                                                                                        | DEC record shape, frontmatter, and ledger | Yes                   |
| `di-effect docs check quality decision-integrity`                                                                                  | Cross-family registry and supersession    | Yes                   |
| `di-effect docs check quality adr-code-links`                                                                                      | ADR implementation links                  | Yes                   |
| `di-effect docs check quality dec-code-links`                                                                                      | DEC implementation links                  | Yes                   |
| `di-effect docs sync registry --check`                                                                                             | DocOS registry drift                      | Yes                   |
| `di-effect docs toctree --check`                                                                                                   | Navigation drift                          | Yes                   |
| `di-effect repo openspec official validate --changes`                                                                              | OpenSpec change validity                  | Yes before archive    |
| `di-effect repo openspec check change-completeness`                                                                                | OpenSpec completeness                     | Yes before archive    |
| `di-effect policy run --working-tree-scope --mode fast --docs-changed-only --mypy-changed-only --cli-changed-only --mermaid-cache` | Full changed-scope gate                   | Yes                   |

---

## Residual Backlog After Closeout

These items are explicitly post-closeout improvements. They must not block archive of this repair
unless review discovers that one is required to preserve correctness.

| Backlog Item                                         | Reason It Is Post-Closeout                                        |
| ---------------------------------------------------- | ----------------------------------------------------------------- |
| Generate ADR/DEC README tables                       | Useful compression, but current metadata checks already cover it. |
| Generate dependency-map rows                         | Larger derivation problem; current maps are validated.            |
| Add impact text to code-link rows                    | Improves explanation, but path linkage is already enforced.       |
| Promote ADR frontmatter to DEC-like canonical header | Requires separate ADR migration decision.                         |
| Add a decision update CLI                            | Automation improvement after the schema is stable.                |

---

## Closeout Decision

This branch is ready for closeout review when the final policy pass succeeds after this document and
the OpenSpec task list are synchronized. The only intentionally open action should be the official
OpenSpec archive step, because archive should occur after review accepts the change.
