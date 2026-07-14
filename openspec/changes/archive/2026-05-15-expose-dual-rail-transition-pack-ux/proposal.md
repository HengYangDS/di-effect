# Proposal: expose-dual-rail-transition-pack-ux

---

## Why

The current LTS line already has the hard parts needed for a dual-rail transition model:
`TransitionProfile` and `TransitionPackManifest` contracts, governance observe/advise runtime
planning, data pipeline runtime-plan lowering, and orchestration compiled/projection runtime-plan
lowering.

The missing piece is the first-contact experience. A user or agent still has to know package
topology to discover which governance and capability packs exist. That raises cognitive load and
encourages parallel local explanations instead of using the shared transition substrate.

This change exposes the current pack surface as one command-plane catalog without creating a second
capability framework or promoting target-only extraction corpus material to current support.

---

## What Changes

In scope:

- add a tooling-owned transition pack catalog over the existing governance, data, and orchestration
  pack builders
- expose a compact public command at `di-effect repo transition packs`
- include JSON and summary output for humans, agents, and future MCP projection
- document the catalog as discovery-only: no mutation, provider execution, proof execution, or
  backend persistence is implied
- add tests proving the catalog carries both governance and capability rails

Out of scope:

- adding a new capability framework
- executing capability packs from JSON
- enabling mutation, block, auto, rollback, provider execution, or provider persistence
- changing the current current runtime line implementation boundary
- absorbing P312, Pants, Dagger, SeaTunnel, OpenMetadata, or other extraction corpus target roles as
  current support claims

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=dual-rail-transition-pack-ux; reuse=extend; change=current governance and
  capability packs must be discoverable through one low-cognitive-load command-plane catalog over
  the shared profile/pack transition substrate; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema
- `data-platform`: subject=capability-pack-lts-reference; reuse=extend; change=current data and
  orchestration capability packs must be visible as LTS capability-pack support before any target
  backend or provider platform is claimed as current support; facet:lifecycle=runtime,validation;
  facet:surface=cli,docs

---

## Impact

- Affected code/tests:

  - `di-effect repo transition packs`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- Interfaces, migrations, or operational risks:

  - New CLI output is additive and discovery-only.
  - The catalog imports existing pack builders from canonical package owners.
  - The catalog reports current LTS pack surfaces only; target design remains behind activation
    gates.
