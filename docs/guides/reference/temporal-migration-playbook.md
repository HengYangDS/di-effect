# Temporal Runtime Playbook

- **Doc ID**: DOC-GUIDE-032
- **Status**: Active
- **Last Updated**: 2026-03-07
- **Owner**: Architecture Committee
- **Reference map**: [Reference Guides Index](README.md)

**Back**: [Guides - Reference](README.md)

## Purpose

> **Section Goal**: Define the canonical Temporal-first operating model for autonomy scheduling.

This playbook defines how runtime scheduling, worker execution, recovery, and scaling operate after
cutover to Temporal as the single scheduler ownership path.

______________________________________________________________________

## Canonical Runtime Model

> **Section Goal**: Remove ambiguity about the only supported scheduling architecture.

- Scheduling ownership:
  [`scripts/maintenance/manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py).
- Runtime ownership: Docker compose services indexed in
  [`tools/autonomy/README.md`](../../../tools/autonomy/README.md) (`runtime`, gate services,
  Temporal stack).
- Local persistence ownership: repo-owned PostgreSQL for the Temporal stack runs in Docker and
  persists under `var/tools/autonomy/`; host-native local PostgreSQL is non-canonical residue.
- Namespace ownership: canonical namespace is `di-effect` with explicit retention/owner metadata.
- Worker ownership:
  [`scripts/maintenance/run_temporal_worker.py`](../../../scripts/maintenance/run_temporal_worker.py)
  consuming per-job workflows:
  `di-effect.single-agent-cycle`, `di-effect.opportunity-discovery`,
  `di-effect.learning-tune`, `di-effect.learning-ingest`,
  `di-effect.learning-memory-maintenance` (plus backward-compatible `di-effect.command`).
- Host startup tasks, host schedulers, and local daemon loops are non-canonical and treated as
  residue only.

Kernel note:

- Temporal is the durable transition executor.
- Git, OpenSpec, and GitLab remain outside the runtime substrate.
- JSONL reports remain projections of runtime state, not the truth center.

______________________________________________________________________

## Required Services

> **Section Goal**: Define minimum live topology for healthy operation.

Autonomy runtime stack:

- `runtime`
- `gate-dev`
- `gate-ci`
- `gate-docs`
- `gate-security`

Temporal stack:

- `temporal-postgres`
- `temporal`
- `temporal-ui`
- `temporal-worker`

Persistence path:

- `var/tools/autonomy/temporal-postgres/` for repo-owned local PostgreSQL state

______________________________________________________________________

## Control Commands

> **Section Goal**: Provide operator-safe, deterministic command surface.

Control implementations:
[`manage_autonomy_runtime.py`](../../../scripts/maintenance/manage_autonomy_runtime.py),
[`manage_temporal_runtime.py`](../../../scripts/maintenance/manage_temporal_runtime.py),
[`manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py), and
[`cleanup_host_runtime_residue.py`](../../../scripts/maintenance/cleanup_host_runtime_residue.py)

Runtime lifecycle:

```bash
python -m scripts.maintenance.manage_autonomy_runtime start --runtime auto
python -m scripts.maintenance.manage_autonomy_runtime doctor --runtime auto --require-running --require-healthy --require-orphan-free --require-ci-emulation
python -m scripts.maintenance.manage_autonomy_runtime recover --runtime auto --require-running --require-healthy --require-orphan-free
python -m scripts.maintenance.manage_autonomy_runtime stop --runtime auto
```

Temporal lifecycle:

```bash
python -m scripts.maintenance.manage_temporal_runtime start
python -m scripts.maintenance.manage_temporal_runtime doctor --require-running --require-healthy --probe-workflow-status --max-timed-out-workflows 0
python -m scripts.maintenance.manage_temporal_runtime recover --require-running --require-healthy
python -m scripts.maintenance.manage_temporal_runtime stop
```

Temporal schedules:

```bash
python -m scripts.maintenance.manage_temporal_schedules apply
python -m scripts.maintenance.manage_temporal_schedules doctor --require-present --require-active
python -m scripts.maintenance.manage_temporal_schedules remove
```

Host residue cleanup (non-runtime ownership):

```bash
python -m scripts.maintenance.cleanup_host_runtime_residue --strict
python -m scripts.maintenance.cleanup_host_runtime_residue --apply
```

______________________________________________________________________

## Recovery Protocol

> **Section Goal**: Standardize incident response and avoid ad-hoc rollback logic.

1. Run `manage_autonomy_runtime doctor`.
1. If host residue is reported, run `cleanup_host_runtime_residue --apply`.
1. Run `manage_temporal_schedules doctor`; if not healthy, run `manage_temporal_schedules apply`.
1. Run `manage_temporal_runtime doctor --probe-workflow-status`.
1. If still unhealthy, run `manage_autonomy_runtime recover` and re-run doctor.

______________________________________________________________________

## Observability Baseline

> **Section Goal**: Define required evidence outputs for unattended governance.

- `var/artifacts/autonomy/autonomy_runtime_report.json`
- `var/artifacts/autonomy/temporal_runtime_report.json`
- `var/artifacts/autonomy/temporal_schedules_report.json`
- `var/artifacts/autonomy/temporal_runtime_facts.jsonl`
- `var/tools/autonomy/runtime/runtime_state.json`

Use these artifacts as the primary source for runtime health, schedule status, and workflow state.

They are operator projections. They do not replace canonical runtime state or Chronicle.

______________________________________________________________________

## Scaling and Performance

> **Section Goal**: Define practical scale-up knobs before code-level optimization.

Primary scaling knobs:

- Increase worker replica count (`temporal-worker`) for queue throughput.
- Separate heavy lanes into dedicated task queues when contention appears.
- Tune schedule intervals per lane (`single-agent-cycle`, `opportunity-discovery`, `learning-*`)
  rather than adding host timers.
- Enforce failure-rate and running-workflow thresholds via `manage_temporal_runtime doctor`.

Preferred modernization path:

- Keep orchestration in Temporal schedules/workflows.
- Keep execution boundary in Docker gate/runtime services.
- Prefer mature observability stack (OpenTelemetry + Prometheus + Grafana) over ad-hoc probes.

______________________________________________________________________

## Governance Rule

> **Section Goal**: Capture hard constraints for future changes.

- Any new unattended scheduling requirement must be implemented as Temporal schedule/workflow.
- Host cron/Task Scheduler/systemd/launchd ownership must not be introduced.
- Repo-owned local PostgreSQL required by canonical runtime stacks must run in Docker; host-native
  local database setup is not an acceptable canonical path.
- New control scripts must integrate with existing runtime control-plane
  ([`manage_autonomy_runtime.py`](../../../scripts/maintenance/manage_autonomy_runtime.py),
  [`manage_temporal_runtime.py`](../../../scripts/maintenance/manage_temporal_runtime.py),
  [`manage_temporal_schedules.py`](../../../scripts/maintenance/manage_temporal_schedules.py))
  rather than creating parallel schedulers.
