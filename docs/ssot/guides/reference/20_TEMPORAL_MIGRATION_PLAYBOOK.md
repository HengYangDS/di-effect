# Temporal Migration Playbook

- **Doc ID**: DOC-GUIDE-032
- **Status**: Active
- **Last Updated**: 2026-03-07
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

---

## Purpose

> **Section Goal**: Define when and how autonomy scheduling should migrate from APScheduler to Temporal.

This playbook prevents blind migration by enforcing measurable suitability checks and a staged
cutover path.

---

## Suitability Gate (Go/No-Go)

> **Section Goal**: Make migration decision objective.

Migrate to Temporal only when at least two of the following are true:

- Multi-worker or multi-node scheduling is required for production.
- Durable workflow history and replay are required for incident recovery.
- Native compensation/retry policy orchestration is needed across steps.
- Backfill and long-running flow recovery complexity exceeds current APScheduler operations.

Stay on APScheduler when:

- Runtime remains single-node and failure domains are limited.
- Existing heartbeat/lock/circuit-breaker behavior is stable and meets SLO.
- Team cannot yet absorb Temporal operational overhead.

---

## Prerequisites

> **Section Goal**: Ensure migration readiness before coding.

- Baseline runtime doctor is green for required services:
  `runtime`, `gate-dev`, `gate-ci`, `gate-docs`, `gate-security`.
- Job inventory and ownership are explicit (`single_agent_cycle`, `dirty_poll`, `learning_tune`,
  heartbeat, stop-signal watch).
- Idempotency keys and retry safety are defined for all external side effects.
- Observability baseline exists for duration, failure rate, and queue lag.

Assessment command:

```bash
python -m scripts.maintenance.assess_temporal_migration \
  --doctor-report-path var/artifacts/autonomy/runtime-doctor-all-gates-live.json
```

Auto-signal mode (recommended baseline):

- Reads `var/artifacts/autonomy/scheduler_runs.jsonl`.
- Derives migration signals from failure rate, p95 duration, and failing-job spread.
- Falls back to manual-only mode with `--manual-signals-only`.

---

## Target Architecture

> **Section Goal**: Define the post-migration control-plane.

- Temporal Server + UI as orchestration control-plane.
- Runtime scheduler role replaced by Temporal worker(s) running in Docker services.
- Existing maintenance commands remain operator facade (`manage_autonomy_runtime`), with backend
  engine switch hidden behind the control-plane interface.
- APScheduler retained in compatibility mode until parity is validated.

Shadow stack control:

- Compose stack: `tools/autonomy/docker-compose.temporal-shadow.yml`.
- Lifecycle CLI: `python -m scripts.maintenance.manage_temporal_shadow start|stop|status|doctor|recover`.
- Worker lane: `python -m scripts.maintenance.run_temporal_shadow_worker`
  (`di-effect.shadow.command` queue).
- `doctor` includes recent dispatch/workflow status summary from
  `var/artifacts/autonomy/temporal_shadow_dispatch.jsonl` when
  `--probe-workflow-status` is enabled.
- Convenience commands: `just temporal-shadow-start`, `just temporal-shadow-doctor`.

---

## Migration Phases

> **Section Goal**: Provide a low-risk execution sequence.

Phase T0: Inventory and contract freeze

- Freeze current job contracts, cadence, timeout, retry expectations.
- Add explicit workflow input/output schema and idempotency boundaries.

Phase T1: Shadow execution

- Implement Temporal workflow/activities for one non-critical lane (recommended: `dirty_poll`).
- Run Temporal in shadow mode while APScheduler remains source of truth.
- Compare outputs, latency, and failure signatures.
- Keep T1 shadow lane read-only by default (`--temporal-shadow-read-only`) to avoid duplicate
  side effects while parity data is gathered.
- T1 completion gate:
  - shadow worker `doctor` green (`manage_temporal_shadow doctor --require-running --require-healthy`);
  - shadow submissions recorded in `var/artifacts/autonomy/temporal_shadow_dispatch.jsonl`;
  - no persistent `ExecutionStatus='Running'` leak for `di-effect.shadow.command` test workflows.

Phase T2: Dual-run with read-only APScheduler

- Route selected lane triggers to Temporal primary.
- Keep APScheduler job definitions as disabled fallback.
- Validate incident recovery, replay, and operational runbooks.

Phase T3: Primary cutover

- Promote Temporal for all eligible autonomy lanes.
- Keep APScheduler compatibility fallback for one release window.
- Remove legacy APScheduler ownership only after rollback window expires.

---

## Rollback Strategy

> **Section Goal**: Guarantee reversible cutover.

- Keep APScheduler code path runnable behind feature flag until T3 is proven stable.
- Store migration checkpoints with versioned workflow IDs and cutover timestamps.
- Roll back by re-enabling APScheduler lane schedules and disabling Temporal schedules.
- Require post-rollback doctor + replay sanity checks before closing incident.

---

## Acceptance Criteria

> **Section Goal**: Define exit conditions for migration.

- Functional parity: all migrated lanes produce equivalent outputs.
- Reliability parity: failure rate and recovery time meet or beat APScheduler baseline.
- Operability parity: on-call runbooks validated for replay, cancel, retry, and pause/resume.
- Cost and complexity are acceptable to architecture committee with signed ADR decision.

---

## Modern Tooling Defaults

> **Section Goal**: Prefer mature ecosystem tools over custom scheduler/control reinvention.

For continued rollout, prefer:

- Temporal native retries/timeouts/schedules for workflow orchestration
  (instead of custom retry trees).
- OpenTelemetry + Prometheus + Grafana for runtime/worker latency and failure
  observability.
- Temporal UI / `tctl` as first-line replay-debug surface before custom debug
  scripts.
- Existing Docker compose lifecycle wrappers (`manage_autonomy_runtime`,
  `manage_temporal_shadow`) as control facade,
  with minimal new host-side orchestration code.
