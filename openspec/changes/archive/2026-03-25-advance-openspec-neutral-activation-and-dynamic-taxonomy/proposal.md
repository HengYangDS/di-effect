# Proposal: Advance OpenSpec Neutral Activation and Dynamic Taxonomy

______________________________________________________________________

## Why

The repository has already corrected the gross OpenSpec layout issues, but the current
capability solution is still structurally weak. Live truth is organized under four coarse
parent capabilities (`governance`, `architecture`, `agentic`, `quality`), while actual
routing and ownership are pushed into a second repo-local layer (`Sub-capability`). That
creates a split between the live spec file and the real owner, which weakens MECE,
increases validation cost, and drifts away from the official OpenSpec mental model of
specs organized directly by capability.

At the same time, host-neutral activation, dynamic routing context, and end-to-end proof
are still incomplete. The repository still lacks one tracked root activation entrypoint,
still mixes dynamic context into ownership decisions, and still lacks one retained
demonstration proving the OpenSpec mechanism works across CLI, local MCP bridge,
Docker-packaged runtime, and repo-local checks.

This change fixes the mechanism at its root. It restores direct capability ownership,
keeps dynamic context orthogonal through optional facets, adds a neutral root activation
entrypoint, clarifies the real CLI/MCP/Docker boundary, and composes one retained
full-chain drill instead of inventing a parallel workflow.

______________________________________________________________________

## What Changes

In scope:

- flatten the live OpenSpec owner model so one live capability maps directly to one live
  capability spec under [openspec/specs/](../../../specs), promoting the current stable former
  sub-capabilities into direct capabilities and demoting former coarse buckets into
  derived navigation only;
- add a backend-neutral root activation contract anchored on `AGENTS.md`, tracked
  `skills/`, `skills/<skill>/agents/interface.yaml`, and the existing agent manifest;
- define optional dynamic facet metadata (`facet:<axis>=<value[,value]>`) as additive
  routing context that never changes normative capability ownership;
- clarify the boundary between official CLI semantics, the local stdio MCP bridge, and
  Docker runtime packaging so the repository stops implying unsupported remote MCP
  transport;
- add one reusable OpenSpec full-chain drill that reuses existing validators, routing
  evidence, MCP diagnostics, and spec-bridge readiness while retaining one JSON plus
  Markdown evidence bundle.

Out of scope:

- inventing a second tracked ownership registry outside live capability specs;
- keeping vendor-specific roots such as `.codex/` or another backend-named root as tracked repository
  truth;
- introducing a remote or HTTP OpenSpec MCP transport when the repository only implements
  a local stdio bridge over the CLI;
- splitting capabilities to mirror packages, teams, or temporary migration waves.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: change=replace the two-layer owner tree with direct live capability ownership and derived navigation only; facet:lifecycle=authoring,archive; facet:surface=docs,schema; facet:consumer=human,agent
- `official-surface-reuse`: change=publish one neutral root activation entrypoint and remove vendor-root assumptions from tracked workflow truth; facet:lifecycle=activation; facet:surface=docs,skills; facet:consumer=human,agent
- `mcp-bridge-contracts`: change=distinguish official CLI semantics from local stdio MCP bridge execution and Docker runtime packaging; facet:lifecycle=runtime,validation; facet:surface=cli,mcp,docker; facet:mode=local,container
- `openspec-validation`: change=validate direct-capability routing plus optional dynamic facet metadata while preserving backward-compatible parsing of archived legacy `via=` routes; facet:lifecycle=validation; facet:surface=schema,docs
- `evidence-thresholds`: change=retain one reusable OpenSpec full-chain drill bundle and surface routing or facet coverage evidence; facet:lifecycle=validation,runtime; facet:surface=cli,mcp,docs; facet:consumer=human,agent

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [openspec/specs/\*\*](../../../specs)
  - [openspec/schemas/di-effect-spec-driven/\*\*](../../../schemas/di-effect-spec-driven)
  - [openspec/config.yaml](../../../config.yaml)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change_routing.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change_routing.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_artifact_defaults.py)
  - [scripts/checks/check_spec_deltas.py](../../../../scripts/checks/check_spec_deltas.py)
  - [scripts/checks/check_openspec_change_completeness.py](../../../../scripts/checks/check_openspec_change_completeness.py)
  - [scripts/checks/check_agent_backend_contract.py](../../../../scripts/checks/check_agent_backend_contract.py)
  - [scripts/checks/check_openspec_taxonomy_overview.py](../../../../scripts/checks/check_openspec_taxonomy_overview.py)
  - [scripts/maintenance/generate_openspec_routing_signals.py](../../../../scripts/maintenance/generate_openspec_routing_signals.py)
  - [scripts/maintenance/update_openspec_taxonomy_overview.py](../../../../scripts/maintenance/update_openspec_taxonomy_overview.py)
  - [scripts/run/run_spec_toolchain_probe.py](../../../../scripts/run/run_spec_toolchain_probe.py)
  - [scripts/run/run_openspec_full_chain_drill.py](../../../../scripts/run/run_openspec_full_chain_drill.py)
  - focused unit tests under `tests/unit/di_effect_tooling/` and `tests/unit/scripts/`

- Interfaces, migrations, or operational risks:

  - live OpenSpec capability names become finer-grained and now map directly to live spec
    folders, so current-truth navigation and proposal routing both change;
  - archived legacy proposals that still use grouped capabilities plus `via=` metadata must
    remain interpretable by derived routing evidence;
  - root `AGENTS.md` becomes a tracked neutral activation surface and may alter host
    bootstrap behavior;
  - the new full-chain drill will surface latent CLI/MCP/runtime gaps more explicitly,
    which is desirable but may fail until the environment is healthy.
