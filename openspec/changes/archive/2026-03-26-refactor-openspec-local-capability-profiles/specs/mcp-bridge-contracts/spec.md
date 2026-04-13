# Delta for mcp-bridge-contracts

______________________________________________________________________

## MODIFIED Requirements

### Requirement: OpenSpec MCP Bridge Proof Reuses Native Smoke

Repository proof lanes MUST validate the `openspec` MCP bridge through the tracked
`di_effect_tooling.mcp smoke` contract on the host and through a reusable container
execution of the same smoke contract when the tracked agentic Docker runtime is invoked.

#### Scenario: Host proof uses a real MCP tool invocation

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN host MCP bridge proof executes
- THEN the drill MUST call the tracked MCP smoke surface for the `openspec` server
- AND the smoke path MUST execute an actual `openspec` MCP tool call rather than only
  bridge-status metadata

#### Scenario: Container proof reuses the tracked agentic runtime

- GIVEN the tracked `tools/agentic` Docker runtime is available
- WHEN container MCP bridge proof executes
- THEN the repository MUST run `python -m di_effect_tooling.mcp smoke --servers openspec`
  inside the tracked `openspec` compose service
- AND the container proof MUST reuse the same bridge contract rather than a
  container-specific helper implementation

#### Scenario: Host and container proof remain distinguishable

- GIVEN retained evidence includes both host and container MCP bridge proof
- WHEN maintainers review the evidence
- THEN the report MUST distinguish host execution from container execution explicitly
- AND a container proof result MUST NOT be conflated with the host proof result
