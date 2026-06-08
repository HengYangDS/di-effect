---
Status: stable
Date: 2026-04-14
---

# Repository Mechanism Landscape

- **Status**: Active
- **Last Updated**: 2026-04-14

## One-Sentence Conclusion

The current repository is a converging system with residual historical shells still visible in some
code and documents: repo-local `control_plane` is the active lifecycle authority, `GitLab` remains
the remote projection surface, no second authority remains canonical, `OpenSpec` governs normative
transition artifacts inside the `transition` layer, `DocOS` remains the document governance surface,
and some older control-plane narratives still linger in active planning docs.

This leads to three consequences:

1. A few high-visibility documents can still misdescribe current authority truth even when machine
   policy has converged.
1. Migration cost remains high because some scripts and narratives still carry provider-specific
   implementation coupling.
1. Documentation overlap persists until active truth, compatibility residue, and archive-only
   evidence are separated more strictly.

---

## Mechanism Layer Full Picture (Beyond DI-Effect Core Code)

| Mechanism Domain                          | Current Implementation (Facts)                                                                             | Key Evidence Files                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Current Issues                                                                                           |
| ----------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Work Control Plane                        | Policy defaults to repo-local `control_plane`; `gitlab` is adapter-only                                    | [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | Provider-specific residue still exists in scripts and docs, so active truth can still be misread         |
| Provider Lock                             | Has single-master validation and adapter-only mechanism                                                    | [`packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/control_plane_lock.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Rules are stable, but historical control-plane narrative residuals still need cleanup                    |
| Process Main Entry                        | `run_agentic_workflow` uses provider/runtime decoupled orchestration                                       | [`packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | Main path is neutralized; historical descriptions and compatibility traces still need ongoing cleanup    |
| Control-Plane Core Implementation Residue | Repo-owned CLI/state/event/task-board implementation residue                                               | `packages/di-effect-cli/src/di_effect_cli/control_plane/*`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Conflicts with "reuse mature tools" direction; retained surface is still too large                       |
| Opportunity Discovery                     | Package-owned discovery commands read `var/system/chronicle.jsonl` and land via unified control-plane port | `di-effect repo autonomy single-agent`, `di-effect repo workflow agentic`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Auto-evolution pipeline now converges on one fact stream; remaining provider residue still needs cleanup |
| OpenSpec Constraints                      | Defined by repo-local package checks for front matter/section/layout rules                                 | [`spec_deltas.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/spec_deltas.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | Conflates "OpenSpec tooling capability" with "repo directory conventions"                                |
| OpenSpec Tool Runtime                     | Installs `@fission-ai/openspec` in [`tools/agentic`](../../../tools/agentic) container                     | [`tools/agentic/Dockerfile`](../../../tools/agentic/Dockerfile)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | Tool exists, but governance logic primarily in local custom scripts                                      |
| Noncanonical Runtime-Brand Residue        | Exists as agentic runtime components in compose and checkers                                               | [`tools/agentic/docker-compose.agentic-tools.yml`](../../../tools/agentic/docker-compose.agentic-tools.yml), [`packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/agentic_toolchain.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/agentic_toolchain.py)                                                                                                                                                                                                                                                                                                                                                                                                 | Conflicts with the zero noncanonical runtime-brand residue goal                                          |
| Docker-first Runtime                      | Self-governed scheduling, gating, and execution boundaries are institutionalized                           | [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml), [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py)                                                                                                                                                                                                                                                                                                                                                                               | Boundaries are strong, but coupling points with work control plane and doc governance plane remain       |
| DocOS Document Governance                 | Has batch-based rollout, registry sync, contracts/uniqueness checks                                        | [`packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py), [`packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py), [`packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/batches.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/batches.py), [`packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/sync.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/sync.py) | Governance capability is strong, but long-running parallel planning documents create narrative noise     |
| Multi-Agent Role Orchestration            | Dynamic worktree-bounded human/coordinator/worker collaboration plus a retained role template residue      | [`.config/tooling/control_plane/team/role-matrix.template.json`](../../../.config/tooling/control_plane/team/role-matrix.template.json)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | Role labels remain useful, but seat numerology is residue and should not shape active architecture       |
| Historical second-authority residue       | Removed from active runtime and tooling surfaces; remaining mentions are documentation debt                | [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml), [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/work_tracking_convergence.py)                                                                                                                                                                                                                                                                                                                                                         | Active truth must delete the residue instead of treating it as an optional authority                     |

---

## Factual Verification of User Concerns

### "Is OpenSpec a specification term or a tool capability?"

The two are conflated:

1. The repository refers collectively to [`openspec/specs/`](../../../openspec/specs/README.md),
   [`openspec/changes/`](../../../openspec/changes/README.md), and
   [`docs/decisions/dec/`](../../decisions/dec/README.md) as the OpenSpec surface.
1. Simultaneously, the OpenSpec CLI tool is installed in containers.
1. The actual strong constraints (metadata/section/layout) are primarily implemented by this
   repository's [`spec_deltas.py`][implementation-spec-deltas-implementation] package-owned gate
   logic, not directly provided by the external OpenSpec tool.

This is the source of the misleading perception you identified: the same word refers to two
different layers of objects.

### "Is the external drift adapter still retained?"

The current state is "historical competitor SDD tool has been removed; drift governance converged to
in-repo gating and evidence chains":

1. The historical competitor SDD tool has been removed from the project toolchain per DEC-08 and is
   no longer an active capability.
1. Active pipelines have removed the external drift adapter execution surface (runtime/MCP/probe).
1. The end-to-end main process goal is a single verifiable closed loop of OpenSpec + repo-native
   gates.

### "Should a second authority remain canonical?"

Based on current repository policy and the converged kernel, no:

1. Some historical second-authority references still exist in archived evidence and active planning
   docs.
1. Those references do not define current architecture truth.
1. Seat templates are historical residue and have no authority value.

The real question is not "can it run" but "have scripts and automation pipelines removed
provider-specific coupling so compatibility residue can retire without kernel damage."

### Current authority truth and target authority truth

Current repository facts (As-Is):

1. [`.config/tooling/repo/work_tracking.toml`][config-work-tracking-config] has
   `[defaults].provider = "control_plane"`.
1. Same file: `single_master = "control_plane"` and `adapter_only = ["gitlab"]`.
1. In other words, the documented lifecycle authority source is the repo-local `control_plane`.
1. `GitLab` is the remote projection/review surface; no second authority is canonical.

Target state (To-Be):

1. Keep `control_plane` as the ordinary local lifecycle authority.
1. Keep `GitLab` as the remote projection, review, CI, rebuild, and multi-user collaboration
   surface.
1. Delete any remaining historical second-authority residue once it is discovered.

Prerequisites for residue completion (all must be satisfied simultaneously):

1. `ControlPlanePort` is landed; workflow scripts have no direct provider connections.
1. Projection reconciliation windows consistently meet thresholds (state/evidence/link consistency).
1. Provider readiness, single-master lock, adapter-only gate, and active-scope residue checks all
   stay green.

---

## Quantitative Baseline (Historical Repository Keyword Coverage Snapshot)

Statistics date: 2026-03-17 (`git grep` full repo)

| Keyword                                 | Files Hit |
| --------------------------------------- | --------- |
| noncanonical runtime-brand token family | 150       |
| `OpenSpec/openspec`                     | 43        |
| `DocOS/docos`                           | 28        |
| `retired projection token`              | 29        |
| `retired goal-synthesis token family`   | 13        |
| `historical second-authority residue`   | 47        |
| `GitLab/gitlab`                         | 143       |
| `autonomy`                              | 100       |
| `Docker-first`                          | 46        |

Supplementary observations:

1. Retired control-plane vocabulary has the heaviest distribution in
   [`packages/`](../../../packages) (core implementation layer), followed by command-plane entries
   and [`skills/`](../../../skills/README.md).
1. Retired task-orchestrator / parallel-spec-runner / goal-synthesis terms are mainly concentrated
   in [`tools/agentic/`](../../../tools/agentic/README.md),
   [`docs/planning/`](../../planning/README.md), and some package-owned check implementations.
1. DocOS has entered the operational layer (scripts + config); it is not "only mentioned in
   documents."

---

## Why the Current State Is Fundamentally Unreasonable

### Architecture Layer

1. "Control-plane abstraction" and "implementation coupling" coexist: policy files declare
   pluggability, but execution scripts hard-code provider-specific task-state paths.
1. "Tool reuse" and "custom re-implementation" coexist: OpenSpec is verbally reused, but key
   constraints remain scattered in local package-owned repo checks.
1. "Single-master principle" and "multi-system historical residuals" coexist: the semantic
   boundaries of GitLab, historical second-authority residue, and noncanonical task-state paths have
   not converged into a single code path.

### Operations Layer

1. Docker-first boundary governance is mature, but lacks a unified event contract across task
   governance, document governance, and the opportunity engine.
1. Auto-evolution pipelines (discover/sync/tune) work, but "task landing" is strongly dependent on
   the older backlog structure.

### Documentation Layer

1. Planning documents have many layers, large volume, and repetitive narratives.
1. The same concept is used inconsistently across different documents (most notably OpenSpec /
   control-plane master semantics).
1. A single "current facts vs. target end state" authoritative explanation document is missing,
   leading to constant verbal clarification during execution.

---

## Current State Conclusion (Migration Prerequisites)

To complete convergence toward the required end state (repo-local `control_plane` authority, GitLab
projection, compatibility residue retirement, and zero noncanonical runtime-brand residue), three
realities must be accepted first:

1. This is not a "replace one task board" problem but rather "decoupling and rearranging six
   mechanism surfaces."
1. A brief cutover window is acceptable, but the cutover window must have strict boundaries and
   explicit residual-deletion deadlines.
1. Build the abstraction ports first (port/provider/event contract), then do tool replacement;
   otherwise it is only swapping one hard-coded dependency for another.

[config-work-tracking-config]: ../../../.config/tooling/repo/work_tracking.toml
[implementation-spec-deltas-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/spec_deltas.py
