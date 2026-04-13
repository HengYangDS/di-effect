# Repository Mechanism Landscape

- **Status**: Active
- **Last Updated**: 2026-03-27

## One-Sentence Conclusion

The current repository is not a "single architecture" but rather "multiple mechanisms layered together":
`GitLab/YouTrack/local-control-plane` coexist, `OpenSpec (tooling)` and repo conventions across
[`openspec/specs/`](../../../openspec/specs/README.md),
[`openspec/changes/`](../../../openspec/changes/README.md), and
[`docs/dec/`](../../dec/README.md) are mixed, `DocOS` and multiple planning documents run in
parallel, `Docker-first` and local shortcuts coexist, and opportunity discovery is tightly coupled
with the historical control-plane event stream.

This leads to three consequences:

1. Many terms exist but boundaries are unclear; the team has inconsistent understanding of "who is the master controller."
1. Migration cost is high because critical scripts still have legacy-control-plane implementation coupling.
1. Documents overlap and conflict with each other, and governance cost keeps rising.

______________________________________________________________________

## Mechanism Layer Full Picture (Beyond DI-Effect Core Code)

| Mechanism Domain                                                                       | Current Implementation (Facts)                                                             | Key Evidence Files                                                                                                                                                                                                                                                                                                      | Current Issues                                                                                                                   |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Work Control Plane                                                                     | Policy defaults to `gitlab` single master, but allows `youtrack`/`control_plane`           | [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml)                                                                                                                                                                                                                           | "Single master" and "multi-provider coexistence" exist simultaneously, causing cognitive fragmentation                           |
| Provider Lock                                                                          | Has single-master validation and adapter-only mechanism                                    | [`scripts/checks/check_work_tracking_control_plane_lock.py`](../../../scripts/checks/check_work_tracking_control_plane_lock.py)                                                                                                                                                                                         | Rules are stable, but historical control-plane narrative residuals still need cleanup                                            |
| Process Main Entry                                                                     | `run_agentic_workflow` uses provider/runtime decoupled orchestration                       | [`scripts/run/run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py)                                                                                                                                                                                                                                   | Main path is neutralized; historical descriptions and compatibility traces still need ongoing cleanup                            |
| Legacy Control Plane Core Implementation                                               | Independent CLI + state + event + task board system                                        | `packages/di-effect-cli/src/di_effect_cli/agents/*`                                                                                                                                                                                                                                                                     | Conflicts with "eliminate reinvented wheels" direction; maintenance surface is too large                                         |
| Opportunity Discovery                                                                  | Discovery scripts read `var/system/chronicle.jsonl` and land via unified task adapter port | `scripts/maintenance/discover_*`, `sync_*`                                                                                                                                                                                                                                                                              | Auto-evolution pipeline now converges on one fact stream; remaining task-provider residue still needs cleanup                    |
| OpenSpec Constraints                                                                   | Defined by custom check scripts for front matter/section/layout rules                      | [`scripts/checks/check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py)                                                                                                                                                                                                                                   | Conflates "OpenSpec tooling capability" with "repo directory conventions"                                                        |
| OpenSpec Tool Runtime                                                                  | Installs `@fission-ai/openspec` in [`tools/agentic`](../../../tools/agentic/) container    | [`tools/agentic/Dockerfile`](../../../tools/agentic/Dockerfile)                                                                                                                                                                                                                                                         | Tool exists, but governance logic primarily in local custom scripts                                                              |
| Legacy parallel spec runner / legacy task orchestrator / legacy goal synthesis adapter | Exists as agentic runtime components in compose and checkers                               | [`tools/agentic/docker-compose.agentic-tools.yml`](../../../tools/agentic/docker-compose.agentic-tools.yml), [`scripts/checks/check_agentic_toolchain_runtime.py`](../../../scripts/checks/check_agentic_toolchain_runtime.py)                                                                                          | Conflicts with "ultimately no legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter residuals" goal |
| Docker-first Runtime                                                                   | Self-governed scheduling, gating, and execution boundaries are institutionalized           | [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml), [`scripts/checks/check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py)                                                                                                            | Boundaries are strong, but coupling points with work control plane and doc governance plane remain                               |
| DocOS Document Governance                                                              | Has batch-based rollout, registry sync, contracts/uniqueness checks                        | [`scripts/run/run_docos_rollout.py`](../../../scripts/run/run_docos_rollout.py), [`scripts/docs/generate_ssot_views.py`](../../../scripts/docs/generate_ssot_views.py)                                                                                                                                                  | Governance capability is strong, but long-running parallel planning documents create narrative noise                             |
| Multi-Agent Role Orchestration                                                         | Has 6+2 seat template (1 human + 1 coordinator + 6 core + 2 expansion)                     | [`.config/tooling/agents/team/role-matrix.template.json`](../../../.config/tooling/agents/team/role-matrix.template.json)                                                                                                                                                                                               | Role model is mature, but binding with legacy coordination skill remains heavy                                                   |
| YouTrack Localization                                                                  | Has local docker compose, MCP overlay, bootstrap scripts                                   | [`tools/youtrack/docker-compose.youtrack.yml`](../../../tools/youtrack/docker-compose.youtrack.yml), [`tools/mcp/mcp.youtrack.shared.example.json`](../../../tools/mcp/mcp.youtrack.shared.example.json), [`scripts/ops/bootstrap_agentic_team_workspace.py`](../../../scripts/ops/bootstrap_agentic_team_workspace.py) | Works end-to-end, but is not yet the sole master-controller path                                                                 |

______________________________________________________________________

## Factual Verification of User Concerns

### "Is OpenSpec a specification term or a tool capability?"

Currently the two are conflated:

1. The repository refers collectively to [`openspec/specs/`](../../../openspec/specs/README.md),
   [`openspec/changes/`](../../../openspec/changes/README.md), and
   [`docs/dec/`](../../dec/README.md) as the OpenSpec surface.
1. Simultaneously, the OpenSpec CLI tool is installed in containers.
1. The actual strong constraints (metadata/section/layout) are primarily implemented by this repository's [`check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py) custom logic, not directly provided by the external OpenSpec tool.

This is the source of the misleading perception you identified: the same word refers to two different layers of objects.

### "Is the external drift adapter still retained?"

The current state is "historical competitor SDD tool has been removed; drift governance converged to in-repo gating and evidence chains":

1. The historical competitor SDD tool has been removed from the project toolchain per DEC-08 and is no longer an active capability.
1. Active pipelines have removed the external drift adapter execution surface (runtime/MCP/probe).
1. The end-to-end main process goal is a single verifiable closed loop of OpenSpec + repo-native gates.

### "Can YouTrack 10 seats cover the legacy control-plane?"

Based on existing repository assets, it is technically feasible:

1. A YouTrack local containerized startup path exists.
1. A YouTrack MCP overlay exists.
1. A 10-seat role matrix template exists.

The real resistance is not "can it run" but "have scripts and automation pipelines completely removed legacy control-plane coupling."

### "Current default master" and "target default master" are two different things

Current repository facts (As-Is):

1. [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml) has `[defaults].provider = "gitlab"`.
1. Same file: `single_master = "gitlab"`, `youtrack` is in `adapter_only` mode.
1. In other words, today's lifecycle authority source is GitLab, not YouTrack.

Target state (To-Be):

1. After migration, switch to `single_master = "youtrack"` to fulfill the "local-first" policy.
1. GitLab transitions to adapter/mirror (or serves as a collaboration endpoint per policy) and no longer holds lifecycle authority.

Prerequisites for master switch (all must be satisfied simultaneously):

1. `ControlPlanePort` is landed; workflow scripts have no direct provider connections.
1. Dual-track reconciliation window consistently meets thresholds (state/priority/assignee/evidence link consistency).
1. Provider readiness, single-master lock, adapter-only gate all green.

______________________________________________________________________

## Quantitative Baseline (Current Repository Keyword Coverage Scale)

Statistics date: 2026-03-17 (`git grep` full repo)

| Keyword                                    | Files Hit |
| ------------------------------------------ | --------- |
| `legacy control-plane token family`        | 104       |
| `legacy task orchestrator/task-master-ai`  | 26        |
| `legacy parallel spec runner token family` | 20        |
| `OpenSpec/openspec`                        | 43        |
| `DocOS/docos`                              | 28        |
| `legacy projection token`                  | 29        |
| `legacy goal-synthesis token family`       | 13        |
| `YouTrack/youtrack`                        | 47        |
| `GitLab/gitlab`                            | 143       |
| `autonomy`                                 | 100       |
| `Docker-first`                             | 46        |

Supplementary observations:

1. Legacy control-plane has the heaviest distribution in [`packages/`](../../../packages/) (core implementation layer), followed by [`scripts/`](../../../scripts/README.md) and [`skills/`](../../../skills/README.md).
1. Legacy task orchestrator / legacy parallel spec runner / legacy goal synthesis adapter are mainly concentrated in [`tools/agentic/`](../../../tools/agentic/README.md), [`docs/planning/`](../../planning/README.md), and some check scripts.
1. DocOS has entered the operational layer (scripts + config); it is not "only mentioned in documents."

______________________________________________________________________

## Why the Current State Is Fundamentally Unreasonable

### Architecture Layer

1. "Control-plane abstraction" and "implementation coupling" coexist: policy files declare pluggability, but execution scripts hard-code legacy control-plane.
1. "Tool reuse" and "custom re-implementation" coexist: OpenSpec is verbally reused, but key constraints remain scattered in local scripts.
1. "Single-master principle" and "multi-system historical residuals" coexist: the semantic boundaries of GitLab, YouTrack, and legacy control-plane have not converged into a single code path.

### Operations Layer

1. Docker-first boundary governance is mature, but lacks a unified event contract across task governance, document governance, and the opportunity engine.
1. Auto-evolution pipelines (discover/sync/tune) work, but "task landing" is strongly dependent on the legacy backlog structure.

### Documentation Layer

1. Planning documents have many layers, large volume, and repetitive narratives.
1. The same concept is used inconsistently across different documents (most notably OpenSpec / control-plane master semantics).
1. A single "current facts vs. target end state" authoritative explanation document is missing, leading to constant verbal clarification during execution.

______________________________________________________________________

## Current State Conclusion (Migration Prerequisites)

To move toward the required end state (local-first, pluggable, switchable master controller, no legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter residuals), three realities must be accepted first:

1. This is not a "replace one task board" problem but rather "decoupling and rearranging six mechanism surfaces."
1. A brief dual-track period is acceptable, but the dual-track window must have strict boundaries and explicit residual-deletion deadlines.
1. Build the abstraction ports first (port/provider/event contract), then do tool replacement; otherwise it is only swapping one hard-coded dependency for another.
