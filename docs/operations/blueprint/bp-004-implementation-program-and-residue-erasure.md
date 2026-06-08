# Best Landing Path (Migration Plan + Residual Cleanup + Deep Doc Governance)

- **Status**: Active
- **Last Updated**: 2026-04-14

## Goals and Constraints

Goals:

1. Migrate from the current state to the end state of local-first execution, `control_plane` as the
   single primary master, GitLab as the remote projection surface, compatibility-provider residue
   only, and no active historical runtime-brand residue.
1. Keep the temporary cutover window only for the time explicitly allowed, and give it a hard end.
1. Remove code and documentation residue for noncanonical orchestration, proof-runner, and
   goal-synthesis runtime brands.

Constraints:

1. The system must stay runnable throughout the migration.
1. Each phase needs verifiable evidence and a rollback point.
1. Documentation governance must move in lockstep with code changes.

Execution modes, defined in parallel for the full program:

1. `Mode-S` (single worktree): pseudo-multi-agent execution inside one worktree, matching the
   current `PyCharm + AI Assistant` operating style.
1. `Mode-P` (parallel worktrees): true multi-agent execution across multiple worktrees with strict
   isolation.
1. Recommended sequence: converge the control plane and contracts under `Mode-S` first, then expand
   `Mode-P` deliberately.

---

## Phase Overview

| Phase | Name                        | Goal                                                                                           | Output                                            |
| ----- | --------------------------- | ---------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| P0    | Baseline freeze             | Freeze the current state and define cleanup boundaries                                         | asset list, conflict list, stage board            |
| P0.5  | Capability-contract freeze  | Freeze OpenSpec boundaries and the repo-native drift gate                                      | tool capability contract + gate draft             |
| P1    | Port before implementation  | Introduce control-plane ports and remove direct script coupling                                | `ControlPlanePort` and provider service           |
| P2    | Local closed-loop proof     | Prove repo-local `control_plane` + Chronicle / Evidence end to end                             | closed-loop pipeline and evidence package         |
| P3    | Short projection window     | Keep `control_plane` as sole master; allow GitLab / compat providers only as mirrors or drills | projection reconciliation report                  |
| P4    | Master lock                 | Lock `control_plane` as default authority and block non-master writes                          | single-master lock report                         |
| P5    | Opportunity-path decoupling | Remove provider-specific task-state dependence from discover / sync / tune                     | opportunity hub + projection sync                 |
| P6    | Runtime residue removal     | Delete runtime and documentation residue for noncanonical runtime-brand components             | deletion list + passing gates                     |
| P7    | Deep document governance    | Converge DocOS and remove conflicting / stale authority docs                                   | documentation conflict map + registry convergence |
| P8    | Final acceptance            | Validate zero residue, recoverability, and switchability                                       | final acceptance package                          |

---

## Phase Details

### P0 Baseline Freeze

Key actions:

1. Freeze the keyword baseline for targeted runtime-brand token families, `OpenSpec`, `DocOS`, and
   `autonomy`.
1. Draw an explicit boundary between active surfaces and archive surfaces.
1. Create deletion-window rules: mark as deprecated first, then delete.

Completion criteria:

1. one baseline document and one unified path list exist,
1. the team agrees on which files are expected to disappear in the end state.

Rollback point:

1. this phase adds lists and markers only and can be reverted cleanly.

### P0.5 Capability-Contract Freeze

Key actions:

1. Freeze the inputs, outputs, call paths, and forbidden modes for OpenSpec and the repo-native
   drift gate.
1. Write `CLI-first + MCP-thin-bridge` into runbooks and script comments.
1. Freeze a terminology map so that tool identity, repository directory convention, and adapter
   contract are not mixed together.

Completion criteria:

1. one authority contract document exists and enters documentation gates,
1. new scripts stop mixing tool names, directory names, and control-plane semantics.

Rollback point:

1. contract documents land incrementally and do not disrupt the active chain.

### P1 Port Before Implementation

Key actions:

1. Add the `control_plane` port layer and provider service.
1. Route task write operations in
   `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution` `agentic_workflow.py`
   ([implementation][implementation-agentic-workflow]) through that port.
1. Keep the temporary fallback path briefly but emit deprecation logs and forbid new direct calls.

Completion criteria:

1. every workflow writes tasks through the unified port,
1. the noncanonical provider path remains compatibility-only instead of the default path.

Rollback point:

1. keep a feature flag around the old provider path for emergency fallback.

### P2 Local Closed-Loop Proof

Key actions:

1. Prove the create-task -> transition-state -> write-evidence -> close-task loop on the local
   `control_plane`.
1. Run a minimum collaboration flow across `task/*` worktree boundaries.
1. Connect Chronicle, evidence links, OpenSpec changes, and code changes into one proof package.

Completion criteria:

1. one local machine can complete the full loop without depending on an external task system,
1. every step carries evidence such as work item IDs, state changes, artifact links, and Chronicle
   entries.

Rollback point:

1. keep the proof-of-concept isolated on its own branch if necessary.

### P3 Short Cutover Window

Key actions:

1. During the cutover window, only one `master_provider` may write lifecycle state.
1. `gitlab` may only project, adapt, or run recovery drills. It must not become the default
   authority.
1. Emit reconciliation after every critical change for state, priority, assignee, and evidence-link
   parity.

Completion criteria:

1. the stability-window sample count satisfies `required_runs` and drift stays within threshold,
1. there is no double-write conflict and no sync loop.

Rollback point:

1. the cutover configuration can be reduced back to single-master immediately.

### P4 Master Lock

Key actions:

1. Explicitly freeze `single_master = "control_plane"` in policy.
1. Block any lifecycle write from non-master providers.
1. Update workflow scripts, runbooks, and MCP profiles so that the primary-master declaration stays
   aligned.

Master-lock steps:

1. Keep `[defaults].provider = "control_plane"` in
   [`.config/tooling/repo/work_tracking.toml`][config-work-tracking].
1. Keep `[control_plane].single_master = "control_plane"` and leave `gitlab` in `adapter_only` mode.
1. Rerun provider-readiness, single-master-lock, and adapter-only gates and archive the evidence.

Completion criteria:

1. single-master lock checks are green,
1. adapters perform no unauthorized lifecycle writes, and
1. both `Mode-S` and `Mode-P` pass the same master gate.

Rollback point:

1. the previous policy file remains available for fast rollback.

### P5 Opportunity-Path Decoupling

Key actions:

1. Converge `discover_*` inputs on `var/system/chronicle.jsonl`.
1. Rework `sync_*` to remove direct calls into `di_effect_cli.control_plane.commands.tasking.tasks`.
1. Build one `opportunity -> control_plane_port -> projection` synchronization module.

Completion criteria:

1. opportunity discovery continues to run,
1. task landing writes to `control_plane` first and projects outward to GitLab by policy,
   independent of noncanonical provider implementations.

Rollback point:

1. keep the discovery scripts available in read-only mode and disable apply mode when provider
   writes drift from the `control_plane` SSOT or produce unreconciled remote mutations.

### P6 Runtime Residue Removal

Key actions:

1. Remove the noncanonical services and image layers from
   [`tools/agentic/`](../../../tools/agentic/README.md).
1. Remove associated token requirements from the relevant checks.
1. Remove related descriptions and references from scripts and docs.

Completion criteria:

1. keyword scans show zero residue on the active surface,
1. runtime gates and the main flow stop referencing noncanonical runtime-brand components.

Rollback point:

1. keep a tagged release before the deletion for short-term fallback.

### P7 Deep Document Governance

Key actions:

1. Classify documents as `authoritative`, `operational`, or `archive`.
1. Resolve same-topic conflicts so each topic keeps one authority document.
1. Rerun full DocOS checks: registry, contracts, uniqueness, format, and links.
1. Remove terminology misuse, especially places that blur tool capability with repository policy.

Completion criteria:

1. every topic has one authority entrypoint,
1. documentation gates are green and the conflict list is empty.

Rollback point:

1. archive / deletion actions land in batches so each batch can be rolled back independently.

### P8 Final Acceptance

Key actions:

1. Run the zero-residue scan.
1. Run a recovery drill from `control_plane -> GitLab projection -> local rebuild`.
1. Run a new-session 10-minute recovery drill.
1. Emit the final acceptance package and freeze the baseline.

Completion criteria:

1. zero residue,
1. recoverability and switchability both pass,
1. every critical gate is green.

Execution status:

1. completed; see
   [`bp-016-acceptance-closeout-and-baseline-freeze.md`][runbook-bp-016-acceptance-closeout-and-baseline-freeze].

---

## Deprecation Markers and Deletion Window Rules

Unified rule:

1. version `N`: add a `DEPRECATED` marker plus a replacement path,
1. version `N+1`: remove the old implementation across code, docs, and command surfaces,
1. version `N+2`: remove compatibility branches, checker allowlists, and ownerless references.

Recommended marker:

```text
[DEPRECATED][REMOVE_IN: <version/date>]
replacement: <new_path_or_command>
owner: <team_or_role>
```

---

## No-Residue Cleanup Checklist (Priority)

### Code and Script Surfaces

Core paths that must be handled include, but are not limited to:

1. [`packages/di-effect-cli/src/di_effect_cli/control_plane/`][implementation-control-plane]
1. `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/control_plane.py`
   ([implementation][implementation-control-plane-servers])
1. `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution` `agentic_workflow.py`
   ([implementation][implementation-agentic-workflow])
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
   ([implementation][implementation-cli-command])
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
   ([implementation][implementation-cli-command])
1. [`.config/tooling/control_plane/profiles/README.md`][config-profiles-readme]

### Tool Runtime Surface

1. [`tools/agentic/Dockerfile`](../../../tools/agentic/Dockerfile)
1. [`tools/agentic/docker-compose.agentic-tools.yml`][workflow-docker-compose-agentic-tools]
1. `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli` `agentic_toolchain.py`
   ([implementation][implementation-agentic-toolchain])
1. [`.config/env/tools/.env.tools.example`][config-env-tools]

### Documentation Surface

1. supersede and archive
   [`control-plane-unified-operating-baseline.md`][guide-control-plane-unified-operating-baseline]
   so it no longer appears in active authority navigation,
1. clean retired-component references under `docs/planning/archive/co-*`,
1. remove old-mechanism wording from entrypoint docs such as noncanonical root command-tree entry
   and [`tools/README.md`](../../../tools/README.md), and
1. remove retired alias paths and naming residue from skill documentation.

---

## Deep Documentation Governance Program

Governance principles:

1. one topic, one authority document,
1. every authority document must declare version, owner, effective scope, and conflict decision,
1. planning documents are not permanent accumulation zones and must be archived or deleted after the
   stage closes.

Governance actions:

1. build a document-conflict matrix of topic, current authority, conflicting documents, and action,
1. classify unresolved or contradictory documents as `fix`, `deprecate`, or `delete`,
1. execute through DocOS batches instead of one big-bang rewrite, and
1. attach evidence and rollback notes to each batch.

---

## Acceptance and Gates for the End State

Recommended end-state gates:

1. control-plane gates: single master, adapter-only, provider readiness,
1. runtime gates: no Docker-first bypass on critical paths,
1. documentation gates: DocOS contracts, registry, uniqueness, and format all green,
1. residue gates: zero targeted keywords on the active surface.

Suggested scan command pattern:

```powershell
git grep -n -I -E "<historical-token-bundle>" -- packages scripts tools docs skills .config
```

Expected result: zero hits on the active surface.

---

## Risks and Responses

Main risks:

1. cutover migration introduces state drift,
1. aggressive document cleanup creates knowledge gaps,
1. opportunity-engine changes increase short-term noise,
1. the team is still accustomed to older direct-write commands.

Response strategy:

1. keep the cutover window short and reconcile after every critical change,
1. mark deprecated paths before deleting them,
1. change synchronization ports before changing scoring logic, and
1. keep migration runbooks and command maps visible during the cutover.

---

## Final Hard Gate

Migration is complete only when all of the following are true:

1. primary-master switching is configurable without changing business scripts,
1. noncanonical runtime-brand token families are absent from active code and active documentation,
1. the responsibilities of OpenSpec, the repo-native drift gate, and DocOS are stable and
   executable,
1. Docker-first critical paths remain intact, and
1. a new session can resume within 10 minutes.

[config-env-tools]: ../../../.config/env/tools/.env.tools.example
[config-profiles-readme]: ../../../.config/tooling/control_plane/profiles/README.md
[config-work-tracking]: ../../../.config/tooling/repo/work_tracking.toml
[guide-control-plane-unified-operating-baseline]: ../../guides/reference/archive/control-plane-unified-operating-baseline.md
[implementation-agentic-toolchain]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/agentic_toolchain.py
[implementation-agentic-workflow]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[implementation-cli-command]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[implementation-control-plane]: ../../../packages/di-effect-cli/src/di_effect_cli/control_plane/
[implementation-control-plane-servers]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/control_plane.py
[runbook-bp-016-acceptance-closeout-and-baseline-freeze]: ./bp-016-acceptance-closeout-and-baseline-freeze.md
[workflow-docker-compose-agentic-tools]: ../../../tools/agentic/docker-compose.agentic-tools.yml
