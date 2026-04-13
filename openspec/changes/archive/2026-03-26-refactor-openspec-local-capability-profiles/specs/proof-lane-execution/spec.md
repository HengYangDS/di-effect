# Delta for proof-lane-execution

______________________________________________________________________

## MODIFIED Requirements

### Requirement: OpenSpec Full-Chain Drill Exercises CLI, MCP, And Runtime Contracts

The repository MUST provide one retained OpenSpec full-chain drill that reuses official
CLI validation, official schema and template surfaces, native MCP smoke, bridge-status
capture, runtime contract checks, and reusable host or container execution evidence as
one portable verification chain.

#### Scenario: Drill composes official CLI and host MCP proof

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN the drill executes its reusable steps
- THEN it MUST call official OpenSpec CLI validation surfaces and the tracked MCP smoke
  surface for the `openspec` server
- AND the retained host MCP proof MUST include an actual `openspec` MCP tool invocation
  rather than a readiness snapshot alone

#### Scenario: Drill can retain container MCP proof through the tracked runtime

- GIVEN the tracked `tools/agentic` Docker runtime is available for the drill
- WHEN the drill verifies runtime-backed MCP proof
- THEN it MUST execute the same `python -m di_effect_tooling.mcp smoke --servers openspec`
  contract inside the tracked `openspec` compose service
- AND the retained report MUST preserve the container result as a separate evidence step

#### Scenario: Drill retains bridge-status evidence separately

- GIVEN the retained drill verifies MCP bridge behavior
- WHEN it records supporting evidence
- THEN it MUST retain bridge-status metadata as a separate diagnostic artifact or report
  section
- AND bridge-status evidence MUST remain distinguishable from host or container MCP
  invocation evidence

#### Scenario: Drill reuses runtime contract validation

- GIVEN the repository publishes Docker and runtime contracts for OpenSpec-capable
  tooling
- WHEN the retained drill verifies runtime readiness
- THEN it MUST reuse the existing runtime contract check surface
- AND the retained drill MUST include the outcome in its consolidated verdict
