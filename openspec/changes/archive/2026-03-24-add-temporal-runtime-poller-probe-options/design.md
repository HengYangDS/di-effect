# Design: Add temporal runtime poller probe options

---

## Context

Temporal runtime doctor currently relies on implicit probe defaults. That makes it difficult for operators to assert task-queue readiness and minimum workflow or activity poller counts before declaring a runtime healthy.

---

## Goals / Non-Goals

**Goals:**

- Expose Temporal address and task-queue probe controls without breaking current callers.
- Allow runtime doctor to enforce minimum workflow and activity poller thresholds.
- Keep the probe contract testable from the existing doctor-path suite.

**Non-Goals:**

- Redesign schedule semantics.
- Change Docker compose topology or service discovery.
- Introduce a new Temporal health-check subsystem.

---

## Decisions

- Add additive CLI flags in `manage_temporal_runtime.py` so callers can opt into explicit probe inputs while default behavior stays backward-compatible.
- Evaluate workflow and activity poller counts inside the existing doctor execution path so readiness remains a single, authoritative decision.
- Thread the new probe options through the runtime execution arguments instead of inventing a parallel configuration channel.

---

## Risks / Trade-offs

- [Risk] More CLI flags can drift from runtime defaults. -> Mitigation: keep the defaults in one execution-argument path and cover them with doctor-path tests.
- [Risk] Overly strict thresholds can block healthy but lightly loaded deployments. -> Mitigation: keep conservative defaults and let operators raise thresholds explicitly.

---

## Migration Plan

1. Add the new probe and threshold options to the runtime CLI.
1. Wire the options into doctor execution and readiness evaluation.
1. Extend Temporal runtime tests to cover explicit threshold failures and unchanged default behavior.
