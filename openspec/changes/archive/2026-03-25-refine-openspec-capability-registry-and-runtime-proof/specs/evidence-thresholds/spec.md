# Delta for Evidence Thresholds

______________________________________________________________________

## MODIFIED Requirements

### Requirement: OpenSpec Full-Chain Drill Evidence Is Retained

The repository MUST provide one reusable OpenSpec full-chain drill that composes official validation, repo-local validation, routing evidence, official schema/template proof, native MCP smoke, actual MCP invocation evidence, bridge-status diagnostics, and runtime contract checks into retained machine-readable and human-readable artifacts beneath the canonical OpenSpec artifact root.

#### Scenario: Full-chain drill reuses existing proof primitives

- GIVEN a maintainer runs the OpenSpec full-chain drill
- WHEN the drill executes
- THEN it MUST reuse existing official validate, repo-local check, routing-signal, schema, template, MCP smoke, bridge-status, probe, and runtime contract commands instead of reimplementing those checks inline
- AND the drill MUST surface a consolidated verdict from those reused commands

#### Scenario: Full-chain drill retains canonical evidence artifacts

- GIVEN the full-chain drill completes or partially fails
- WHEN it writes its outputs
- THEN it MUST persist a machine-readable report and a Markdown report beneath the canonical OpenSpec artifact root
- AND the retained report MUST reference the reused schema, template, routing, MCP invocation, bridge-status, probe, and runtime evidence artifacts that support its verdict
