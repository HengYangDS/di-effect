# OpenSpec Inventory and Cutover Matrix

- **Status**: Transitional
- **Last Updated**: 2026-03-18
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Provide a repository-wide OpenSpec inventory baseline and the executable path cutover matrix for
canonical information topology.

This document is the authoritative execution log for structure migration batches.

---

## Canonical Override

This inventory matrix remains valid as baseline evidence, but target-state decisions and execution
contracts are governed by:

- `docs/local-first-decoupling-blueprint/02_TARGET_END_STATE_PERFECT_DESIGN.md`
- `docs/local-first-decoupling-blueprint/03_IMPLEMENTATION_PROGRAM_AND_LEGACY_ERASURE.md`

Tool-boundary clarification:

1. This document records repo-local canonicalization for `specs/changes/decisions`.
1. It does not redefine OpenSpec official default layout (`openspec/specs`, `openspec/changes`).
1. Official-tool invocation and boundary rules are defined in:
   `docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECKIT_SPECFACT.md`.

---

## Inventory Snapshot (2026-03-10)

| Surface                        | Scope Rule                       | Count | Notes                                   |
| ------------------------------ | -------------------------------- | ----- | --------------------------------------- |
| `specs/active/*.md`            | numbered spec files only         | 8     | root keeps only entry docs and template |
| `decisions/active/*.md`        | numbered decision files only     | 7     | root keeps only entry docs and template |
| `changes/active/*.md`          | active date-stamped change notes | 104   | current month in-flight notes           |
| `changes/archive/2026-02/*.md` | archived closed change notes     | 91    | historical notes moved from flat root   |

Change note month distribution:

| Month     | Count |
| --------- | ----- |
| `2026-02` | 91    |
| `2026-03` | 104   |

---

## Normalization Findings

1. Flat layout in `specs/` and `decisions/` mixed canonical entry docs with operational artifacts.
1. Path references were hardcoded to old flat paths (`specs/000x`, `decisions/000x`) across
   OpenSpec docs, tests, and SSOT guidance.
1. `changes/` high-cardinality flat layout has been normalized into explicit active/archive lifecycle
   buckets.

---

## Cutover Matrix

### Batch 1 (Completed)

Status: completed and validated.

| Legacy Path Pattern       | Canonical Path Pattern           | State     |
| ------------------------- | -------------------------------- | --------- |
| `specs/000[0-9]-*.md`     | `specs/active/000[0-9]-*.md`     | completed |
| `decisions/000[0-9]-*.md` | `decisions/active/000[0-9]-*.md` | completed |

Mandatory follow-up completed in this batch:

- repository-wide reference rewrites for `specs/000` and `decisions/000` links;
- updates to templates and tests that embed OpenSpec paths;
- updates to `specs/README.md` and `decisions/README.md` indexes.

Validation summary:

- no remaining `specs/000` references;
- no remaining `decisions/000` references;
- OpenSpec check path-prefix rules remain valid because prefix matching is still rooted at
  `specs/`, `changes/`, and `decisions/`.

### Batch 2 (Completed)

Status: completed and validated.

| Legacy Path Pattern    | Canonical Path Pattern                 | State     |
| ---------------------- | -------------------------------------- | --------- |
| `changes/2026-03-*.md` | `changes/active/2026-03-*.md`          | completed |
| `changes/2026-02-*.md` | `changes/archive/2026-02/2026-02-*.md` | completed |

Batch-2 completed actions:

1. create `changes/active` and `changes/archive/2026-02` directories;
1. apply deterministic path rewrites for `changes/2026-02-*` and `changes/2026-03-*` references;
1. update `changes/README.md` to define lifecycle contract;
1. run OpenSpec and docs gates before merge.

Validation summary:

- no remaining active references to flat root paths (`changes/2026-02-*`, `changes/2026-03-*`);
- root `changes/` now serves as control surface only;
- unit tests and docs links are updated to canonical paths.

---

## Canonical Directory Contract

| Directory    | Allowed Content                                   |
| ------------ | ------------------------------------------------- |
| `specs/`     | `README.md`, `template.md`, `active/`, `archive/` |
| `decisions/` | `README.md`, `template.md`, `active/`, `archive/` |
| `changes/`   | `README.md`, `template.md`, `active/`, `archive/` |

Policy:

- root directories are control surfaces, not artifact dumps;
- numbered artifacts default to `active/`;
- superseded/closed artifacts move to `archive/` with stable links;
- all path moves require link rewrites in the same commit.

---

## Risk and Rollback

| Risk                    | Trigger                        | Mitigation                                             |
| ----------------------- | ------------------------------ | ------------------------------------------------------ |
| stale path references   | unresolved legacy path strings | repository-wide grep verification before merge         |
| gate regressions        | OpenSpec/doc checks fail       | rerun matrix checks and rollback move-only commit      |
| drift in future batches | ad-hoc manual path edits       | enforce mapping-table-first execution in this document |

Rollback rule:

- each migration batch must be a standalone commit that can be reverted without data loss.

---

## Next Action

Execute Batch 3 guardrails: enforce canonical OpenSpec topology (`active/` + `archive/`) in doc and
policy checks to block flat-path regressions.

---

## Related Documents

- [Archive: Information Architecture Canonicalization Plan](../00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md)
- [Archive: Enterprise Agentic Master Execution Plan](../00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md)
- [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
