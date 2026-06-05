# Tasks: Docs Lifecycle Cleanup

---

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm `document-lifecycle` capability routing and delta spec coverage.
- [x] 0.3 Record the lightweight design boundary for docs/runtime and archive queue changes.

---

## Implementation

- [x] 1.1 Implement configured docs freshness scanning.
- [x] 1.2 Exclude archived and historical documents from active freshness findings.
- [x] 1.3 Emit archive-candidate JSON report output.
- [x] 1.4 Reclassify stale planning and deployment records as archived historical docs.
- [x] 1.5 Update archive-candidate queue paths, docs, and tests for the current planning index.

---

## Validation

- [x] 2.1 Run targeted unit tests for freshness runtime, docs command wrapper, archive queue, and
  rollout runtime.
- [x] 2.2 Run docs freshness, registry, artifact, and archive-candidate queue gates.

---

## Closeout

- [x] 3.1 Archive the OpenSpec change before task closeout.
