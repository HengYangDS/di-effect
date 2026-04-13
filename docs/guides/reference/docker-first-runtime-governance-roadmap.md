# Docker FIRST Runtime Governance Roadmap

- **Doc ID**: DOC-GUIDE-031
- **Status**: Active
- **Last Updated**: 2026-03-07
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define a complete, executable governance plan for Docker FIRST runtime.

This document sets the canonical execution boundary, service responsibilities, scheduler strategy,
performance plan, and migration criteria for autonomy runtime and gate services.

______________________________________________________________________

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
- `var/artifacts/autonomy/temporal_schedules_report.json`.
- `var/artifacts/autonomy/temporal_runtime_report.json`.
- `var/artifacts/autonomy/temporal_runtime_facts.jsonl`.

Operator shortcuts:

- `just autonomy-up-all` (start + doctor for all required services).
- `just temporal-assess` (Temporal readiness posture assessment).
- `just temporal-start` / `just temporal-doctor` (Temporal stack lifecycle).

Runtime process inventory (container):

- PID 1: container init + autonomy entrypoint.

- PID 7: `python -m scripts.maintenance.manage_temporal_schedules apply ...` (reconcile loop).

- Active child lane example (explicit maintenance commit path):

  - `python -m scripts.maintenance.autonomous_evolve --profile daily --commit ...`
  - policy/check runners spawned by evolve lanes (for example
    [`scripts/run/run_policy.py`](../../../scripts/run/run_policy.py) with `--fast`).

- Temporal worker inventory (container):

  - PID 1: container init + worker entrypoint.
  - PID 7: `python -m scripts.maintenance.run_temporal_worker --address temporal:7233 ...`.

Scheduler jobs (current):

- `single-agent-cycle`
- `opportunity-discovery`
- `learning-tune`
- `learning-ingest`
- `learning-memory-maintenance`
- Managed Temporal schedule scope:
  `single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance`.
- Responsibility split:
  `single-agent-cycle` executes architect/executor/verifier/governor lanes in scheduled mode,
  while `opportunity-discovery` runs scout discovery lanes (refactor + skill opportunities).
- Temporal runtime fact evidence path:
  `var/artifacts/autonomy/temporal_runtime_facts.jsonl`.

______________________________________________________________________

## Docker FIRST Boundary

> **Section Goal**: Remove ambiguity on what must run inside containers.

Must run in containers:

- Quality gates: lint, type checks, policy checks, pre-commit/pre-push gate workloads.
- CI emulation and matrix lanes.
- Docs/example lanes and security scan lanes.
- Autonomy runtime scheduler and unattended governance loops.
- Repo-owned local persistence services required by canonical runtime stacks (for example
  PostgreSQL backing Temporal or future Chronicle persistence).

Must run on host:

- Docker daemon lifecycle and `docker compose` control-plane invocation.
- IDE/editor UX and Git plumbing.
- Host residue cleanup and migration-only startup task cleanup.

Must not run on host (except break-glass):

- `scripts.run.run_ci_pipeline` and all gate recipes that are marked Docker-required.
- Long-running autonomy scheduler as a host-local canonical runtime.
- Host-native local PostgreSQL or similar repo-owned persistence service when that service is part
  of the canonical runtime path.

Policy SSOT:

- [`.config/tooling/repo/execution_boundary.toml`](../../../.config/tooling/repo/execution_boundary.toml).
- [`scripts/checks/check_execution_boundary.py`](../../../scripts/checks/check_execution_boundary.py).

______________________________________________________________________

## Service Topology and Responsibility

> **Section Goal**: Define strict service ownership to reduce overlap and drift.

Service ownership:

- `runtime`: Temporal schedule reconcile loop, doctor/recover control, schedule report outputs.
- `gate-dev`: default developer gates and policy/lint helpers.
- `gate-ci`: CI, tests, matrix, emulator lanes.
- `gate-docs`: docs and examples lanes.
- `gate-security`: security scanners and related checks.

Operational rule:

- `manage_autonomy_runtime` treats these services as one governance unit.
- Any required service unhealthy state is a runtime doctor failure.

______________________________________________________________________

## Scheduler Strategy Decision

> **Section Goal**: Set a clear single scheduler ownership model.

Current decision:

- `Temporal` is the primary execution engine for unattended autonomy lanes.
- Host scheduler registration (`Task Scheduler/systemd/launchd`) is forbidden for runtime ownership.
- No parallel scheduler engine is allowed in runtime steady state.

Authoritative policy:

- Host cron / Windows Task Scheduler:

  - Allowed only for residue cleanup checks/removal.
  - Any new host scheduler apply/create path is blocked by policy.

- Runtime container loop:

  - Owns lifecycle and health control.
  - Must not establish host startup persistence.

- Temporal:

  - Owns lane command execution, retries, and workflow status lifecycle.
  - Doctor gates enforce workflow-running and submission-failure thresholds.

______________________________________________________________________

## Performance and Reliability Plan

> **Section Goal**: Provide stage-based optimization with measurable acceptance criteria.

Stage `runtime_hardening` (1-2 weeks)

- Add gate service healthchecks (not only runtime healthcheck).
- Add startup grace tuning and bounded wait strategy for cold start.
- Set explicit CPU/memory reservations and limits per service.
- Acceptance: all required services healthy within target startup window; no transient recover flake.

Stage `observability_visibility` (2-4 weeks)

- Expose job-level metrics: duration, success rate, failure rate, queue delay.
- Add container resource dashboards and alert thresholds.
- Split runtime and gate image layers for faster rebuilds and lower pull cost.
- Acceptance: p95 job duration and failure budget visible in dashboards.

Stage `throughput_isolation` (1-2 months)

- Decouple scheduler control-plane from heavy execution lanes.
- Move expensive jobs to dedicated worker services/queues.
- Introduce backpressure policy and concurrency controls by lane.
- Acceptance: scheduler loop remains responsive under peak gate load.

Stage `orchestrator_modernization_decision` (2-3 months)

- Run Temporal/Argo proof-of-concept on representative autonomy jobs.
- Compare recovery semantics, operability, cost, and migration complexity.
- Use `python -m scripts.maintenance.assess_temporal_migration` as go/no-go guardrail.
- Decide keep-and-harden vs migrate with ADR.
- Acceptance: architecture decision with rollback and data migration plan.

______________________________________________________________________

## Rollback and Safety

> **Section Goal**: Guarantee reversible changes during modernization.

Rollback controls:

- Preserve `manage_autonomy_runtime recover` as canonical one-command recovery path.
- Use release-level rollback only (compose/image/env version rollback).
- Do not re-enable host scheduler ownership or dual-engine runtime fallback during incident handling.

Safety gates:

- `manage_autonomy_runtime doctor --require-running --require-healthy --require-orphan-free --require-ci-emulation`.
- `scripts.checks.check_execution_boundary` in lint and pre-commit lanes.

______________________________________________________________________

## Next 30/60/90 Days

> **Section Goal**: Convert strategy into concrete delivery cadence.

30 days:

- Complete `runtime_hardening` and part of `observability_visibility`.
- Publish service SLO draft and dashboard baseline.

60 days:

- Complete `observability_visibility` and `throughput_isolation` control/execution decoupling
  pilot.
- Stabilize resource isolation and concurrency policy.

90 days:

- Complete `orchestrator_modernization_decision` PoC and ADR decision.
- Lock long-term scheduler architecture and migration timeline.
