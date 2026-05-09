# Docker FIRST Runtime Governance Roadmap

- **Doc ID**: DOC-GUIDE-031
- **Status**: Active
- **Last Updated**: 2026-04-23
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define a complete, executable governance plan for Docker FIRST runtime.

This document sets the canonical execution boundary, service responsibilities, scheduler strategy,
performance plan, and migration criteria for autonomy runtime and gate services.

---

## Current Baseline (2026-03-07)

> **Section Goal**: Freeze an auditable baseline before further optimization.

Runtime governance baseline:

- Required services: `runtime`, `gate-dev`, `gate-ci`, `gate-docs`, `gate-security`.
- `di-effect repo temporal runtime doctor --require-running --require-healthy` enforces Temporal
  runtime readiness evidence.
- `start/recover/doctor` operate through the registered Temporal runtime command surface.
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
- PID 7: `di-effect repo temporal schedules apply ...` (reconcile loop).
- Active child lane example (explicit maintenance commit path):

  - `di-effect repo autonomy single-agent --profile daily --commit ...`
  - policy/check runners spawned by single-agent lanes (for example
    [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][ref-1] via
    `di-effect policy run --mode fast --governance-facts-manifest <manifest>`).

- Temporal worker inventory (container):

  - PID 1: container init + worker entrypoint.
  - PID 7: `di-effect repo temporal worker --address temporal:7233 ...`.

Scheduler jobs (current):

- `single-agent-cycle`
- `opportunity-discovery`
- `learning-tune`
- `learning-ingest`
- `learning-memory-maintenance`
- Managed Temporal schedule scope:

  ```text
  single-agent-cycle,opportunity-discovery,learning-tune,learning-ingest,learning-memory-maintenance
  ```

- Responsibility split: `single-agent-cycle` executes architect/executor/verifier/governor lanes in
  scheduled mode, while `opportunity-discovery` runs scout discovery lanes (refactor + skill
  opportunities).
- Temporal runtime fact evidence path: `var/artifacts/autonomy/temporal_runtime_facts.jsonl`.

---

## Docker FIRST Boundary

> **Section Goal**: Remove ambiguity on what must run inside containers.

Must run in containers:

- Quality gates: lint, type checks, policy checks, pre-commit/pre-push gate workloads.
- CI emulation and matrix lanes.
- Docs/example lanes and security scan lanes.
- Autonomy runtime scheduler and unattended governance loops.
- Repo-owned local persistence services required by canonical runtime stacks (for example PostgreSQL
  backing Temporal or future Chronicle persistence).

Must run on host:

- Docker daemon lifecycle and `docker compose` control-plane invocation.
- IDE/editor UX and Git plumbing.
- Host residue cleanup and migration-only startup task cleanup.

Must not run on host (except break-glass):

- `di_effect_tooling.repo.ci.pipeline.control` and all gate recipes that are marked Docker-required.
- Long-running autonomy scheduler as a host-local canonical runtime.
- Host-native local PostgreSQL or similar repo-owned persistence service when that service is part
  of the canonical runtime path.

Policy SSOT:

- [`.config/tooling/repo/execution_boundary.toml`][ref-2].
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `execution/boundary.py` ([source][ref-3]).

---

## Service Topology and Responsibility

> **Section Goal**: Define strict service ownership to reduce overlap and drift.

Service ownership:

- `runtime`: Temporal schedule reconcile loop, doctor/recover control, schedule report outputs.
- `gate-dev`: default developer gates and policy/lint helpers.
- `gate-ci`: CI, tests, matrix, emulator lanes.
- `gate-docs`: docs and examples lanes.
- `gate-security`: security scanners and related checks.

Operational rule:

- `di-effect repo temporal runtime` is the registered lifecycle surface for runtime readiness.
- Any required service unhealthy state is a runtime doctor failure.

---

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

---

## Performance and Reliability Plan

> **Section Goal**: Provide stage-based optimization with measurable acceptance criteria.

Stage `runtime_hardening` (1-2 weeks)

- Add gate service healthchecks (not only runtime healthcheck).
- Add startup grace tuning and bounded wait strategy for cold start.
- Set explicit CPU/memory reservations and limits per service.
- Acceptance: all required services healthy within target startup window; no transient recover
  flake.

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
- Use
  `di-effect repo temporal runtime doctor --require-running --require-healthy
  --probe-workflow-status`
  as the go/no-go guardrail.
- Decide keep-and-harden vs migrate with ADR.
- Acceptance: architecture decision with rollback and data migration plan.

---

## Rollback and Safety

> **Section Goal**: Guarantee reversible changes during modernization.

Rollback controls:

- Preserve `di-effect repo temporal runtime recover` as the canonical one-command recovery path.
- Use release-level rollback only (compose/image/env version rollback).
- Do not re-enable host scheduler ownership or dual-engine runtime fallback during incident
  handling.

Safety gates:

- `di-effect repo temporal runtime doctor --require-running --require-healthy
  --probe-workflow-status`.
- `di-effect repo check boundaries execution` in lint and pre-commit lanes.

---

## Next 30/60/90 Days

> **Section Goal**: Convert strategy into concrete delivery cadence.

30 days:

- Complete `runtime_hardening` and part of `observability_visibility`.
- Publish service SLO draft and dashboard baseline.

60 days:

- Complete `observability_visibility` and `throughput_isolation` control/execution decoupling pilot.
- Stabilize resource isolation and concurrency policy.

90 days:

- Complete `orchestrator_modernization_decision` PoC and ADR decision.
- Lock long-term scheduler architecture and migration timeline.

[ref-1]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[ref-2]: ../../../.config/tooling/repo/execution_boundary.toml
[ref-3]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py
