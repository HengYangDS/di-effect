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

### Requirement: OpenSpec Workflow Skills Stay Agent-Agnostic

Tracked OpenSpec workflow execution MUST use official CLI semantics plus tracked shared
workflow skills that are independent of any vendor-specific root directory.

#### Scenario: Shared workflow skills are tracked once

- GIVEN the repository publishes tracked OpenSpec workflow skills
- WHEN a maintainer inspects the canonical workflow layer
- THEN the shared propose, apply, archive, and explore skills MUST live under
  `skills/openspec-*/`
- AND those skills MUST operate through official `openspec` CLI status, instruction,
  validation, and archive surfaces
- AND they MUST NOT require `.codex/`, `.claude/`, or another vendor-specific root as
  repository truth

#### Scenario: Repository guidance extends the shared workflow contract

- GIVEN the repository documents di-effect-specific OpenSpec conventions
- WHEN it references change propose, apply, archive, or explore behavior
- THEN it MUST anchor that guidance on the shared tracked skills plus the official CLI
- AND repository-specific guidance under `skills/di-effect-openspec-workflow/` remains an
  extension layer rather than the only workflow source

### Requirement: Provider-Neutral Agent Defaults

Default runtime identifiers and artifact roots for agentic automation MUST remain neutral
with respect to the hosting backend.

#### Scenario: Agent identity fallback is generic

- GIVEN `run_agentic_workflow.py` runs without `AGENT_ID`
- WHEN it resolves the fallback identifier
- THEN it MUST use a backend-neutral default such as `agent-local`
- AND the emitted assumption or evidence MUST not encode a specific provider name

#### Scenario: Handoff artifact root is generic

- GIVEN handoff recovery tooling resolves its default report root
- WHEN no override is supplied
- THEN it MUST write beneath `var/reports/agent_session_handoffs`
- AND governed checks and policy flags MUST use the same neutral default root

### Requirement: Tracked Skill Interfaces Stay Backend-Neutral
Tracked repository skills MUST publish one backend-neutral canonical machine interface
that any supported agent backend can consume.

#### Scenario: Canonical skill interface uses a neutral path
- GIVEN a tracked skill publishes machine-readable agent metadata
- WHEN a maintainer inspects the canonical tracked interface
- THEN it MUST live at `skills/<skill>/agents/interface.yaml`
- AND the canonical file path MUST NOT encode a backend name

#### Scenario: Backend-specific wrappers stay optional
- GIVEN Codex, Claude, OpenAI, or another backend needs a local wrapper
- WHEN maintainers inspect repository truth
- THEN backend-specific wrappers MUST remain optional consumers or derived artifacts
- AND the tracked shared skill contract MUST continue to come from `skills/<skill>/agents/interface.yaml`

