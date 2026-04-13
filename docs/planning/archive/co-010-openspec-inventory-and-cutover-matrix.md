# OpenSpec Inventory and Cutover Matrix

- **Status**: Complete
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Provide a repository-wide OpenSpec inventory baseline and the executable path cutover matrix for
canonical information topology.

This document is the authoritative execution log for structure migration batches.

______________________________________________________________________

## Canonical Override

This inventory matrix remains valid as baseline evidence, but target-state decisions and execution
contracts are governed by:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)

Tool-boundary clarification:

1. This document records repo-local canonicalization for [`openspec/specs/`](../../../openspec/specs/README.md) and [`openspec/changes/`](../../../openspec/changes/README.md).
1. Decisions have been migrated out of OpenSpec to [DEC](../../dec/README.md) (see Batch 3).
1. Official-tool invocation and boundary rules are defined in:
   [`docs/operations/blueprint/bp-006-tool-capability-contract-openspec.md`](../../operations/blueprint/bp-006-tool-capability-contract-openspec.md).

______________________________________________________________________

## Current State (2026-03-22)

OpenSpec now follows the official layout:

| Surface                                                                    | Format                               | Count | Notes                                                                                                   |
| -------------------------------------------------------------------------- | ------------------------------------ | ----- | ------------------------------------------------------------------------------------------------------- |
| `openspec/specs/<capability>/spec.md`                                      | capability-local spec (Requirements) | 19    | live capability families are grouped in [`openspec/specs/README.md`](../../../openspec/specs/README.md) |
| `openspec/changes/<slug>/`                                                 | folder-per-change (proposal)         | 1     | current active change folders                                                                           |
| [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md) | archived flat + folder changes       | ~90   | historical                                                                                              |

______________________________________________________________________

## Migration History

### Batch 1 (Completed — specs flat→active)

Moved numbered spec files from `openspec/specs/000x-*.md` to a temporary `specs/active/000x-*.md` layout.

### Batch 2 (Completed — changes flat→active/archive)

Moved flat change notes into [`openspec/changes/`](../../../openspec/changes/README.md) and [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md).

### Batch 3 (Completed — official OpenSpec alignment)

Final alignment to the official OpenSpec layout:

| Legacy Path Pattern                                           | New Location                            | State     |
| ------------------------------------------------------------- | --------------------------------------- | --------- |
| former OpenSpec decision files in the legacy active surface   | `docs/dec/accepted/dec-00x-*.md`        | completed |
| former OpenSpec decision files in the legacy archived surface | `docs/dec/archive/dec-00x-*.md`         | completed |
| `specs/active/000x-*.md` (legacy numbered)                    | `openspec/specs/<capability>/spec.md`   | completed |
| `specs/active/` (flat numbered)                               | `openspec/specs/<capability>/spec.md`   | completed |
| `openspec/changes/*.md` (flat files)                          | `openspec/changes/archive/<date-slug>/` | completed |

Batch-3 completed actions:

1. `openspec/decisions/` directory removed — decisions are not part of official OpenSpec;
1. decision files migrated to the [DEC surface](../../dec/README.md) ([`docs/dec/accepted/`](../../dec/accepted/) and
   [`docs/dec/archive/`](../../dec/archive/));
1. flat numbered specs consolidated into capability-local specs (`openspec/specs/<capability>/spec.md`);
1. live ownership moved to capability-local surfaces; broad concern buckets remain navigation
   groupings, not spec owners;
1. all flat change files archived; active changes now use folder-per-change format;
1. [check_spec_deltas.py](../../../scripts/checks/check_spec_deltas.py) rewritten to validate
   capability-local specs and change folders;
1. PR/MR templates, workflow docs, and repo layout docs updated.

______________________________________________________________________

## Canonical Directory Contract

| Directory                                                  | Allowed Content                                                                                                                                                             |
| ---------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`openspec/specs/`](../../../openspec/specs/README.md)     | [`openspec/specs/README.md`](../../../openspec/specs/README.md), [`openspec/specs/template.md`](../../../openspec/specs/template.md), `<capability>/spec.md`                |
| [`openspec/changes/`](../../../openspec/changes/README.md) | [`openspec/changes/README.md`](../../../openspec/changes/README.md), [`openspec/changes/template.md`](../../../openspec/changes/template.md), `<slug>/` folders, `archive/` |

Policy:

- specs are organized by capability, one `spec.md` per live capability owner;
- changes use folder-per-change with required `proposal.md`;
- tooling and process decisions live in [DEC](../../dec/README.md); architecture ADRs remain in
  [ADR](../../adr/README.md);
- archived changes move to [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md) `<date>/`;
- all path moves require link rewrites in the same commit.

______________________________________________________________________

## Risk and Rollback

| Risk                    | Trigger                        | Mitigation                                             |
| ----------------------- | ------------------------------ | ------------------------------------------------------ |
| stale path references   | unresolved legacy path strings | repository-wide grep verification before merge         |
| gate regressions        | OpenSpec/doc checks fail       | rerun matrix checks and rollback move-only commit      |
| drift in future batches | ad-hoc manual path edits       | enforce mapping-table-first execution in this document |

Rollback rule:

- each migration batch must be a standalone commit that can be reverted without data loss.

______________________________________________________________________

## Related Documents

- [Archive: Information Architecture Canonicalization Plan](../ecosystem/archive/information-architecture-canonicalization-plan.md)
- [Archive: Enterprise Agentic Master Execution Plan](../ecosystem/archive/enterprise-agentic-master-execution-plan.md)
- [Cutover Stage Orchestration Protocol](co-009-cutover-stage-orchestration-protocol.md)
