# Runtime Readiness Specification

---

## Purpose

Runtime readiness, Docker-first assumptions, and doctor or probe controls.

---

## Requirements

### Requirement: Docker-First Runtime

All agent tools and services MUST be runnable via Docker Compose
without requiring local installation of tool-specific runtimes.

#### Scenario: Agentic toolchain startup

- GIVEN a clean Docker environment
- WHEN `docker compose -f tools/agentic/docker-compose.agentic-tools.yml up` runs
- THEN all defined services start successfully

### Requirement: Temporal Runtime Doctor Poller Readiness Controls

Temporal runtime doctor MUST allow callers to set Temporal address and task-queue probe inputs together with minimum workflow and activity poller thresholds before reporting readiness.

#### Scenario: Explicit task-queue threshold is enforced

- GIVEN a runtime doctor invocation with an explicit Temporal address, task queue, and minimum poller thresholds
- WHEN observed workflow or activity poller counts fall below those thresholds
- THEN the doctor path MUST report the runtime as not ready
- AND the failure output MUST identify the threshold-driven poller shortfall

#### Scenario: Default invocation preserves current behavior

- GIVEN a runtime doctor invocation that does not pass the new probe controls
- WHEN the doctor path runs against a healthy deployment
- THEN readiness MUST continue to use the default probe behavior
- AND existing callers remain backward-compatible
