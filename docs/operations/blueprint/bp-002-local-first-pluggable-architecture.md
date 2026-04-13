# Local-First Pluggable Architecture

- **Status**: Active
- **Last Updated**: 2026-03-27

## End-State Definition (Conclusion First)

The end state is not "replacing one tool" but rather "a stable pluggable system":

1. Local-first: development, governance, verification, and recovery can all be completed locally in a closed loop.
1. Local single master: ordinary execution defaults to the repo-local `control_plane`; GitLab stays a remote projection surface and `YouTrack` is compatibility residue only.
1. Capability reuse first: OpenSpec/DocOS each handle their specialty; no more reinventing wheels.
1. Runtime governance is independent: Docker-first handles critical execution boundaries without tight binding to the task master controller.
1. Opportunity evolution is Chronicle-driven: discover, score, sync, and fix form a generic pipeline that does not depend on legacy control-plane data structures or legacy task-event logs as a sole truth source.
1. Ultimate zero residuals: no active code or active documents for legacy control-plane, legacy task orchestrator, legacy parallel spec runner, or legacy goal synthesis adapter remain in the repository.

______________________________________________________________________

## End-State Architecture (Six Planes)

______________________________________________________________________

## Control Plane

Goal: decouple "task lifecycle" from specific platforms.

Unified port (schematic):

```text
ControlPlanePort
  - create_work_item()
  - update_work_item()
  - transition_state()
  - add_evidence_link()
  - query_backlog()
```

Provider plugins:

1. `control_plane` (canonical local lifecycle authority)
1. `gitlab` (remote projection, review, CI, collaboration, rebuild)
1. `youtrack` (compatibility provider only; removable without kernel damage)

Hard rules:

1. Only one `master_provider` is allowed at any given time.
1. Non-master providers are restricted to adapter/mirror behavior only.
1. All write operations go through `ControlPlanePort`; scripts are forbidden from directly connecting to specific APIs.

Default master switch rules:

1. Ordinary local execution uses `[defaults].provider = "control_plane"` and `single_master = "control_plane"`.
1. `gitlab` and `youtrack` are adapter-only unless policy is deliberately switched for a bounded migration or recovery drill.
1. Any authority-plane adjustment must go through configuration release; hard-coding in scripts is forbidden.

______________________________________________________________________

## Spec & Decision Plane

Goal: layer "specification content" separately from "tool implementation."

1. `OpenSpec`: specification semantic validation, structured modeling, CLI automation (including draft initialization).
1. `Repo-native drift gate`: specification-implementation drift detection and evidence output (in-repo gating pipeline).
1. [`openspec/specs/`](../../../openspec/specs/README.md), [`openspec/changes/`](../../../openspec/changes/README.md), and [`docs/dec/`](../../dec/README.md): in-repo specification storage contract (local governance convention; not equivalent to the OpenSpec official directory).

Boundary between OpenSpec official directory and repo directory:

1. The OpenSpec official directory defaults to under [`openspec/`](../../../openspec/), with live specs under [`openspec/specs/`](../../../openspec/specs/README.md) and changes under [`openspec/changes/`](../../../openspec/changes/README.md) (`proposal.md/design.md/tasks.md`, etc.).
1. This repository's current repo-local contract across [`openspec/specs/`](../../../openspec/specs/README.md), [`openspec/changes/`](../../../openspec/changes/README.md), and [`docs/dec/`](../../dec/README.md) must not be referred to as the OpenSpec official directory.
1. "Tool capability (OpenSpec CLI)" and "repo governance directory (repo contract)" must be explicitly layered in documents and scripts.

Hard rules:

1. "OpenSpec tool capability" and "repo directory conventions" must be described with explicit layering.
1. Directory specification validation should preferentially reuse OpenSpec capabilities; repo-custom validation only fills gaps rather than re-implementing the full semantic set.

Invocation path rules (OpenSpec):

1. `CLI-first`: the primary automation path uses the OpenSpec CLI and standard repo check scripts.
1. `MCP-thin-bridge`: MCP/IDE serves only as a bridge; it does not redefine tool semantics.
1. `No semantic re-implementation`: repo scripts only supplement repo-specific constraints and do not rewrite the full upstream semantics.

IDE interaction boundary:

1. The auditable entry point for OpenSpec and repo-native drift gate must be CLI or repo scripts.
1. Slash/MCP is only an interaction bridge layer; it does not constitute a new specification semantic source.
1. If the IDE does not support slash tools, it must fall back to the CLI path; creating parallel processes is forbidden.

______________________________________________________________________

## Drift Governance Plane

Goal: hand "specification-implementation consistency" to dedicated tools; reduce script stitching.

1. `Repo-native drift gate` handles drift detection and evidence output.
1. Output enters the `Opportunity Hub` uniformly (rather than writing directly in a specific task board format).

______________________________________________________________________

## Runtime Governance Plane (Runtime Plane)

Goal: preserve Docker-first determinism advantages while decoupling from the task system.

1. Critical gates and release paths remain Docker-first.
1. Runtime health, scheduling, and recovery are still handled by the `manage_autonomy_*` series.
1. Control-plane switching (YouTrack/GitLab) does not affect Docker boundary rules.

Host vs. Docker responsibility matrix:

| Surface                        | Host-native (allowed)                    | Docker-first (required)                             | Notes                                                        |
| ------------------------------ | ---------------------------------------- | --------------------------------------------------- | ------------------------------------------------------------ |
| Control-plane API adaptation   | Provider SDK config, connectivity checks | Gate-level pipeline execution and policy validation | Host side for dev integration; gates still go through Docker |
| OpenSpec authoring flow        | CLI init, spec iteration, IDE triggers   | Unified pre-release check chain                     | Balances development efficiency and release determinism      |
| Quality gates & CI-equivalent  | Explicit exemptions only                 | Mandatory by default                                | Per `execution_boundary.toml`                                |
| Document governance (DocOS)    | Local preview and incremental fixes      | Batch validation and release checks                 | Prevents "passes locally, fails in pipeline"                 |
| Opportunity evolution pipeline | Local exploration and dry-run            | Formal apply and evidence archival                  | Reduces risk of accidental writes to master controller       |

______________________________________________________________________

## Document Governance Plane (Doc Governance Plane)

Goal: DocOS becomes the single document control plane.

1. `run_docos_rollout` / `generate_ssot_views` / `check_doc_*` form the unified governance chain.
1. Documents must have: authority level, status, source, deprecation policy, and conflict resolution rules.
1. Remove "parallel narrative" documents; retain only executable and verifiable single-source-of-truth content.

______________________________________________________________________

## Opportunity & Evolution Plane

Goal: decouple opportunity discovery and task landing from legacy control-plane.

Unified pipeline:

1. `collect`: gather events, quality signals, drift, and runtime signals.
1. `score`: unified scoring model.
1. `select`: policy-based selection (traceable).
1. `sync`: write to the master controller system via `ControlPlanePort`.
1. `verify`: post-execution write-back of effectiveness metrics.

Key points:

1. Input uses Chronicle as the default judged-execution stream and may fall back to legacy event logs only as compatibility residue.
1. Output no longer calls legacy control-plane task API but uses the provider-agnostic control-plane port.

______________________________________________________________________

## Tool Capability Reuse Matrix (Avoid Reinventing Wheels)

| Capability                          | Reused Tool                                                     | End-State Role      | Notes                                                                                       |
| ----------------------------------- | --------------------------------------------------------------- | ------------------- | ------------------------------------------------------------------------------------------- |
| Spec modeling / validation          | OpenSpec                                                        | Primary capability  | Handles spec semantics and structure; no longer re-implemented by repo scripts              |
| Spec draft initialization           | OpenSpec (CLI/init + templates)                                 | Primary capability  | Uses official flow to generate spec skeleton and land in repo contract                      |
| Spec-implementation drift detection | Repo-native drift gate                                          | Primary capability  | Handles drift reports and evidence; no longer scattered across scripts                      |
| Document structure governance       | DocOS                                                           | Primary capability  | Unified registry/contracts/uniqueness/rollout                                               |
| Work control master                 | `control_plane` + GitLab projection + optional YouTrack adapter | Pluggable authority | Authority switched by policy without modifying upper-layer process scripts                  |
| Critical execution boundary         | Docker-first runtime                                            | Primary capability  | Retained and decoupled from the work control plane                                          |
| Task orchestration (legacy)         | legacy control-plane / legacy task orchestrator                 | Decommission        | Remove residuals in end state; avoid dual-system coexistence                                |
| Parallel execution (legacy)         | legacy parallel spec runner                                     | Decommission        | Replace with standard work tree + policy scheduling; retain capability, not brand residuals |
| Goal synthesis (legacy)             | legacy goal synthesis adapter                                   | Decommission        | Functionality merged into Opportunity/Planning pipeline                                     |

______________________________________________________________________

## Dynamic Worker Positioning In The End State

The end state does not depend on a fixed seat matrix:

1. `1` human provides incentive, judgment, and exception authority.
1. `1` coordinator decomposes work into governed transition slices.
1. `N` workers execute isolated worktree-bounded slices in parallel.

Role labels remain useful as routing vocabulary, but they are not fixed seats, license counts, or
mandatory org topology.

______________________________________________________________________

## End-State Repository Structure (Recommended)

Recommended to form explicitly layered packages (schematic):

```text
packages/di-effect-tooling/src/di_effect_tooling/
  control_plane/
    ports.py
    service.py
    providers/
      control_plane.py
      gitlab.py
      youtrack.py
  spec_plane/
    openspec_adapter.py
  drift_plane/
    policy_gates.py
  opportunity/
    pipeline.py
    sync.py
    scoring.py
  doc_governance/
    docos_runtime.py
```

Single policy entry points:

1. `.config/tooling/repo/control_plane.toml` (authority selection, adapter policy, field mappings)
1. `.config/tooling/repo/opportunity.toml` (opportunity scoring and sync policy)
1. `.config/tooling/repo/doc_governance.toml` (DocOS strictness and governance scope)

______________________________________________________________________

## End-State Hard Constraints (Non-Negotiable)

1. In active code and active documents, keyword count for `legacy control-plane/legacy task orchestrator/legacy parallel spec runner/legacy goal synthesis adapter` is `0`.
1. Authority-plane switching changes only configuration, not business process scripts.
1. Specification governance uses the combined capabilities of OpenSpec + DocOS + repo-native drift gate as primary; no more rewriting equivalent capabilities.
1. Docker-first critical boundaries remain in effect.
1. All auto-evolution tasks are driven by the unified Opportunity Pipeline.

______________________________________________________________________

## Why "Perfect Design" Is Not Wishful Thinking

The current repository already possesses the major prerequisite assets to achieve this end state:

1. Has provider policy and lock check foundations.
1. Has local control-plane runtime, GitLab projection flow, and compatibility YouTrack surfaces for bounded migration or removal.
1. Has Docker-first boundary governance and autonomous runtime.
1. Has DocOS batch governance pipeline.
1. Has opportunity discovery and auto-optimization script systems.

What is missing is "unified abstraction ports + strict residual elimination execution," not building from scratch.

______________________________________________________________________

## Reference Sources (Official + Repository Facts)

Official sources:

1. OpenSpec site: [openspec.dev](https://openspec.dev/)
1. OpenSpec repository: [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)
1. OpenSpec Getting Started: [getting-started.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
1. OpenSpec CLI: [cli.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md)
1. OpenSpec Supported Tools: [supported-tools.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/supported-tools.md)

Repository fact sources:

1. [`.config/tooling/repo/work_tracking.toml`](../../../.config/tooling/repo/work_tracking.toml) (current defaults and single-master lock)
1. [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml) (Docker-first execution boundary)
1. [`scripts/run/run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py) (workflow still has legacy-control-plane centralized history)
1. [`scripts/checks/check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py) (repo-local specification validation gap-filling script)
