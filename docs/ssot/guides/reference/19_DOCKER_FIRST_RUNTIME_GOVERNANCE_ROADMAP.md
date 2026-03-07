# Docker FIRST Runtime Governance Roadmap

- **Doc ID**: DOC-GUIDE-031
- **Status**: Active
- **Last Updated**: 2026-03-07
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

---

## Purpose

> **Section Goal**: Define a complete, executable governance plan for Docker FIRST runtime.

This document sets the canonical execution boundary, service responsibilities, scheduler strategy,
performance plan, and migration criteria for autonomy runtime and gate services.

---

## Current Baseline (2026-03-07)

> **Section Goal**: Freeze an auditable baseline before further optimization.

Runtime governance baseline:

- Required services: `runtime`, `gate-dev`, `gate-ci`, `gate-docs`, `gate-security`.
- `manage_autonomy_runtime doctor` enforces required-service running and healthy checks.
- `start/restart/recover` bring up all required services, not only a single gate.
- Runtime recover waits for `runtime` exec-ready state before inner doctor.

Live evidence snapshot:

- `var/artifacts/autonomy/runtime-status-all-gates-live.json`.
- `var/artifacts/autonomy/runtime-doctor-all-gates-live.json`.
- `var/artifacts/autonomy/scheduler_state.json`.
- `var/artifacts/autonomy/heartbeat.json`.

Operator shortcuts:

- `just autonomy-up-all` (start + doctor for all required services).
- `just temporal-assess` (auto-signal migration assessment).
- `just temporal-shadow-start` / `just temporal-shadow-doctor` (T1 shadow stack lifecycle).

Runtime process inventory (container):

- PID 1: container init + autonomy entrypoint.
- PID 7: `python -m scripts.maintenance.run_local_scheduler ...`.
- Active child lane example (live):
  - `python -m scripts.maintenance.run_autonomous_if_dirty --once --profile daily --continue-on-failure`
  - `python -m scripts.maintenance.autonomous_evolve --profile daily --commit ...`
  - policy/check runners spawned by evolve lanes (for example `scripts/run/run_policy.py --fast`).
- Temporal shadow worker inventory (container):
  - PID 1: container init + worker entrypoint.
  - PID 7: `python -m scripts.maintenance.run_temporal_shadow_worker --address temporal:7233 ...`.

Scheduler jobs (current):

- `heartbeat`
- `stop_signal_watch`
- `single_agent_cycle`
- `dirty_poll`
- `learning_tune`
- Temporal shadow dispatch lane (default scoped to `dirty_poll,learning_tune`) writes
  `var/artifacts/autonomy/temporal_shadow_dispatch.jsonl`.
- Shadow dispatch defaults to read-only rewrite for known mutating lanes to prevent duplicate
  side effects during T1.
- Default shadow lane scope: `dirty_poll, learning_tune` (with read-only rewrite enabled).

---

## Docker FIRST Boundary

> **Section Goal**: Remove ambiguity on what must run inside containers.

Must run in containers:

- Quality gates: lint, type checks, policy checks, pre-commit/pre-push gate workloads.
- CI emulation and matrix lanes.
- Docs/example lanes and security scan lanes.
- Autonomy runtime scheduler and unattended governance loops.

Must run on host:

- Docker daemon lifecycle and `docker compose` control-plane invocation.
- IDE/editor UX and Git plumbing.
- Host residue cleanup and migration-only startup task cleanup.

Must not run on host (except break-glass):

- `scripts.run.run_ci_pipeline` and all gate recipes that are marked Docker-required.
- Long-running autonomy scheduler as a host-local canonical runtime.

Policy SSOT:

- `.config/tooling/repo/execution_boundary.toml`.
- `scripts/checks/check_execution_boundary.py`.

---

## Service Topology and Responsibility

> **Section Goal**: Define strict service ownership to reduce overlap and drift.

Service ownership:

- `runtime`: autonomy scheduler, doctor/recover control, heartbeat/state outputs.
- `gate-dev`: default developer gates and policy/lint helpers.
- `gate-ci`: CI, tests, matrix, emulator lanes.
- `gate-docs`: docs and examples lanes.
- `gate-security`: security scanners and related checks.

Operational rule:

- `manage_autonomy_runtime` treats these services as one governance unit.
- Any required service unhealthy state is a runtime doctor failure.

---

## Scheduler Strategy Decision

> **Section Goal**: Set a clear default and migration trigger.

Current decision:

- Keep `APScheduler` as the primary scheduler inside `runtime` container.
- Keep host `Task Scheduler/systemd/launchd` as migration-only helpers.

Why:

- Current implementation already has persistent jobstore, heartbeat, lock reaping,
  stop-signal control, and health circuit-breaker behavior.
- This minimizes migration risk while preserving Docker FIRST determinism.

Upgrade trigger (when to move beyond APScheduler):

- Need multi-node active-active scheduling.
- Need durable workflow history and replay across workers.
- Need strict distributed retry/compensation semantics.

Preferred migration target:

- `Temporal` first for high-reliability workflow orchestration.
- `Argo CronWorkflow` as K8s-native option when runtime fully shifts to Kubernetes.
- Detailed migration gate and phases: `20_TEMPORAL_MIGRATION_PLAYBOOK.md`.

Decision matrix (authoritative):

- Host cron / Windows Task Scheduler:
  - Use only for bootstrap/recovery triggers and host-control-plane tasks.
  - Do not use as the primary autonomy scheduler under Docker FIRST.
- Long-running service loop (container entrypoint):
  - Use for runtime service lifecycle and health-controlled background loop ownership.
  - Keep as container process model, not host daemon model.
- APScheduler in runtime container:
  - Keep for single-node deterministic cadence with low migration overhead.
  - Required: persistent jobstore + circuit-breaker + heartbeat + lock governance.
- Temporal:
  - Use for multi-worker durable orchestration, replay, compensation, and distributed retries.
  - Adopt lane-by-lane via shadow/dual-run before primary cutover.

---

## Performance and Reliability Plan

> **Section Goal**: Provide staged optimization with measurable acceptance criteria.

Phase P0 (1-2 weeks): Runtime hardening

- Add gate service healthchecks (not only runtime healthcheck).
- Add startup grace tuning and bounded wait strategy for cold start.
- Set explicit CPU/memory reservations and limits per service.
- Acceptance: all required services healthy within target startup window; no transient recover flake.

Phase P1 (2-4 weeks): Observability and bottleneck visibility

- Expose job-level metrics: duration, success rate, failure rate, queue delay.
- Add container resource dashboards and alert thresholds.
- Split runtime and gate image layers for faster rebuilds and lower pull cost.
- Acceptance: p95 job duration and failure budget visible in dashboards.

Phase P2 (1-2 months): Throughput and isolation

- Decouple scheduler control-plane from heavy execution lanes.
- Move expensive jobs to dedicated worker services/queues.
- Introduce backpressure policy and concurrency controls by lane.
- Acceptance: scheduler loop remains responsive under peak gate load.

Phase P3 (2-3 months): Orchestrator modernization decision

- Run Temporal/Argo proof-of-concept on representative autonomy jobs.
- Compare recovery semantics, operability, cost, and migration complexity.
- Use `python -m scripts.maintenance.assess_temporal_migration` as go/no-go guardrail.
- Decide keep-and-harden vs migrate with ADR.
- Acceptance: architecture decision with rollback and data migration plan.

---

## Rollback and Safety

> **Section Goal**: Guarantee reversible changes during modernization.

Rollback controls:

- Preserve `manage_autonomy_runtime recover` as canonical one-command recovery path.
- Keep compatibility mode for APScheduler until new orchestrator reaches parity.
- Require side-by-side canary run before switching primary scheduler.

Safety gates:

- `manage_autonomy_runtime doctor --require-running --require-healthy --require-orphan-free --require-ci-emulation`.
- `scripts.checks.check_execution_boundary` in lint and pre-commit lanes.

---

## Next 30/60/90 Days

> **Section Goal**: Convert strategy into concrete delivery cadence.

30 days:

- Complete P0 and part of P1.
- Publish service SLO draft and dashboard baseline.

60 days:

- Complete P1 and P2 control/execution decoupling pilot.
- Stabilize resource isolation and concurrency policy.

90 days:

- Complete P3 PoC and ADR decision.
- Lock long-term scheduler architecture and migration timeline.
