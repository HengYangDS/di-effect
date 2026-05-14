---
Status: Active
Date: 2026-05-13
---

# Decision Record Governance Closeout Plan

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Scope**: ADR/DEC governance closeout state, validation, local archive route, and residual policy
- **Owner**: Architecture Committee
- **Reference map**: [Decision Record System Audit](decision-record-system-audit.md)

This document now records the completed local closeout design and the state that future ADR/DEC
changes must preserve. It is intentionally stricter than a migration checklist: it defines the
properties that must stay machine-checkable after the OpenSpec change has been archived and the task
branch has been closed locally.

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

| Dimension       | Required End State                                                                              |
| --------------- | ----------------------------------------------------------------------------------------------- |
| Authority       | ADR owns architecture; DEC owns tooling/process; OpenSpec owns live behavior specs.             |
| Lifecycle       | Accepted records live in `accepted/`; superseded records live in `archive/`.                    |
| Versioning      | Semantic bump policy, `Decision Version`, and `Decision Change Date` agree.                     |
| Decision ledger | Primary records use six-column `Decision Change Ledger`, not `Version History`.                 |
| Impact          | Ledger, dependency-map, implementation-link, graph, and trace impact text exists.               |
| Review clock    | `Record Review Date` records maintenance without changing decision authority.                   |
| Frontmatter     | ADR and DEC use canonical decision frontmatter; legacy `updated` is invalid.                    |
| Body metadata   | ADR and DEC body metadata follows the canonical family order.                                   |
| Supersession    | Supersession edges are bidirectional and acyclic.                                               |
| Code links      | Forward rows are authored; reverse rows are generated and order-stable.                         |
| Registry        | DocOS classifies ADR/DEC primary records as `decision` with matching status.                    |
| Family model    | `docs/_meta/decision_families.toml` owns family roots, fields, terms, and roles fail-closed.    |
| Manifest        | `docs/_meta/decision_record_manifest.json` projects family and record state with a schema.      |
| Changelog       | `docs/_generated/decision-changelog.md` projects cross-family ledger events.                    |
| Coverage        | `docs/_generated/decision-coverage-matrix.md` projects typed evidence, impact, and graph edges. |
| Reportability   | Closeout readiness and graph traces are available through read-only commands and JSON reports.  |
| Evidence        | Local closeout evidence bundles are constrained to `var/evidence/`.                             |
| Policy          | Changed-scope policy runs ADR/DEC gates, conflict checks, and drift review.                     |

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
- [x] All primary records use the six-column `Decision Change Ledger`.
- [x] All primary ADR and DEC files expose the canonical frontmatter header.
- [x] Primary frontmatter order and H1 spacing are checked as machine-readable structure.
- [x] Primary body metadata order is normalized and checked as machine-readable structure.
- [x] Deprecated primary fields are absent from ADR/DEC primary records.

### Layer 3: Governance Mechanism

The mechanism must detect the defects that triggered this repair: stale accepted records, missing
DEC maps, ambiguous changelogs, stale registry roles, and hand-maintained reverse links.

Closeout requirement:

- [x] ADR metadata check validates record shape, dates, status, ledger, family index, and map
  coverage.
- [x] DEC metadata check validates record shape, frontmatter, dates, status, ledger, family index,
  and map coverage.
- [x] Decision integrity validates registry status, supersession graph, and cross-family invariants.
- [x] Decision family symmetry validates ADR/DEC surface parity and governance closeout-document
  consistency.
- [x] ADR/DEC ledger checks validate impact text, evidence, authority delta, and semantic bump
  shape.
- [x] ADR/DEC ledger checks classify typed evidence and typed impact categories.
- [x] ADR/DEC structural conflict checks block duplicate primary IDs, status/path drift, latest
  ledger/status contradictions, and supersession contradictions.
- [x] ADR/DEC implementation-link checks validate authored forward rows, concrete impact text, and
  derived reverse rows.
- [x] The decision-family registry is tracked and checked as the machine source for family
  contracts; missing registry state fails closed instead of falling back to static ADR/DEC values.
- [x] The generated decision-record manifest is synchronized and tracked as a reviewable machine
  projection with a declared schema artifact.
- [x] `di-effect docs decision report` exposes closeout readiness without mutating records or
  generated artifacts and can emit a schema-versioned JSON report.
- [x] `di-effect docs decision transaction` provides a dry-run-first semantic update route that
  writes only when `--apply` is explicit.
- [x] `di-effect docs decision supersede` and `di-effect docs decision archive` plan primary writes,
  archive moves, deletes, derived artifacts, and rollback state as one local text transaction.
- [x] `di-effect docs decision trace` exposes filtered graph evidence without requiring manual
  parsing of the generated graph and can emit a schema-versioned JSON report.
- [x] `di-effect docs decision staleness`, `drift`, `spot-check`, and `evidence-bundle` expose
  read-only review payloads for machines through `--report-json`.
- [x] `di-effect docs decision spot-check` derives the default accepted-record sample from the
  manifest and graph edge impact instead of hard-coded record IDs.
- [x] `di-effect docs decision evidence-bundle` rejects output paths outside `var/evidence/`.
- [x] The decision-family-symmetry gate verifies that decision quality closeout gates stay wired
  into changed-scope docs policy.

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

## Completed Landing Route

The route below is historical evidence for the completed local closeout. It is not an active
instruction queue.

### Phase A: Stabilize Current Branch

1. The task branch stayed based on `dev`.
1. Decision-record migration edits landed as coherent local commits.
1. Final policy passes were run after documentation, generated artifact, and OpenSpec changes.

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

The repair program archived its OpenSpec changes through the official lifecycle command, then
regenerated affected artifacts and reran policy.

```bash
di-effect repo openspec official validate --changes
di-effect repo openspec check change-completeness
di-effect repo openspec check artifact-paths
di-effect repo openspec official archive <decision-record-change>
```

Exit condition: archived change folders, live specs, generated docs, and policy gates agree.

### Phase E: Branch Export or Local Close

Selected route for this repair program: local closure.

For remote review only:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

For local closure after integration:

```bash
di-effect repo task-branch closeout task/<task-id>
```

Do not publish `task/*` or `integration/*` branches.

---

## Validation Matrix

| Gate                                                                                                                               | Purpose                                                | Required for Closeout |
| ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ | --------------------- |
| `di-effect docs check quality adr-metadata`                                                                                        | ADR record shape, body metadata order, and ledger      | Yes                   |
| `di-effect docs check quality dec-metadata`                                                                                        | DEC record shape, frontmatter, body order, and ledger  | Yes                   |
| `di-effect docs check quality decision-integrity`                                                                                  | Cross-family registry and supersession                 | Yes                   |
| `di-effect docs check quality decision-conflicts`                                                                                  | Status, ledger, path, ID, and supersession conflicts   | Yes                   |
| `di-effect docs check quality decision-family-symmetry`                                                                            | Family surface parity and governance-doc consistency   | Yes                   |
| `di-effect docs check quality decision-artifacts`                                                                                  | Decision indexes, maps, graph, changelog, manifest     | Yes                   |
| `di-effect docs check quality decision-version-guard`                                                                              | Semantic diff guard for changed primary records        | Yes                   |
| `di-effect docs check quality decision-boundary`                                                                                   | ADR/DEC authority boundary drift                       | Yes                   |
| `di-effect docs check quality adr-code-links`                                                                                      | ADR implementation links                               | Yes                   |
| `di-effect docs check quality dec-code-links`                                                                                      | DEC implementation links                               | Yes                   |
| `di-effect docs decision report`                                                                                                   | Closeout readiness and generated-artifact drift        | Yes                   |
| `di-effect docs decision report --report-json var/artifacts/docs/decision-closeout-report.json`                                    | Machine closeout report                                | Evidence              |
| `di-effect docs decision trace --record ADR-041 --limit 20`                                                                        | Record-level graph evidence inspection                 | Review sample         |
| `di-effect docs decision staleness --review-window-days 90`                                                                        | Review-clock aging and dangling evidence               | Review sample         |
| `di-effect docs decision drift --base-ref origin/dev --head-ref HEAD`                                                              | Changed target to decision mapping                     | Review sample         |
| `di-effect docs decision spot-check`                                                                                               | Manifest/graph-derived semantic sample                 | Review sample         |
| `di-effect docs decision evidence-bundle --output var/evidence/decision-record-closeout/evidence.md`                               | Local closeout evidence under `var/evidence/`          | Evidence              |
| `di-effect docs decision refresh --check`                                                                                          | Family summaries, graph, changelog, coverage, manifest | Yes                   |
| `di-effect docs sync registry --check`                                                                                             | DocOS registry drift                                   | Yes                   |
| `di-effect docs toctree --check`                                                                                                   | Navigation drift                                       | Yes                   |
| `di-effect repo openspec official validate --changes`                                                                              | OpenSpec change validity                               | Yes before archive    |
| `di-effect repo openspec check change-completeness`                                                                                | OpenSpec completeness                                  | Yes before archive    |
| `di-effect policy run --working-tree-scope --mode fast --docs-changed-only --mypy-changed-only --cli-changed-only --mermaid-cache` | Full changed-scope gate                                | Yes                   |

---

## Residual Backlog After Closeout

No known correctness backlog remains for the governed ADR/DEC closeout surface after the current
validation batch. The remaining rule is procedural: any newly discovered defect must become a new
OpenSpec-backed change instead of being treated as an implicit appendix to this closeout plan.

The mechanisms now cover the previously discovered residual risks: README summaries, record indexes,
dependency maps, canonical ADR/DEC frontmatter, canonical body metadata order, concrete ledger and
implementation-link impact text, typed ledger evidence, typed impact categories, semantic version
ledgers, the generated decision graph, the generated decision changelog, the generated coverage
matrix, the structural conflict detector, the fail-closed decision-family registry, generated
manifest schemas, guarded dry-run-first update authoring, transactional supersede/archive authoring,
schema-versioned read reports, `var/evidence/` evidence-bundle confinement, dynamic spot-check
selection, and changed-scope policy alignment.

---

## Closeout Decision

The ADR/DEC governance surface is locally closed when the task branch has been integrated into
`dev`, the associated OpenSpec change is archived, the generated artifacts are synchronized, and the
validation matrix above passes. `di-effect docs decision report` must read as ready after generated
artifact refresh, and targeted `di-effect docs decision trace` samples must expose the graph
evidence behind high-authority records. Future enhancements must open a new change rather than
treating this document as an active backlog.
