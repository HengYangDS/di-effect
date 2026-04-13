# Delta for Proof Lane Execution

______________________________________________________________________

## ADDED Requirements

### Requirement: OpenSpec Full-Chain Drill Exercises CLI, MCP, And Runtime Contracts

The repository MUST provide one retained OpenSpec full-chain drill that reuses official CLI validation, official schema and template surfaces, native MCP smoke, bridge-status capture, and runtime contract checks as one portable verification chain.

#### Scenario: Drill composes official CLI and real MCP proof

- GIVEN a maintainer runs the retained OpenSpec full-chain drill
- WHEN the drill executes its reusable steps
- THEN it MUST call official OpenSpec CLI validation surfaces and the tracked MCP smoke surface for the `openspec` server
- AND the retained MCP proof MUST include an actual `openspec` MCP tool invocation rather than a readiness snapshot alone

#### Scenario: Drill reuses official schema and template surfaces

- GIVEN the repository publishes a project-local OpenSpec schema and tracked templates
- WHEN the retained drill verifies workflow readiness
- THEN it MUST call official surfaces such as `openspec schema which`, `openspec schema validate`, and `openspec templates --schema di-effect-spec-driven --json`
- AND the drill MUST treat failures in those official schema or template surfaces as blocking evidence

#### Scenario: Drill retains bridge-status evidence separately

- GIVEN the retained drill verifies MCP bridge behavior
- WHEN it records supporting evidence
- THEN it MUST retain bridge-status metadata as a separate diagnostic artifact or report section
- AND bridge-status evidence MUST remain distinguishable from the actual MCP invocation evidence

#### Scenario: Drill reuses runtime contract validation

- GIVEN the repository publishes Docker and runtime contracts for OpenSpec-capable tooling
- WHEN the retained drill verifies runtime readiness
- THEN it MUST reuse the existing runtime contract check surface
- AND the retained drill MUST include the outcome in its consolidated verdict
