# Proposal: Refactor OpenSpec Local Capability Profiles

______________________________________________________________________

## Why

The current OpenSpec capability solution is over-centralized. A single tracked
capability registry duplicates live spec facts, boundary reciprocity grows with the
number of capabilities, and maintainers must update a large second surface whenever a
live capability evolves. That produces the appearance of rigor while increasing drift
risk and making the taxonomy harder to evolve under dynamic change pressure.

The repository already has the right primitive: one live capability equals one live
capability spec under [openspec/specs/](../../../specs). This change makes the supporting metadata
follow the same locality rule by moving capability topology metadata beside the live
owner, simplifying MECE validation to stable owner tuples, and extending retained proof
so the OpenSpec MCP bridge is exercised through the existing Docker runtime as well as
the host runtime.

______________________________________________________________________

## What Changes

In scope:

- Replace the central OpenSpec capability registry with per-capability
  `openspec/specs/<capability>/capability.toml` profiles.
- Replace reciprocal boundary-matrix validation with a lighter topology model based on
  `family + owner_object + primary_invariant + routing_question + aliases + recommended_facets`.
- Update taxonomy overview, routing evidence, history normalization, and validation
  helpers to aggregate capability-local profiles.
- Keep backward-compatible import and check entrypoints where needed, but make local
  capability profiles the only canonical metadata surface.
- Extend retained OpenSpec proof so the existing `tools/agentic` Docker runtime can run
  the same `python -m di_effect_tooling.mcp smoke --servers openspec` contract that is
  already used on the host.

Out of scope:

- Changing official OpenSpec lifecycle semantics or introducing a parallel workflow.
- Adding nested `active/` or `archive/` layers under `openspec/specs/`.
- Inventing a remote MCP transport contract for OpenSpec.
- Redesigning unrelated repository capabilities or the existing dynamic facet axes.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: change=replace the central capability registry and reciprocal boundary matrix with capability-local profiles plus tuple-based MECE topology validation; facet:surface=docs,schema; facet:lifecycle=authoring,validation
- `openspec-validation`: change=validate capability-local profile aggregation, tuple uniqueness, alias resolution, and profile-derived taxonomy projections instead of a central registry; facet:surface=cli,schema,docs; facet:lifecycle=validation
- `mcp-bridge-contracts`: change=formalize reusable container-executed MCP smoke proof through the existing agentic Docker runtime while keeping CLI authority and thin stdio bridge semantics; facet:surface=mcp,cli; facet:execution=host,container; facet:lifecycle=runtime,validation
- `proof-lane-execution`: change=extend the retained OpenSpec full-chain drill to retain both host and container MCP smoke evidence without introducing a second proof dialect; facet:surface=cli,mcp,docs; facet:execution=host,container; facet:lifecycle=validation,runtime

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.config/tooling/repo/openspec_dynamic_facets.toml](../../../../.config/tooling/repo/openspec_dynamic_facets.toml)
  - [.config/tooling/repo/openspec_history_normalization.toml](../../../../.config/tooling/repo/openspec_history_normalization.toml)
  - [openspec/specs/\*\*](../../../specs)
  - [openspec/changes/README.md](../../README.md)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec\_\*.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo)
  - [scripts/checks/check_openspec\_\*](../../../../scripts/checks)
  - [scripts/run/run_openspec_full_chain_drill.py](../../../../scripts/run/run_openspec_full_chain_drill.py)
  - [tools/agentic/README.md](../../../../tools/agentic/README.md)
  - [tools/mcp/README.md](../../../../tools/mcp/README.md)
  - [tests/unit/di_effect_tooling/test_openspec\_\*](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/test_check_openspec\_\*](../../../../tests/unit/scripts)
  - [tests/unit/scripts/test_run_openspec_full_chain_drill.py](../../../../tests/unit/scripts/test_run_openspec_full_chain_drill.py)

- Interfaces, migrations, or operational risks:

  - Existing automation that imports registry helpers must keep working through a thin
    compatibility layer during the migration.
  - Live capability metadata will move to co-located `capability.toml` files, so
    documentation and checks must stop treating `.config/tooling/repo/openspec_capability_registry.toml`
    as canonical truth.
  - The retained drill will gain a container MCP smoke evidence step; environments
    without Docker need explicit skip or degraded reporting semantics rather than silent
    success.
