# Agentic Specification

---

## Purpose

Operating model for human + multi-agent collaboration: control plane contracts,
provider boundaries, work-tracking, and Docker-first runtime.

---

## Requirements

### Requirement: Single-Master Provider

The work-tracking control plane MUST enforce exactly one master provider at any time.

#### Scenario: Master provider mismatch

- GIVEN the control plane lock specifies `youtrack` as master
- WHEN a runtime check detects `gitlab` is configured as default
- THEN the check MUST fail with a provider mismatch error

#### Scenario: Consistent master

- GIVEN both default and master provider are `youtrack`
- WHEN the control plane lock check runs
- THEN the check passes with no issues

### Requirement: Provider Boundary Isolation

Each work-tracking provider adapter MUST implement the `ControlPlanePort` interface
without leaking provider-specific types across the boundary.

#### Scenario: Provider-specific type leak

- GIVEN a provider adapter returning a provider-specific object
- WHEN the boundary check inspects return types
- THEN a violation is reported

### Requirement: Docker-First Runtime

All agent tools and services MUST be runnable via Docker Compose
without requiring local installation of tool-specific runtimes.

#### Scenario: Agentic toolchain startup

- GIVEN a clean Docker environment
- WHEN `docker compose -f tools/agentic/docker-compose.agentic-tools.yml up` runs
- THEN all defined services start successfully

### Requirement: MCP Bridge Contract

MCP tool servers MUST act as thin CLI bridges, delegating to external tools
without reimplementing tool semantics.

#### Scenario: OpenSpec CLI bridge

- GIVEN the `openspec` CLI is available on PATH
- WHEN an MCP client calls `openspec` with arguments `["list"]`
- THEN the bridge executes `openspec list` and returns stdout/stderr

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

### Requirement: Temporal Schedule Catchup Window Zero Disables Backfill

Temporal schedule maintenance MUST treat non-positive catchup-window values as an explicit request to disable backfill.

#### Scenario: Zero catchup window disables backfill

- GIVEN a schedule configuration with `catchup_window_seconds=0`
- WHEN `manage_temporal_schedules.py` resolves the catchup window
- THEN it MUST map the value to disabled backfill semantics
- AND the command MUST avoid creating an effective positive backfill window

#### Scenario: Positive catchup window still backfills

- GIVEN a schedule configuration with a positive catchup window
- WHEN the resolver runs
- THEN the positive value MUST remain in effect
- AND existing overlap or trigger behavior MUST remain unchanged

### Requirement: Codex OpenSpec Workflow Reuses Official Bridge Assets

Codex-facing OpenSpec workflow execution MUST reuse the official generated local bridge assets before adding repository-local guidance.

#### Scenario: Codex skills are initialized from OpenSpec

- GIVEN a maintainer enables Codex integration for OpenSpec
- WHEN they run `openspec init --tools codex`
- THEN the local workspace MUST receive the official `openspec-propose`, `openspec-apply-change`, `openspec-archive-change`, and `openspec-explore` skills under `.codex/skills/`
- AND contributors use those generated assets as the default Codex propose/apply/archive/explore bridge

#### Scenario: Repository guidance extends official skill behavior

- GIVEN repository documentation describes Codex OpenSpec workflows
- WHEN it references propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the generated official local bridge plus the CLI artifact graph
- AND any tracked repository guidance under `skills/` is described as an extension rather than a replacement
