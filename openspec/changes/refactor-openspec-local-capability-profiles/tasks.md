# Tasks: Refactor OpenSpec Local Capability Profiles

## Status

- State: in-progress
- Progress: 3/10 completed
- Last Updated: 2026-03-25

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and migration posture.

## Implementation

- [ ] 1.1 Introduce capability-local `capability.toml` profiles and migrate live
  capability metadata out of the central registry.
- [ ] 1.2 Replace registry-based taxonomy, alias, and routing loaders with
  profile-based aggregation plus thin compatibility shims.
- [ ] 1.3 Update generated taxonomy overview, live OpenSpec docs, and templates to make
  capability-local profiles canonical.
- [ ] 1.4 Extend retained OpenSpec proof to run MCP smoke through the existing
  `tools/agentic` Docker runtime and retain separate host/container evidence.

## Validation

- [ ] 2.1 Run targeted OpenSpec checks and unit tests for capability profiles, routing,
  taxonomy, and full-chain drill behavior.
- [ ] 2.2 Run the retained OpenSpec full-chain drill and inspect retained evidence.
- [ ] 2.3 Update task state, evidence references, and archive readiness after
  verification.
