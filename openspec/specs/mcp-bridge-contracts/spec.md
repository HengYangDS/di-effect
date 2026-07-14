# Mcp Bridge Contracts Specification

---

## Purpose

Thin CLI-backed MCP bridge behavior and the proof contract that verifies the bridge through the real
OpenSpec surface.

---

## Requirements

### Requirement: MCP Bridge Contract

MCP tool servers MUST act as thin CLI bridges, delegating to external tools without reimplementing
tool semantics.

#### Scenario: OpenSpec CLI bridge

- GIVEN the `openspec` CLI is available on PATH
- WHEN an MCP client calls `openspec` with arguments `["list"]`
- THEN the bridge executes `openspec list`
- AND the bridge returns the delegated stdout and stderr

### Requirement: OpenSpec Bridge Surfaces Distinguish CLI, MCP, And Docker Runtime

Repository OpenSpec bridge guidance MUST distinguish official CLI semantics, local stdio MCP bridge
execution, and Docker runtime packaging so maintainers do not infer unsupported remote MCP transport
from containerized execution.

#### Scenario: Stdio MCP bridge stays thin over the CLI

- GIVEN the repository exposes an `openspec` MCP server
- WHEN a maintainer inspects or invokes the bridge contract
- THEN the MCP surface MUST delegate to the official `openspec` CLI rather than reimplementing
  OpenSpec semantics
- AND the documented semantic authority MUST remain the CLI

#### Scenario: Docker runtime does not imply remote MCP transport

- GIVEN the repository packages an OpenSpec-capable Docker service or image
- WHEN maintainers review the documented transport model
- THEN Docker packaging MUST be described as runtime or probe packaging rather than as proof of
  remote MCP service support
- AND a remote or containerized MCP transport MUST NOT be implied unless an explicit transport
  contract is implemented and documented

### Requirement: OpenSpec MCP Bridge Proof Reuses Native Smoke

Repository proof lanes MUST validate the `openspec` MCP bridge through the tracked
`di-effect workspace mcp smoke` contract on the host and through a reusable container execution of
the same smoke contract when the tracked agentic Docker runtime is invoked.

#### Scenario: Host proof uses a real MCP tool invocation

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN host MCP bridge proof executes
- THEN the drill MUST call the tracked MCP smoke surface for the `openspec` server
- AND the smoke path MUST execute an actual `openspec` MCP tool call rather than only bridge-status
  metadata

#### Scenario: Container proof reuses the tracked agentic runtime

- GIVEN the tracked [`tools/agentic`](../../../tools/agentic/) Docker runtime is available
- WHEN container MCP bridge proof executes
- THEN the repository MUST run `di-effect workspace mcp smoke --servers openspec` inside the tracked
  `openspec` compose service
- AND the container proof MUST reuse the same bridge contract rather than a container-specific
  helper implementation

#### Scenario: Host and container proof remain distinguishable

- GIVEN retained evidence includes both host and container MCP bridge proof
- WHEN maintainers review the evidence
- THEN the report MUST distinguish host execution from container execution explicitly
- AND a container proof result MUST NOT be conflated with the host proof result

### Requirement: MCP Bridge Adoption Evidence Uses Delegated Invocations

Repository MCP bridge adoption evidence MUST prove bridge behavior through the delegated MCP tool
surface rather than through helper-only status checks.

#### Scenario: adoption proof invokes the bridge surface

- GIVEN a maintainer records adoption evidence for the `openspec` MCP bridge
- WHEN the proof claims the bridge works
- THEN the proof MUST include a delegated MCP tool invocation through the tracked bridge surface
- AND helper-only bridge-status metadata MUST NOT be sufficient by itself

#### Scenario: adoption proof keeps delegation authority visible

- GIVEN MCP bridge adoption evidence includes a successful invocation
- WHEN maintainers review the evidence
- THEN the evidence MUST identify the delegated official CLI command or semantic surface
- AND it MUST keep MCP bridge behavior separate from reimplemented OpenSpec semantics

### Requirement: MCP Smoke Evidence Stays Bounded And Diagnosable

Repository MCP smoke evidence MUST keep durable event rows bounded without discarding the fields
required to prove service status or diagnose failures.

#### Scenario: persisted smoke result omits delegated output

- GIVEN an MCP smoke result contains a large delegated tool `result`
- WHEN `di-effect workspace mcp smoke` appends its durable `mcp_smoke` event
- THEN the persisted result MUST omit the raw delegated `result`
- AND it MUST retain present values for `name`, `ok`, `errlog`, `error`, and `tools`
- AND human-facing smoke summaries MUST remain able to use the full in-memory result

#### Scenario: service evidence reads a practical recent tail

- GIVEN service evidence loads the default tail of `var/tools/mcp/events.jsonl`
- WHEN no explicit byte budget is supplied
- THEN the reader MUST cap the tail at 8 MB
- AND it MUST continue applying the configured row limit and invalid-row handling
