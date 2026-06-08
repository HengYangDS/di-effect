---
Status: stable
Date: 2026-04-14
---

# OpenSpec Inventory and Cutover Matrix

- **Status**: Archived
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../README.md)
- **Owner**: Architecture Committee

## Purpose

Provide a repository-wide OpenSpec inventory baseline and the executable path cutover matrix for
canonical information topology.

This document is the authoritative execution log for structure migration batches.

---

## Canonical Override

This inventory matrix remains valid as baseline evidence, but target-state decisions and execution
contracts are governed by:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`][ref-1]
- [Implementation Program and Residue Erasure][ref-2]

Tool-boundary clarification:

1. This document records repo-local canonicalization for
   [`openspec/specs/`](../../../../openspec/specs/README.md) and
   [`openspec/changes/`](../../../../openspec/changes/README.md).
1. Decisions have been migrated out of OpenSpec to [DEC](../../../decisions/dec/README.md) (see
   Batch 3).
1. Official-tool invocation and boundary rules are defined in:
   [`docs/operations/blueprint/bp-006-tool-capability-contract-openspec.md`][ref-3].

---

## Current State (2026-03-22)

OpenSpec now follows the official layout:

| Surface                                                                       | Format                               | Count | Notes                                                                                                      |
| ----------------------------------------------------------------------------- | ------------------------------------ | ----- | ---------------------------------------------------------------------------------------------------------- |
| `openspec/specs/<capability>/spec.md`                                         | capability-local spec (Requirements) | 19    | live capability families are grouped in [`openspec/specs/README.md`](../../../../openspec/specs/README.md) |
| `openspec/changes/<slug>/`                                                    | folder-per-change (proposal)         | 1     | current active change folders                                                                              |
| [`openspec/changes/archive/`](../../../../openspec/changes/archive/README.md) | archived flat + folder changes       | ~90   | historical                                                                                                 |

---

## Migration History

### Batch 1 (Completed — specs flat→active)

Moved numbered spec files from `openspec/specs/000x-*.md` to a temporary `specs/active/000x-*.md`
layout.

### Batch 2 (Completed — changes flat→active/archive)

Moved flat change notes into [`openspec/changes/`](../../../../openspec/changes/README.md) and
[`openspec/changes/archive/`](../../../../openspec/changes/archive/README.md).

### Batch 3 (Completed — official OpenSpec alignment)

Final alignment to the official OpenSpec layout:

| Historical Path Pattern                                           | New Location                               | State     |
| ----------------------------------------------------------------- | ------------------------------------------ | --------- |
| former OpenSpec decision files in the historical active surface   | `docs/decisions/dec/accepted/dec-00x-*.md` | completed |
| former OpenSpec decision files in the historical archived surface | `docs/decisions/dec/archive/dec-00x-*.md`  | completed |
| `specs/active/000x-*.md` (historical numbered)                    | `openspec/specs/<capability>/spec.md`      | completed |
| `specs/active/` (flat numbered)                                   | `openspec/specs/<capability>/spec.md`      | completed |
| `openspec/changes/*.md` (flat files)                              | `openspec/changes/archive/<date-slug>/`    | completed |

Batch-3 completed actions:

1. `openspec/decisions/` directory removed — decisions are not part of official OpenSpec;
1. decision files migrated to the [DEC surface](../../../decisions/dec/README.md)
   ([`docs/decisions/dec/accepted/`](../../../decisions/dec/accepted) and
   [`docs/decisions/dec/archive/`](../../../decisions/dec/archive));
1. flat numbered specs consolidated into capability-local specs
   (`openspec/specs/<capability>/spec.md`);
1. live ownership moved to capability-local surfaces; broad concern buckets remain navigation
   groupings, not spec owners;
1. all flat change files archived; active changes now use folder-per-change format;
1. [`di-effect repo openspec check spec-deltas`][ref-4] rewritten to validate capability-local specs
   and change folders;
1. PR/MR templates, workflow docs, and repo layout docs updated.

---

## Canonical Directory Contract

| Directory                                                     | Allowed Content                                                                                                                                                                   |
| ------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`openspec/specs/`](../../../../openspec/specs/README.md)     | [`openspec/specs/README.md`](../../../../openspec/specs/README.md), [`openspec/specs/template.md`](../../../../openspec/specs/template.md), `<capability>/spec.md`                |
| [`openspec/changes/`](../../../../openspec/changes/README.md) | [`openspec/changes/README.md`](../../../../openspec/changes/README.md), [`openspec/changes/template.md`](../../../../openspec/changes/template.md), `<slug>/` folders, `archive/` |

Policy:

- specs are organized by capability, one `spec.md` per live capability owner;
- changes use folder-per-change with required `proposal.md`;
- tooling and process decisions live in [DEC](../../../decisions/dec/README.md); architecture ADRs
  remain in [ADR](../../../decisions/adr/README.md);
- archived changes move to
  [`openspec/changes/archive/`](../../../../openspec/changes/archive/README.md) `<date>/`;
- all path moves require link rewrites in the same commit.

---

## Risk and Rollback

| Risk                    | Trigger                            | Mitigation                                             |
| ----------------------- | ---------------------------------- | ------------------------------------------------------ |
| stale path references   | unresolved historical path strings | repository-wide grep verification before merge         |
| gate regressions        | OpenSpec/doc checks fail           | rerun matrix checks and rollback move-only commit      |
| drift in future batches | ad-hoc manual path edits           | enforce mapping-table-first execution in this document |

Rollback rule:

- each migration batch must be a standalone commit that can be reverted without data loss.

---

## Related Documents

- [Archive: Information Architecture Canonicalization Plan][ref-5]
- [Archive: Enterprise Agentic Master Execution Plan][ref-6]
- [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-2]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/spec_deltas.py
[ref-5]: ../information-architecture/ia-001-information-architecture-canonicalization-plan.md
[ref-6]: co-003-enterprise-agentic-master-execution-plan.md
