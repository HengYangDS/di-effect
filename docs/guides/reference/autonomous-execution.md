# Autonomous Execution

- **Doc ID**: DOC-GUIDE-022
- **Status**: Active
- **Last Updated**: 2026-03-28
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define the autonomous execution protocol for agents and document how
> assumptions, evidence, and safety gates are handled.

Autonomous execution is the default operating mode for agents in this repo. It means continuing
without repeated confirmations while recording assumptions and keeping SSOT, evidence, and safety
gates consistent.
For system-level governance and rollout sequencing, see [Repository Governance Operating
Model](repo-governance-operating-model.md) and [Kernel Convergence and Residue
Erasure](../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md).
For Docker FIRST runtime boundary and modernization sequencing, see [Docker FIRST Runtime Governance
Roadmap](docker-first-runtime-governance-roadmap.md).
For Temporal runtime operating model and recovery guidance, see [Temporal Migration
Playbook](temporal-migration-playbook.md).

______________________________________________________________________

## Scope and Non-Goals

> **Section Goal**: Set clear boundaries for what this protocol covers.

In scope:

- Agent execution behavior for safe changes.
- Assumption logging and evidence retention.
- Runbook mapping for autonomous workflows.

Out of scope:

- Changes to public APIs without ADR updates.
- Security or destructive operations without explicit approval.

Scheduling note:

- Unattended scheduling is owned by Temporal schedules managed inside Docker runtime via
  [`scripts/maintenance/manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py).
- Host platform startup registration (Windows Task Scheduler / Linux systemd / macOS launchd) is
  forbidden for runtime ownership and treated as residue cleanup only.
- Canonical namespace is `di-effect` (not `default`) with explicit metadata ownership.
- Managed job naming is canonical kebab-case:
  `single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance`.
- Managed workflow naming is per-job (template: `di-effect.{job_name}`) for lane-level isolation and observability.
- `opportunity-discovery` owns scout discovery for refactor/skill opportunities; scheduled
  `single-agent-cycle` reuses artifacts instead of re-running scout discovery.
- When dedicated learning schedules are enabled, scheduled `single-agent-cycle` disables curator role
  to avoid duplication with learning lane jobs.
- Scheduler learning lane includes skill-weight tuning, external-knowledge ingest, and memory
  retention maintenance.

______________________________________________________________________

## Execution Boundary (Host vs Docker)

> **Section Goal**: Remove ambiguity by defining strict host/container execution ownership.

Canonical boundary:

- Host local is limited to Git plumbing and Docker launch control:
  `git add|commit|push`, `docker compose up|down|exec`, and editor actions.
- Gate and automation execution runs in Docker gate containers by default, including:
  `pre-commit`, `pre-push`, policy checks, CI pipelines, and test lanes.
- Agent-orchestrated quality gates must target Docker gate services, not host interpreters.

Enforcement path:

- [`.githooks/pre-commit`](../../../.githooks/pre-commit) starts/uses `gate-dev` and runs gate steps in container.
  It retries transient git `index.lock` contention automatically.
  Interactive commit flow skips selected expensive semantic hooks by default; use the existing
  heavy-lane env toggles to restore commit-time enforcement when needed.
  Long-running commands now stream output directly, emit liveness heartbeats via
  `DI_EFFECT_PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS`, and support an opt-in timeout through
  `DI_EFFECT_PRE_COMMIT_COMMAND_TIMEOUT_SECONDS`.
- [`.githooks/pre-push`](../../../.githooks/pre-push) starts/uses `gate-dev` and runs fast CI smoke in container by default
  (hosted-template sync + consistency checks).
  Set `DI_EFFECT_PRE_PUSH_STRICT=1` to run strict fast CI (hardening + policy + tests) on push.
  Set `DI_EFFECT_PRE_PUSH_HARDENING=1` to keep hardening enabled in smoke mode.
  New-branch pushes derive changed scope from the tracked remote default branch merge-base before
  widening to conservative template checks.
- Pre-push/pre-commit now short-circuit startup when `gate-dev` is already running to reduce
  repeated `docker compose up` overhead.
- `python -m scripts.run.run_policy --mode full` may reuse bounded read-only parallel batches and
  cache-backed safe overrides when the step contract remains repo-wide; tune the worker cap with
  `DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS`.
- Shared command evidence surfaces emit heartbeats through `DI_EFFECT_COMMAND_HEARTBEAT_SECONDS`
  and support opt-in command timeouts through `DI_EFFECT_COMMAND_TIMEOUT_SECONDS`.
- [`scripts/run/run_ci_pipeline.py`](../../../scripts/run/run_ci_pipeline.py) rejects host-local
  execution unless in hosted CI or break-glass.
- `just` quality/test/automation entrypoints (`policy`, `lint`, `precommit-*`, `ci*`, `test*`,
  `docs`, `doc-checks-fast`, `examples`, `data-platform`, `agentic-*`, `matrix`, `tox-matrix-*`)
  are routed to `gate-dev`.
- [`scripts/checks/check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py) is a blocking gate in lint/pre-commit and validates
  hook markers, Docker-routed `just` recipes, CI pipeline boundary markers, and unattended git
  policy settings.
- Execution-boundary policy source is [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml)
  (override via `DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH`).

Manual human window lock:

- Humans can temporarily block unattended commit/push flows by creating
  `var/tools/autonomous/locks/manual-window.lock`.
- While the lock exists, unattended
  [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py)
  with `--commit` skips auto-commit.
- Remove the lock after manual operations complete to re-enable unattended commit flow.

Break-glass:

- Set `DI_EFFECT_ALLOW_HOST_GATES=1` for emergency host execution when Docker is unavailable.
- Break-glass is temporary and should be recorded in run evidence/notes when used.

______________________________________________________________________

## Definitions

> **Section Goal**: Clarify key terms and avoid ambiguity.

- Autonomous execution: continue without repeated confirmation, while logging assumptions and
  evidence.
- Assumption: a default decision made when multiple choices exist.
- Evidence: artifacts and logs stored under `var/evidence/<tag>`.
- Revisit flag: `revisit=true` marks items that require explicit follow-up.
- Creative-Destructive Mode: explicit opt-in path for high-impact refactors with enforced
  convergence to DRY/SOLID/MECE/SSOT.

______________________________________________________________________

## Unattended Startup (Docker Canonical)

> **Section Goal**: Provide an executable baseline so the autonomy scheduler survives restarts.

Canonical scheduler command:

```bash
python -m scripts.maintenance.manage_temporal_schedules apply \
  --namespace di-effect \
  --workflow-name 'di-effect.{job_name}' \
  --profile daily --cycle-stage full --verify-mode fast \
  --temporal-jobs single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance \
  --discovery-minutes 180 --learning-minutes 180
```

Policy note:

- Host scheduler apply/create paths are blocked by Docker FIRST policy.
- Legacy host scheduler ownership is cleanup-only through centralized residue tooling.
- Scheduler apply is heartbeat-gated by Temporal worker liveness. Runtime scheduler checks
  `AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_PATH` each cycle; stale, missing, or non-running
  heartbeat (`AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS`) skips apply for that cycle.
- When `AUTONOMY_REMOVE_SCHEDULES_WHEN_WORKER_STALE=true`, stale heartbeat triggers schedule
  removal before the next reconciliation window to prevent timeout storms.
- Temporal worker writes `starting|running|stopped` heartbeat snapshots via
  `run_temporal_worker --heartbeat-path --heartbeat-seconds`.

Unified runtime control-plane (docker-only, required for unattended service mode):

```bash
# Docker auto mode (no local fallback; docker unavailable -> fail)
python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto
python -m scripts.maintenance.manage_autonomy_runtime status --runtime auto --require-running --require-healthy
python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation
python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
```

Temporal runtime control-plane (required when temporal primary is enabled):

```bash
python -m scripts.maintenance.manage_temporal_runtime start
python -m scripts.maintenance.manage_temporal_runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 100
```

Docker runtime substrate:

- Compose: [`tools/autonomy/docker-compose.autonomy-dev.yml`](../../../tools/autonomy/docker-compose.autonomy-dev.yml)

- Image: [`tools/autonomy/Dockerfile`](../../../tools/autonomy/Dockerfile)

- Gate service: `gate-dev` (long-lived command runner for hooks, `just`, and agent gates).

- Operator-facing entrypoints should prefer `just` recipes; [`justfile`](../../../justfile) resolves Docker gate
  compose/project defaults from
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py).

- Additional gate services for strict workload partitioning:

  - `gate-ci`: CI lanes, test lanes, matrix/emulator execution.
  - `gate-docs`: docs build/lint lanes and example/doc-platform lanes.
  - `gate-security`: security scans (for example `gitleaks`).

- [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml) defines recipe-to-service mapping; boundary checks fail when a recipe
  runs on a non-canonical gate service.

- OpenSpec is an on-demand CLI/toolchain capability inside gate/runtime images; it is not a
  dedicated always-on Docker service in the autonomy runtime topology.

- Container UX tools include `tmux`, `jq`, `ripgrep`, `fd`, and `yq`.

- CI emulator toolchain in image includes `act`, `gitlab-ci-local`, `actionlint`, and `bun`.

- Type-check toolchain in image includes `mypy` + supplemental `ty` (`ty` lane requires Python
  3.8+ only; repository compatibility remains py36-py313 through matrix and policy gates).

- Compose runtime mounts `/var/run/docker.sock` to support CI emulation from inside container.

- Local emulator defaults are pinned to repo-local files:
  [`.config/ci/act.local.yml`](../../../.config/ci/act.local.yml) and [`.config/ci/gitlab-ci.local.yml`](../../../.config/ci/gitlab-ci.local.yml).

- Local tox compatibility matrix lanes are pinned to:
  [`.config/ci/act.local.matrix.yml`](../../../.config/ci/act.local.matrix.yml) and [`.config/ci/gitlab-ci.local.matrix.yml`](../../../.config/ci/gitlab-ci.local.matrix.yml).

- Optional tmux dashboard (after runtime start) via [`justfile`](../../../justfile):
  `just autonomy-tmux`.

- CI emulator readiness check (after runtime start) via [`justfile`](../../../justfile):
  `just docker-ci-emulators-check`.

- Execute both emulator lanes (after runtime start) via [`justfile`](../../../justfile):
  `just docker-ci-emulators`.

- Execute both tox compatibility matrix lanes (after runtime start) via [`justfile`](../../../justfile):
  `just docker-ci-emulators-matrix`.

Unified governance baseline (explicit service semantics):

- Service metadata + canonical runtime paths are centralized in
  [`scripts/maintenance/autonomy_service_registry.py`](../../../scripts/maintenance/autonomy_service_registry.py) (SSOT registry).

- PID liveness checks are centralized in [`scripts/maintenance/process_lifecycle.py`](../../../scripts/maintenance/process_lifecycle.py) to prevent
  Windows false-positive "alive" detection that can leave stale lock/state.

- [`scripts/maintenance/manage_autonomy_service.py`](../../../scripts/maintenance/manage_autonomy_service.py) writes
  `var/artifacts/autonomy/autonomy_service_report.json` with
  scheduler status, doctor summary, audit snapshot, and service registry projection.

- [`scripts/maintenance/manage_autonomy_runtime.py`](../../../scripts/maintenance/manage_autonomy_runtime.py) writes:

  - `var/artifacts/autonomy/autonomy_runtime_report.json` (selected runtime, fallback reason,
    docker/local snapshots, issues).
  - `var/tools/autonomy/runtime/runtime_state.json` (last action/mode/exit code).

- [`scripts/maintenance/audit_process_lifecycle.py`](../../../scripts/maintenance/audit_process_lifecycle.py)
  with `--strict` is the repository-wide gate for unmanaged high-severity
  detached-background process risks.

- Recommended operator surface:
  [`scripts/maintenance/manage_autonomy_service.py`](../../../scripts/maintenance/manage_autonomy_service.py)
  with `start|stop|status|reap-orphans|doctor|recover`
  (host startup ownership is blocked by Docker FIRST policy).

- Legacy Windows autonomous tasks (`di-effect-autonomous-*`) are not a runtime service. They are
  treated as migration residue only; `doctor` flags them and `recover` attempts disable cleanup.

Windows (Task Scheduler at logon):

- Host startup registration is not canonical runtime.
- Use host controls only for migration cleanup.

Host cleanup commands:

```bash
python -m scripts.maintenance.cleanup_host_runtime_residue --strict
python -m scripts.maintenance.cleanup_host_runtime_residue --apply
```

Operational checks:

- Schedule control report: `var/artifacts/autonomy/temporal_schedules_report.json`
- Temporal runtime fact journal: `var/artifacts/autonomy/temporal_runtime_facts.jsonl`
- Worker heartbeat snapshot: `var/artifacts/autonomy/temporal_worker_heartbeat.json`
- Runtime state: `var/tools/autonomy/runtime/runtime_state.json`

Crash handling policy:

- [`scripts/maintenance/manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py)
  with `apply` is idempotent and reconciles desired schedules.
- [`scripts/maintenance/manage_autonomy_service.py`](../../../scripts/maintenance/manage_autonomy_service.py)
  with `recover` provides deterministic recovery:
  `cleanup host residue -> remove schedules -> apply schedules -> doctor`.
- [`scripts/maintenance/manage_autonomy_runtime.py`](../../../scripts/maintenance/manage_autonomy_runtime.py)
  with `recover` re-establishes runtime service topology and executes doctor.
- [`scripts/maintenance/audit_process_lifecycle.py`](../../../scripts/maintenance/audit_process_lifecycle.py)
  with `--strict` is the governance gate for unmanaged detached-background
  spawns.

Role pipeline details:

- `scout`: `discover_refactor_opportunities` + `build_repo_graph_index` +
  `generate_abstraction_recommendations` + `discover_skill_opportunities`.
- `architect`: inside [`scripts/maintenance/run_single_agent_orchestrator.py`](../../../scripts/maintenance/run_single_agent_orchestrator.py),
  materialize decision specs (`decision_specs.json`; canonical artifact name in
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy_defaults.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy_defaults.py))
  from discovered opportunities.
- `executor`: run [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py).
- `verifier`: run [`scripts/maintenance/run_diff_validation.py`](../../../scripts/maintenance/run_diff_validation.py) then
  [`scripts/run/run_ci_pipeline.py`](../../../scripts/run/run_ci_pipeline.py).
- `governor`: enforce changed-file/line/failure budgets and optional rollback patch apply.
- `curator`: tune/sync skill evolution and run `maintain_autonomy_memory`.

Temporal job business mapping (top-down):

- `single-agent-cycle` (`delivery` lane): converts opportunity artifacts into controlled code change
  attempts and governance closure (`architect -> executor -> verifier -> governor`).
- `opportunity-discovery` (`discovery` lane): continuously updates refactor/skill opportunity supply
  (`scout`) so delivery consumes fresh, structured backlog instead of recomputing inline.
- `learning-tune` (`learning` lane): calibrates opportunity ranking weights for better next-cycle
  prioritization quality.
- `learning-ingest` (`learning` lane): ingests external signals/knowledge into autonomy memory so
  future decisions are not restricted to local repo history only.
- `learning-memory-maintenance` (`learning` lane): performs memory retention/compaction to keep
  retrieval quality stable and bound storage growth.

______________________________________________________________________

## Full Rollout Profiles and SLOs

> **Section Goal**: Define deterministic rollout profiles with explicit latency targets.

Canonical rollout command:

```bash
python -m scripts.maintenance.run_autonomy_full_rollout --profile <smoke|fast|full>
```

Profile semantics:

- `smoke`: minimal convergence gate for unattended quick validation (runtime readiness + policy
  convergence only).
- `fast`: full stage topology with lightweight controls for heavy lanes.
- `full`: strictest lane set for deep convergence and governance closure.

CI emulator mode policy:

- `--ci-emulators-mode both` is allowed only with `--profile full`.
- `smoke` and `fast` always use readiness mode (`check`) for predictable latency.

SLO targets (operator baseline):

| Profile | Target Max Duration | Intended Use                                                      |
| ------- | ------------------- | ----------------------------------------------------------------- |
| `smoke` | \<= 5 minutes       | Pre-flight unattended validation before larger rollout lanes.     |
| `fast`  | \<= 20 minutes      | Daily unattended convergence loops with broad coverage.           |
| `full`  | \<= 60 minutes      | Scheduled strict governance closure or release hardening windows. |

Justfile operator entrypoints:

- `just rollout-autonomy-smoke-script`
- `just rollout-autonomy-fast-script`
- `just rollout-autonomy-full-script profile='full'`

Strict matrix command example:

```bash
python -m scripts.maintenance.run_autonomy_full_rollout --profile full --ci-emulators-mode both
```

______________________________________________________________________

## Execution Protocol

> **Section Goal**: Provide the MECE rules for when to proceed or stop.

Proceed by default when all conditions are true:

- The change is non-destructive (docs, refactors, evidence updates).
- The target scope is unambiguous.
- The change stays within current SSOT/ADR guidance.
- In multi-agent workflows, unexpected changes not attributable to the current agent are
  kept/included when they are in-scope and non-destructive; include untracked files only when
  configured; log the assumption.
- Unattended multi-agent runs include unrelated and untracked changes by default when
  [`.config/tooling/agents/git.toml`](../../../.config/tooling/agents/git.toml) (or a long-lived override passed via `--git-config`, such as
  [`.config/tooling/agents/git.unattended.toml`](../../../.config/tooling/agents/git.unattended.toml)) enables `auto_include_unrelated` and
  `auto_include_untracked` (or `allow_untracked`) with safe `max_files`/`max_lines` limits; do not
  pause for confirmation.
- Assumptions are logged when defaults are applied.

Stop and request confirmation when any condition is true:

- Destructive actions delete or overwrite data outside `var/` or
  [`tools/README.md`](../../../tools/README.md).
- Security-sensitive changes touch secrets, credentials, or auth flows.
- The change alters a public API or architecture contract without ADR alignment.
- Target scope is ambiguous across multiple packages or domains.

______________________________________________________________________

## Creative-Destructive Mode (Opt-in)

> **Section Goal**: Allow destructive, creative refactors while enforcing SSOT convergence and
> evidence discipline.

Required conditions to enter:

- Explicit approval from the requester plus a declared evidence tag.
- A locked scope (paths or packages) declared in the Creative Brief.
- Agreement to run required gates after convergence (policy + tests).

Required artifacts (under `var/evidence/<tag>/`):

- `creative_brief.md`: objective, scope, non-goals, SSOT/ADR references, invariants.
- `responsibility_lattice.md`: module responsibilities and any planned migrations.
- `options/option_<id>.md`: 2-3 divergent Option Cards with trade-offs and rollback notes.
- Scaffold helper: `python -m scripts.maintenance.scaffold_creative_mode --evidence-tag <tag>`.
- Optional template (non-SSOT): `docs/studies/creative_mode_template.md`.

Execution stages:

- Divergent: explore 2-3 alternatives within scope; no SSOT edits yet.
- Convergent: select one option, update SSOT/ADR first when contracts change, then implement.

Default convergence gates (apply unless the brief overrides with explicit rationale):

- SSOT/ADR updates land before code when contracts change.
- Export surface does not grow (`__all__` count stable) unless the brief names a specific gain.
- Module size stays within soft thresholds for its category; otherwise split per guidelines.
- Policy + test gates run and pass after convergence.

Stop conditions (must request confirmation):

- Scope expansion beyond the declared brief.
- Public API/architecture changes without ADR alignment.
- Evidence tag missing or artifacts incomplete.

______________________________________________________________________

## Assumptions and Defaults

> **Section Goal**: Standardize how defaults are recorded.

- Log assumptions in `var/evidence/<tag>/assumptions.json`.
- Use one entry per decision; do not overwrite existing entries.
- Treat `revisit=true` as a required follow-up item.

Schema:

```json
{
  "id": "2026-02-12T16:30:00Z-auto-1",
  "context": "short decision context",
  "decision": "what was chosen",
  "alternatives": ["alternative A", "alternative B"],
  "reason": "why this default was selected",
  "revisit": false
}
```

______________________________________________________________________

## Evidence and Artifacts

> **Section Goal**: Keep evidence placement consistent and DRY.

- Evidence lives under `var/evidence/<tag>/`.
- Summaries belong under `var/artifacts/assumptions/`.
- Do not store raw command logs inside SSOT docs.

______________________________________________________________________

## Runbook Mapping

> **Section Goal**: Link the protocol to canonical commands.

- [RUN-53](runbook-registry.md) (autonomous evolution via
  [`scripts/maintenance/autonomous_evolve.py`](../../../scripts/maintenance/autonomous_evolve.py)):
  [Runbook Registry](runbook-registry.md)
- [RUN-54](runbook-registry.md) (assumption summary via
  [`scripts/maintenance/summarize_assumptions.py`](../../../scripts/maintenance/summarize_assumptions.py)):
  [Runbook Registry](runbook-registry.md)

Default flags:

- [RUN-53](runbook-registry.md): `--profile daily --evidence-tag auto_daily --fail-on-revisit`
- [RUN-54](runbook-registry.md): `--path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit`

______________________________________________________________________

## Session Closure

> **Section Goal**: Ensure autonomous runs conclude with a consistent, actionable summary.

- Every autonomous run ends with a concise summary that includes:

  - Completed work (files touched, runbooks invoked).
  - Key decisions (with evidence references).
  - Assumptions/evidence tag and location (`var/evidence/<tag>/`).
  - Risks/blocks that require confirmation.
  - Next steps (comprehensive, multi-phase roadmap with near-/mid-/long-term items).

- If blocked, summarize progress and ask a minimal question set (1-3 items) with a recommended
  default per question.

______________________________________________________________________

## Review Checklist

> **Section Goal**: Provide a closing checklist for autonomous runs.

- Assumptions logged for all defaults.
- Evidence stored under `var/evidence/<tag>/`.
- SSOT counts updated after SSOT changes ([SSOT-09](runbook-registry.md)).
- `revisit=true` entries reviewed and resolved.
