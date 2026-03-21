# OpenSpec Inventory and Cutover Matrix

- **Status**: Complete
- **Last Updated**: 2026-03-22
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

1. This document records repo-local canonicalization for `openspec/specs` and `openspec/changes`.
1. Decisions have been migrated out of OpenSpec to `docs/ssot/adr/` (see Batch 3).
1. Official-tool invocation and boundary rules are defined in:
   `docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC.md`.

---

## Current State (2026-03-22)

OpenSpec now follows the official layout:

| Surface                           | Format                        | Count | Notes                           |
| --------------------------------- | ----------------------------- | ----- | ------------------------------- |
| `openspec/specs/<domain>/spec.md` | domain spec (Requirements)    | 4     | governance, architecture, quality, agentic |
| `openspec/changes/<slug>/`        | folder-per-change (proposal)  | 2     | e2e demos                       |
| `openspec/changes/archive/`       | archived flat + folder changes| ~90   | historical                      |

---

## Migration History

### Batch 1 (Completed — specs flat→active)

Moved numbered spec files from `openspec/specs/000x-*.md` to `openspec/specs/active/000x-*.md`.

### Batch 2 (Completed — changes flat→active/archive)

Moved flat change notes into `openspec/changes/` and `openspec/changes/archive/`.

### Batch 3 (Completed — official OpenSpec alignment)

Final alignment to the official OpenSpec layout:

| Legacy Path Pattern                         | New Location                         | State     |
| ------------------------------------------- | ------------------------------------ | --------- |
| `openspec/decisions/active/000x-*.md`       | `docs/ssot/dec/DEC-0x-*.md`       | completed |
| `openspec/decisions/archive/000x-*.md`      | `docs/ssot/dec/DEC-0x-*.md`       | completed |
| `openspec/specs/active/000x-*.md`           | `openspec/specs/<domain>/spec.md`    | completed |
| `openspec/specs/active/` (flat numbered)    | `openspec/specs/<domain>/spec.md`    | completed |
| `openspec/changes/*.md` (flat files) | `openspec/changes/archive/2026-03/`  | completed |

Batch-3 completed actions:

1. `openspec/decisions/` directory removed — decisions are not part of official OpenSpec;
1. decision files migrated to `docs/ssot/dec/DEC-*.md`;
1. flat numbered specs consolidated into four domain specs (`openspec/specs/<domain>/spec.md`);
1. four domain specs created (`governance`, `architecture`, `quality`, `agentic`) with
   official Requirements/Scenarios format;
1. all flat change files archived; active changes now use folder-per-change format;
1. `check_spec_deltas.py` rewritten to validate domain specs and change folders;
1. PR/MR templates, workflow docs, and repo layout docs updated.

---

## Canonical Directory Contract

| Directory           | Allowed Content                                               |
| ------------------- | ------------------------------------------------------------- |
| `openspec/specs/`   | `README.md`, `template.md`, `<domain>/spec.md`               |
| `openspec/changes/` | `README.md`, `template.md`, `<slug>/` folders, `archive/`    |

Policy:

- specs are organized by domain, one `spec.md` per domain;
- changes use folder-per-change with required `proposal.md`;
- decisions live in `docs/ssot/adr/`, not under `openspec/`;
- archived changes move to `openspec/changes/archive/<date>/`;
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

## Related Documents

- [Archive: Information Architecture Canonicalization Plan](../00/02_ARCHIVE/13_INFORMATION_ARCHITECTURE_CANONICALIZATION_PLAN.md)
- [Archive: Enterprise Agentic Master Execution Plan](../00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md)
- [Cutover Stage Orchestration Protocol](12_CUTOVER_STAGE_ORCHESTRATION_PROTOCOL.md)
