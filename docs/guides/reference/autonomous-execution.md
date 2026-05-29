# Autonomous Execution

- **Status**: Active
- **Last Updated**: 2026-05-28
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define the autonomous execution protocol for agents and document how
> assumptions, evidence, and safety gates are handled.

Autonomous execution is the default operating mode for agents in this repo. It means continuing
without repeated confirmations while recording assumptions and keeping SSOT, evidence, and safety
gates consistent. For system-level governance and rollout sequencing, see
[Repository Governance Operating Model](repo-governance-operating-model.md) and
[Kernel Convergence and Residue Erasure][ref-1]. For Docker FIRST runtime boundary and modernization
sequencing, see
[Docker FIRST Runtime Governance Roadmap](docker-first-runtime-governance-roadmap.md). For Temporal
runtime operating model and recovery guidance, see
[Temporal Migration Playbook](temporal-migration-playbook.md).

---

## Canonical Successors

> **Section Goal**: Set clear boundaries for what this protocol covers.

In scope:

- Agent execution behavior for safe changes.
- Assumption logging and evidence retention.
- Runbook mapping for autonomous workflows.

Out of scope:

- Changes to public APIs without ADR updates.
- Security or destructive operations without explicit approval.

Scheduling note:

- Unattended scheduling is owned by `di-effect repo temporal schedules`, implemented by
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
  ([implementation][ref-2]).
- Host platform startup registration (Windows Task Scheduler / Linux systemd / macOS launchd) is
  forbidden for runtime ownership and treated as residue cleanup only.
- Canonical namespace is `di-effect` (not `default`) with explicit metadata ownership.
- Managed job naming is canonical kebab-case:

  ```text
  single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance
  ```

- Managed workflow naming is per-job (template: `di-effect.{job_name}`) for lane-level isolation and
  observability.
- Trigger semantics are explicit and event-first: use periodic schedules only for `reconcile`,
  `batch`, `maintenance`, or `polling` roles.
- `profile` answers "how wide/deep should this run execute"; `invocation_trigger` answers "why is
  this concrete run happening now". Never use `daily|weekly|full` as a proxy for
  `manual|event|periodic`.
- `di-effect repo autonomy acceptance problem-triggered` is event-only: `code_change`,
  `control_plane_risk`, and `high_risk_or_regression` are response triggers, not periodic jobs.
- `single-agent-cycle` is `hybrid/reconcile`: event-driven delivery remains primary, while the
  schedule exists only to close liveness gaps and sweep missed work.
- `opportunity-discovery` owns scout discovery for refactor/skill opportunities; scheduled
  `single-agent-cycle` reuses artifacts instead of re-running scout discovery.
- `opportunity-discovery` is `hybrid/batch`: it can be triggered by fresh evidence, but the periodic
  lane exists to refresh the backlog from accumulated artifacts.
- When dedicated learning schedules are enabled, scheduled `single-agent-cycle` disables curator
  role to avoid duplication with learning lane jobs.
- Scheduler learning lane includes: `learning-tune` as `periodic/batch`, `learning-ingest` as
  `periodic/polling`, and `learning-memory-maintenance` as `periodic/maintenance`.
- `single-agent-cycle-once` is manual-only and is not schedulable.

---

## Notes

> **Section Goal**: Remove ambiguity by defining strict host/container execution ownership.

Canonical boundary:

- Host local is limited to Git plumbing and Docker launch control: `git add|commit|push`,
  `docker compose up|down|exec`, and editor actions.
- Gate and automation execution runs in Docker gate containers by default, including: `pre-commit`,
  `pre-push`, policy checks, CI pipelines, and test lanes.
- Agent-orchestrated quality gates must target Docker gate services, not host interpreters.

Enforcement path:

- [`.githooks/pre-commit`](../../../.githooks/pre-commit) starts/uses `gate-dev` and runs gate steps
  in container. It retries transient git `index.lock` contention automatically. Interactive commit
  flow skips selected expensive semantic hooks by default; use `DI_EFFECT_HOOKS='commit=full'` to
  restore commit-time enforcement before integration or submit-branch export, or
  `DI_EFFECT_HOOKS='commit=full-root'` to force root-artifact repair and policy. `commit=full-root`
  is also the strongest pre-commit profile, so hook timing budgets fail closed there as part of hook
  policy rather than as a separate operator switch. Long-running commands now stream output
  directly. Heartbeat, timeout, retry windows, semantic routing, and timing-budget thresholds are
  fixed hook policy, not public hook knobs.
- [`.githooks/pre-push`](../../../.githooks/pre-push) starts/uses `gate-dev` and runs fast CI smoke
  in container by default (hosted-template sync + consistency checks). Set
  `DI_EFFECT_HOOKS='push=strict'` to run strict fast CI (hardening + policy + tests) on push. Set
  `DI_EFFECT_HOOKS='push=hardened'` to keep hardening enabled in smoke mode. Use
  `DI_EFFECT_HOOKS='push=strict/branch'` only for branch-publication break-glass while retaining
  strict local proof, and `DI_EFFECT_HOOKS='push=skip'` only when the whole push lane must be
  bypassed. `push=strict` is also the strongest pre-push profile, so hook timing budgets fail closed
  there without a separate timing flag. New-branch pushes derive changed scope from the tracked
  remote default branch merge-base before widening to conservative template checks.
- Pre-push/pre-commit now short-circuit startup when `gate-dev` is already running to reduce
  repeated `docker compose up` overhead.
- `di-effect policy run --mode full` may reuse bounded read-only parallel batches and cache-backed
  safe overrides when the step contract remains repo-wide; tune the worker cap with
  `DI_EFFECT_POLICY_PARALLEL_FULL_WORKERS`.
- Shared command evidence surfaces emit heartbeats through `DI_EFFECT_COMMAND_HEARTBEAT_SECONDS` and
  support opt-in command timeouts through `DI_EFFECT_COMMAND_TIMEOUT_SECONDS`.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py`
  ([implementation][ref-3]) rejects host-local execution unless in hosted CI or break-glass.
- Public `di-effect` quality/test/automation entrypoints are routed to the gate containers by the
  execution boundary contract. `justfile` remains a checked local projection, not the repository
  truth surface.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `execution/boundary.py` ([implementation][ref-4]) is a blocking gate in lint/pre-commit and
  validates hook markers, Docker-routed `just` recipes, CI pipeline boundary markers, and unattended
  git policy settings.
- Execution-boundary policy source is [`.config/tooling/repo/execution_boundary.toml`][ref-5]
  (override via `DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH`).

Manual human window lock:

- Humans can temporarily block unattended commit/push flows by creating
  `var/tools/autonomy/locks/manual-window.lock`.
- While the lock exists, unattended
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent`
  `__main__.py` ([implementation][ref-6]) with `--commit` skips auto-commit.
- Remove the lock after manual operations complete to re-enable unattended commit flow.

Break-glass:

- Set `DI_EFFECT_HOOKS='runtime=host'` for emergency host execution when Docker is unavailable.
- Break-glass is temporary and should be recorded in run evidence/notes when used.

---

## Definitions

> **Section Goal**: Clarify key terms and avoid ambiguity.

- Autonomous execution: continue without repeated confirmation, while logging assumptions and
  evidence.
- Invocation trigger: concrete run cause such as `manual`, `event`, or `periodic`; pair it with an
  `invocation_reason` token instead of inferring cause from profile names.
- Assumption: a default decision made when multiple choices exist.
- Evidence: artifacts and logs stored under `var/evidence/<tag>`.
- Revisit flag: `revisit=true` marks items that require explicit follow-up.
- Creative-Destructive Mode: explicit opt-in path for high-impact refactors with enforced
  convergence to DRY/SOLID/MECE/SSOT.

---

## Long-Running Convergence Protocol

> **Section Goal**: Make repository-wide convergence executable without repeated human prompting or
> fixed batch choreography.

The active directive owns the machine-readable protocol at
`runtime_projection.autonomous_convergence_protocol`. When a user asks an agent to continue a
repository-wide convergence task, the agent runs the protocol as a residual-driven fixpoint
operator:

- Input: strict gate output, largest positive semantic owners, repeated protocol families, existing
  owner boundaries, focused test failures, stale wrappers, and generated inventory drift.
- Priority: choose the largest repeatable residual that has a defensible semantic owner; remove
  nonsemantic wrappers, aliases, suffix helpers, and false owners before creating a new owner.
- Rewrite: collapse same-family production/tests/docs into the owner, keep callsites declarative,
  preserve scanner-specific facts, and delete obsolete surfaces proven unused by gates.
- Hardening: add or extend generic convergence-shape/directive counters for the eliminated
  recurrence; do not harden one batch's phase names as repository law.
- Recursion: run the closure proof, read the residuals as the next candidate source, and repeat
  until the proof passes and no repeatable residual remains.

Continue automatically while strict gates fail, a repeatable protocol family is visible, an owner is
over budget, same-family callsites remain outside the canonical owner, or tests duplicate lifecycle
assertions. Ask only when accepting a direction would overwrite peer/user work outside owned scope,
directions remain mutually exclusive after SSOT and policy evaluation, evidence is insufficient, or
secrets/security authority changes are involved.

---

## Unattended Startup (Docker Canonical)

> **Section Goal**: Provide an executable baseline so the autonomy scheduler survives restarts.

Canonical scheduler command:

```bash
di-effect repo temporal schedules apply \
  --temporal-jobs single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance
```

Policy note:

- Host scheduler apply/create paths are blocked by Docker FIRST policy.
- Retired host scheduler ownership is cleanup-only through centralized residue tooling.
- Scheduler apply is heartbeat-gated by Temporal worker liveness. Runtime scheduler checks
  `AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_PATH` each cycle; stale, missing, or non-running heartbeat
  (`AUTONOMY_TEMPORAL_WORKER_HEARTBEAT_MAX_AGE_SECONDS`) skips apply for that cycle.
- When `AUTONOMY_REMOVE_SCHEDULES_WHEN_WORKER_STALE=true`, stale heartbeat triggers schedule removal
  before the next reconciliation window to prevent timeout storms.
- Temporal worker writes `starting|running|stopped` heartbeat snapshots via
  `di-effect repo temporal worker --heartbeat-path --heartbeat-seconds`.

Unified runtime control-plane (docker-only, required for unattended service mode):

```bash
# Docker auto mode (no local fallback; docker unavailable -> fail)
di-effect repo temporal runtime start
di-effect repo temporal runtime status
di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status
di-effect repo temporal runtime stop
```

Temporal runtime control-plane (required when temporal primary is enabled):

```bash
di-effect repo temporal runtime start
di-effect repo temporal runtime doctor --require-running --require-healthy --probe-workflow-status --max-runtime-fact-rows 100
```

Docker runtime substrate:

- Compose: [`tools/autonomy/docker-compose.autonomy-dev.yml`][ref-7]
- Image: [`tools/autonomy/Dockerfile`](../../../tools/autonomy/Dockerfile)
- Gate service: `gate-dev` (long-lived command runner for hooks, `just`, and agent gates).
- Operator-facing entrypoints should prefer `just` recipes; [`justfile`](../../../justfile) resolves
  Docker gate compose/project defaults from
  `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`
  ([implementation][ref-8]).
- Additional gate services for strict workload partitioning:

  - `gate-ci`: CI lanes, test lanes, matrix/emulator execution.
  - `gate-docs`: docs build/lint lanes and example/doc-platform lanes.
  - `gate-security`: security scans (for example `gitleaks`).

- [`.config/tooling/repo/execution_boundary.toml`][ref-9] defines recipe-to-service mapping;
  boundary checks fail when a recipe runs on a non-canonical gate service.
- OpenSpec is an on-demand CLI/toolchain capability inside gate/runtime images; it is not a
  dedicated always-on Docker service in the autonomy runtime topology.
- Container UX tools include `tmux`, `jq`, `ripgrep`, `fd`, and `yq`.
- CI emulator toolchain in image includes `act`, `gitlab-ci-local`, `actionlint`, and `bun`.
- Type-check toolchain in image includes `mypy` + supplemental `ty` (`ty` lane requires Python 3.8+
  only; repository compatibility remains py312-py314 through matrix and policy gates).
- Compose runtime mounts `/var/run/docker.sock` to support CI emulation from inside container.
- Local emulator defaults are pinned to repo-local files:
  [`.config/ci/emulators/act.yml`](../../../.config/ci/emulators/act.yml) and
  [`.config/ci/emulators/gitlab.yml`](../../../.config/ci/emulators/gitlab.yml).
- Local tox compatibility matrix lanes are pinned to:
  [`.config/ci/emulators/act.matrix.yml`](../../../.config/ci/emulators/act.matrix.yml) and
  [`.config/ci/emulators/gitlab.matrix.yml`][ref-10].
- Optional container shell (after runtime start) via [`justfile`](../../../justfile):
  `autonomy-tmux`, which delegates to Docker Compose runtime exec.
- CI emulator readiness check (after runtime start): `di-effect ci emulation --mode check`.
- Execute both emulator lanes (after runtime start): `di-effect ci emulation --mode both`.
- Execute both tox compatibility matrix lanes (after runtime start):
  `di-effect ci emulation --mode both --act-workflow .config/ci/emulators/act.matrix.yml
  --gitlab-pipeline-file .config/ci/emulators/gitlab.matrix.yml`.

Unified governance baseline (explicit service semantics):

- Service metadata + canonical runtime paths are centralized in
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker` `services.py`
  ([implementation][ref-11]) (SSOT registry).
- PID liveness checks are centralized in
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([implementation][ref-12]) to prevent Windows false-positive "alive" detection that can leave
  stale lock/state.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/container/__main__.py`
  ([implementation][ref-13]) writes `var/artifacts/autonomy/autonomy_service_report.json` with
  scheduler status, doctor summary, audit snapshot, and service registry projection.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([implementation][ref-14]) writes:

  - `var/artifacts/autonomy/autonomy_runtime_report.json` (selected runtime, fallback reason,
    docker/local snapshots, issues).
  - `var/tools/autonomy/runtime/runtime_state.json` (last action/mode/exit code).

- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([implementation][ref-15]) with `--strict` is the repository-wide gate for unmanaged high-severity
  detached-background process risks.
- Recommended operator surfaces: `di-effect repo temporal runtime start|stop|status|doctor|recover`,
  `di-effect repo temporal schedules apply|doctor|remove`, and
  `di-effect repo autonomy lifecycle-audit --strict` (host startup ownership is blocked by Docker
  FIRST policy).
- Retired Windows autonomous tasks (`di-effect-autonomous-*`) are not a runtime service. They are
  treated as migration residue only; `doctor` flags them and `recover` attempts disable cleanup.

Windows (Task Scheduler at logon):

- Host startup registration is not canonical runtime.
- Use host controls only for migration cleanup.

Host cleanup commands:

```bash
di-effect repo autonomy lifecycle-audit --strict
di-effect repo cleanup artifacts --apply
```

Operational checks:

- Schedule control report: `var/artifacts/autonomy/temporal_schedules_report.json`
- Temporal runtime fact journal: `var/artifacts/autonomy/temporal_runtime_facts.jsonl`
- Worker heartbeat snapshot: `var/artifacts/autonomy/temporal_worker_heartbeat.json`
- Runtime state: `var/tools/autonomy/runtime/runtime_state.json`

Crash handling policy:

- `di-effect repo temporal schedules apply`
  `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
  ([implementation][ref-16]) is idempotent and reconciles desired schedules.
- `di-effect repo temporal runtime recover --require-running --require-healthy` provides the
  deterministic runtime recovery evidence path.
- `di-effect repo temporal schedules remove` followed by `di-effect repo temporal schedules apply`
  provides deterministic schedule reconciliation.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([implementation][ref-17]) with `--strict` is the governance gate for unmanaged
  detached-background spawns.

Role pipeline details:

- `scout`: `di-effect repo opportunity refactor-scan` +
  `di-effect repo opportunity refactor-graph-index` +
  `di-effect repo opportunity refactor-recommendations` + `di-effect repo opportunity skill-scan`.
- `architect`: inside
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent`
  `__main__.py` ([implementation][ref-18]), materialize decision specs (`decision_specs.json`;
  canonical artifact name in
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/artifacts/cycle.py`
  ([implementation][ref-19])) from discovered opportunities.
- `executor`: run the `full` stage through
  `di-effect repo autonomy single-agent --stage full --verify-mode fast`.
- `verifier`: run
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/validation` `scope.py`
  ([implementation][ref-20]) then
  `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py`
  ([implementation][ref-21]).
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

Trigger-policy mapping:

- `single-agent-cycle`: `hybrid / reconcile`
- `opportunity-discovery`: `hybrid / batch`
- `learning-tune`: `periodic / batch`
- `learning-ingest`: `periodic / polling`
- `learning-memory-maintenance`: `periodic / maintenance`
- `single-agent-cycle-once`: `manual / none`

---

## Full Rollout Profiles and SLOs

> **Section Goal**: Define deterministic rollout profiles with explicit latency targets.

Canonical rollout command:

```bash
di-effect repo temporal cycle --profile smoke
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
di-effect repo temporal cycle --profile full
```

---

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
  [`.config/tooling/control_plane/git.toml`][ref-22] (or a long-lived override passed via
  `--git-config`, such as [`.config/tooling/control_plane/git.unattended.toml`][ref-23]) enables
  `auto_include_unrelated` and `auto_include_untracked` (or `allow_untracked`) with safe
  `max_files`/`max_lines` limits; do not pause for confirmation.
- Assumptions are logged when defaults are applied.

Stop and request confirmation when any condition is true:

- Destructive actions delete or overwrite data outside `var/` or
  [`tools/README.md`](../../../tools/README.md).
- Security-sensitive changes touch secrets, credentials, or auth flows.
- The change alters a public API or architecture contract without ADR alignment.
- Target scope is ambiguous across multiple packages or domains.

---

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
- Scaffold helper:
  `di-effect repo scaffold module packages/di-effect-tooling/src/di_effect_tooling/example.py`.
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

---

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

---

## Evidence and Artifacts

> **Section Goal**: Keep evidence placement consistent and DRY.

- Evidence lives under `var/evidence/<tag>/`.
- Summaries belong under `var/artifacts/assumptions/`.
- Do not store raw command logs inside SSOT docs.

---

## Runbook Mapping

> **Section Goal**: Link the protocol to canonical commands.

- Single-agent autonomy cycle: `di-effect repo autonomy single-agent` via
  `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent`
  `__main__.py` ([implementation][ref-24]).
- Handoff recovery evidence: `di-effect repo governance report handoff-recovery --check`.

Default flags:

- Single-agent cycle:
  `--profile daily --stage full --invocation-trigger scheduled --invocation-reason auto_daily
  --enable-opportunity-discovery --verify-mode fast`
- Handoff recovery: `--check`

---

## Session Closure

> **Section Goal**: Ensure autonomous runs conclude with a consistent, actionable summary.

- Every autonomous run ends with a concise state-sensitive summary that includes:

  - Completed work (files touched, runbooks invoked).
  - Key decisions (with evidence references).
  - Assumptions/evidence tag and location (`var/evidence/<tag>/`).
  - Risks/blocks that require confirmation.

- Include next steps only when the run remains blocked, has deferred residual work, or needs
  release/operations follow-up. Keep them tied to the remaining scope and proof path; do not add a
  comprehensive roadmap after a proven closeout with no residual blocker.
- If blocked, summarize progress and ask a minimal question set (1-3 items) with a recommended
  default per question.

---

## Review Checklist

> **Section Goal**: Provide a closing checklist for autonomous runs.

- Assumptions logged for all defaults.
- Evidence stored under `var/evidence/<tag>/`.
- SSOT counts updated after SSOT changes ([SSOT-09](runbook-registry.md)).
- `revisit=true` entries reviewed and resolved.

[ref-1]: ../../operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
[ref-10]: ../../../.config/ci/emulators/gitlab.matrix.yml
[ref-11]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/services.py
[ref-12]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-13]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/container/__main__.py
[ref-14]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-15]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-16]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-17]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-18]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[ref-19]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/artifacts/cycle.py
[ref-2]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-20]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/validation/scope.py
[ref-21]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
[ref-22]: ../../../.config/tooling/control_plane/git.toml
[ref-23]: ../../../.config/tooling/control_plane/git.unattended.toml
[ref-24]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[ref-3]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
[ref-4]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py
[ref-5]: ../../../.config/tooling/repo/execution_boundary.toml
[ref-6]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[ref-7]: ../../../tools/autonomy/docker-compose.autonomy-dev.yml
[ref-8]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py
[ref-9]: ../../../.config/tooling/repo/execution_boundary.toml
