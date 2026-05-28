---
Status: stable
Date: 2026-04-14
---

# W0 Baseline Freeze and Conflict Matrix (Quick Landing Version)

- **Status**: Archived
- **Last Updated**: 2026-03-27

## Purpose

Put "current facts, target state, conflicting documents, and resolution actions" in the same table
to avoid continued reliance on verbal clarification.

---

## Current Authoritative Set (W0)

The following documents have the highest interpretation priority in this migration round:

1. [`docs/operations/blueprint/bp-001-repository-mechanism-landscape.md`][ref-1]
1. [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`][ref-2]
1. `docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md`
   ([reference][ref-3])
1. [`docs/operations/blueprint/bp-005-ide-adapter-strategy-pycharm-vscode.md`][ref-4]
1. [`docs/operations/blueprint/bp-006-tool-capability-contract-openspec.md`][ref-5]
1. [`docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`][ref-6] (this document)

Conflict resolution rules:

1. If SSOT historical documents conflict with the above set, the above set takes precedence.
1. Historical documents may be retained but must be explicitly marked `Deprecated` or `Historical`.

---

## Conflict Matrix (First Batch)

| Path                                                                                                                                                      | Conflict Point                                                                                   | Action                                                                                                        | Status    |
| --------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------- | --------- |
| [`docs/guides/reference/archive/control-plane-unified-operating-baseline.md`](../../guides/reference/archive/control-plane-unified-operating-baseline.md) | Historical control-plane narrative was still reachable from active reference surfaces            | Moved to archive path, removed active-surface linkage, and pointed current docs at kernel convergence sources | Completed |
| [`docs/guides/reference/README.md`](../../guides/reference/README.md)                                                                                     | Still describes document #15 as the universal unified model                                      | Added migration note, marked document as transitional baseline                                                | Completed |
| [`docs/planning/README.md`](../../planning/README.md)                                                                                                     | Multiple entries default to noncanonical runtime-brand narratives without historical attribution | Added migration note, supplemented authoritative pointers, marked historical entries                          | Completed |
| [`docs/guides/reference/spec-workflow.md`](../../guides/reference/spec-workflow.md)                                                                       | "No external CLI" statement conflicts with current OpenSpec tool boundary                        | Changed to CLI-first, added OpenSpec official directory vs repo-local directory boundary                      | Completed |
| noncanonical root command-tree entry                                                                                                                      | Key opportunity pipeline description directly bound to historical control-plane task model       | Changed to provider-agnostic terminology with migration note                                                  | Completed |
| [`tools/README.md`](../../../tools/README.md)                                                                                                             | [`tools/agentic`](../../../tools/agentic/) described as the standard main path                   | Marked as a historical transitional component with target removal declaration                                 | Completed |

---

## Terminology Mapping (Prevent Conflation)

| Term                                            | Correct Meaning                                                          | Forbidden Conflation                                                   |
| ----------------------------------------------- | ------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| OpenSpec                                        | Official tool capability (CLI, official directory and process semantics) | Must not be directly equated with `openspec/{specs,changes,decisions}` |
| Spec authoring bootstrap                        | OpenSpec official flow (`di-effect repo openspec official init`)         | Must not introduce competing tools disguised as complementary          |
| Repo-native drift gate                          | Drift detection/sync capability (active pipeline)                        | Must not be treated as task master controller truth                    |
| repo-local `openspec/{specs,changes,decisions}` | This repo's governance directory contract                                | Must not be called the OpenSpec official directory                     |
| Control Plane                                   | Lifecycle port and provider adapter layer                                | Must not be bound to any single tool brand                             |
| Mode-S                                          | Single worktree pseudo-multi-agents                                      | Must not claim "true parallel multi-worktree"                          |
| Mode-P                                          | Multi-worktree true multi-agents                                         | Must not omit master controller gates and reconciliation               |

---

## Deletion Window (W0 Freeze)

Unified rules remain in effect:

1. `N`: add `DEPRECATED` marking with replacement path.
1. `N+1`: delete old implementation.
1. `N+2`: remove compatibility tails and allowlists.

W0 output only performs "marking + pointing + boundary freeze"; no large-scale destructive deletions
in this batch.

---

## W1 Relay Input

W1 (control-plane port abstraction) must directly consume the results of this document:

1. All new scripts and documents use provider-agnostic terminology.
1. Adding new provider-specific direct lifecycle write paths is forbidden.
1. New check items must be able to recognize "historical documents are allowed to exist but must not
   masquerade as current authority."

---

## W1 Quick Progress Status (2026-03-17)

Completed (first batch code decoupling):

1. Added `di_effect_tooling.work_tracking.tasks` unified task port (supports `control_plane/gitlab`
   task adapters).
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py` changed to
   read/write through the task port, no longer directly importing
   `di_effect_cli.control_plane.commands.tasking.tasks`.
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py` completed the
   same replacement.
1. Both scripts added `--work-provider` parameter with default switched to `gitlab` (can be
   explicitly overridden).
1. Added [`tests/unit/di_effect_tooling/test_work_tracking_task_routing.py`][ref-7] and passed
   targeted tests.

Completed (second batch code decoupling):

1. `run_agentic_workflow.py` introduced runtime provider resolution and executor abstraction:
   `work_provider` without native runtime defaults to `noop-fallback` strategy (retired
   control-plane compatibility requires explicit specification).
1. Workflow init/runtime steps/commit command changed to be generated through runtime adapter
   builder functions.
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py` and
   `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py` added provider
   capability detection and automatic degradation: unsupported providers automatically force
   `dry-run` with degradation reason logged.
1. `work_tracking.tasks` added `provider_capabilities/state_supported/operation_supported`.
1. Runbook entries updated to provider-adapter descriptions, reducing "default provider-specific
   truth" narrative.

Still pending for subsequent batches (updated):

1. `run_agentic_workflow.py` centralized orchestration to be split into truly provider-agnostic
   control-plane service.
1. Opportunity pipeline provider real adaptation is landed; subsequent work is real integration
   testing and production hardening (permissions, field mapping, failure recovery).
1. Old runtime components enter the deletion window for execution.

[ref-1]: bp-001-repository-mechanism-landscape.md
[ref-2]: bp-002-local-first-pluggable-architecture.md
[ref-3]: bp-004-implementation-program-and-residue-erasure.md
[ref-4]: bp-005-ide-adapter-strategy-pycharm-vscode.md
[ref-5]: bp-006-tool-capability-contract-openspec.md
[ref-6]: bp-007-w0-baseline-freeze-conflict-matrix.md
[ref-7]: ../../../tests/unit/di_effect_tooling/test_work_tracking_task_routing.py
