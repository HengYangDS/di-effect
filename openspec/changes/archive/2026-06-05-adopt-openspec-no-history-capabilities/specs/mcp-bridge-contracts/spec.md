## ADDED Requirements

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
