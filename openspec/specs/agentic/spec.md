# Agentic Specification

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
