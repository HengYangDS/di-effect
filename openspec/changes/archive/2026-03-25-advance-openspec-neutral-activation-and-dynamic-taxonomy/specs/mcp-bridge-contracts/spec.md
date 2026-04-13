# Delta for MCP Bridge Contracts

______________________________________________________________________

## ADDED Requirements

### Requirement: OpenSpec Bridge Surfaces Distinguish CLI, MCP, And Docker Runtime

Repository OpenSpec bridge guidance MUST distinguish official CLI semantics, local stdio MCP bridge execution, and Docker runtime packaging so maintainers do not infer unsupported remote MCP transport from containerized execution.

#### Scenario: Stdio MCP bridge stays thin over the CLI

- GIVEN the repository exposes an `openspec` MCP server
- WHEN a maintainer inspects or invokes the bridge contract
- THEN the MCP surface MUST delegate to the official `openspec` CLI rather than reimplementing OpenSpec semantics
- AND the documented semantic authority MUST remain the CLI

#### Scenario: Docker runtime does not imply remote MCP transport

- GIVEN the repository packages an OpenSpec-capable Docker service or image
- WHEN maintainers review the documented transport model
- THEN Docker packaging MUST be described as runtime or probe packaging rather than as proof of remote MCP service support
- AND a remote or containerized MCP transport MUST NOT be implied unless an explicit transport contract is implemented and documented
