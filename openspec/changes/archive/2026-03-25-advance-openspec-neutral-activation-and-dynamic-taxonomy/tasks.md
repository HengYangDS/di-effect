# Tasks: Advance OpenSpec Neutral Activation and Dynamic Taxonomy

______________________________________________________________________

## Status

- State: archived
- Progress: 15/15 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the direct-capability owner model and migration boundaries.
- [x] 0.2 Confirm which live capabilities and proposal metadata rules replace the old `via=` routing model.
- [x] 0.3 Confirm neutral activation, dynamic facet, legacy-route normalization, and full-chain drill design decisions.

______________________________________________________________________

## Implementation

- [x] 1.1 Add a tracked root `AGENTS.md` neutral activation entrypoint and update workflow docs to route hosts through `skills/`, `agent_manifest.json`, and MCP guidance.
- [x] 1.2 Migrate live `openspec/specs/` current truth from grouped parent capabilities to direct capability ownership and remove normative `Sub-capability` metadata.
- [x] 1.3 Update OpenSpec guidance, templates, and config to the direct-capability model with optional dynamic facets.
- [x] 1.4 Rework routing, taxonomy, and completeness tooling for direct capabilities, optional facets, and backward-compatible normalization of archived legacy `via=` history.
- [x] 1.5 Clarify CLI vs stdio MCP vs Docker runtime boundaries for OpenSpec execution in tracked workflow docs and MCP docs.
- [x] 1.6 Add one reusable OpenSpec full-chain drill command that composes official validation, repo-local checks, routing signals, MCP diagnostics, and spec-bridge readiness.
- [x] 1.7 Tighten backend-neutrality checks so tracked workflow guidance covers the new root `AGENTS.md` entrypoint.

______________________________________________________________________

## Validation

- [x] 2.1 Add or update focused unit tests for direct capability taxonomy, routing normalization, facet validation, backend-neutral activation, and full-chain drill reporting.
- [x] 2.2 Run focused Python tests for the modified tooling and check scripts.
- [x] 2.3 Run the OpenSpec full-chain drill and retain the generated evidence bundle under the canonical artifact root.
- [x] 2.4 Run official OpenSpec validation plus repo-local completeness, taxonomy-overview, and spec-delta checks.
- [x] 2.5 Update task state and evidence after verification.

______________________________________________________________________

## Evidence

- `var/artifacts/openspec/full_chain_drill.json`
- `var/artifacts/openspec/full_chain_drill.md`
- `var/artifacts/openspec/routing_signals.full_chain.json`
- `var/artifacts/openspec/routing_signals.full_chain.md`
- `var/artifacts/openspec/spec_toolchain_probe.full_chain.json`
