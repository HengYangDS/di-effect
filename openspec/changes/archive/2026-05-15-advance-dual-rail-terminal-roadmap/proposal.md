# Proposal: advance-dual-rail-terminal-roadmap

---

## Why

The transition kernel already supports governance and capability rails, external governance
profiles, controlled local apply, and compact workcell projection. The remaining Gate A gap is that
users and agents still need to stitch together multiple commands and payload fields to answer four
basic questions:

- what should I run for a governance or capability transition;
- what is the smallest context packet I should hand to another agent or chat;
- why is mutation/provider execution blocked; and
- how do I start governing an external project without hand-authoring the profile shape.

This change closes that experience gap without raising the Python floor, moving packages, executing
providers, or enabling mutation.

---

## What Changes

In scope:

- Add a workcell-first transition command and summary projection for compact human/agent context.
- Add a fail-closed mutation preflight payload and command that reports readiness blockers.
- Add a provider membrane contract skeleton and project it into transition planning/run payloads.
- Add an external governance profile template command for non-`di-effect` projects.
- Expand capability profile scenarios for current quant examples while keeping target data engines
  downstream.
- Record the P312 terminal boundary as preparation only under the current current runtime line
  branch.

Out of scope:

- Raising the Python floor or adopting the `workspace/` target topology.
- Provider execution, provider persistence, rollback, block mode, auto mode, or mutation execution.
- Adding new remote publication flows or publishing local `task/*` or `integration/*` branches.
- Importing dirty `extraction corpus` worktree changes into this branch.

---

## Capabilities

### New Capabilities

This change introduces no new live capability owner. It extends the current transition, governance,
provider-boundary, data-platform, and coordination capabilities.

### Modified Capabilities

- `kernel`: subject=dual-rail-transition-runtime; reuse=extend; change=add workcell-first context,
  mutation preflight, provider membrane projection, and P312 preparation boundary;
  facet:surface=cli,schema
- `data-platform`: subject=quant-capability-profiles; reuse=extend; change=add current-LTS quant
  scenario profile presets over existing capability packs; facet:surface=cli,schema
- `provider-boundaries`: subject=transition-provider-membrane; reuse=extend; change=add explicit
  provider execution/persistence/mutation membrane contract skeleton; facet:surface=schema
- `control-plane-coordination`: subject=agent-workcell-context; reuse=extend; change=make compact
  workcell payload the preferred handoff context for transition work; facet:surface=cli,docs
- `runtime-readiness`: subject=mutation-readiness-preflight; reuse=extend; change=fail-closed
  mutation readiness payload for observe/advise/apply planning; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`
  - `tests/unit/di_effect_governance/`

- Interfaces, migrations, or operational risks:

  - New commands are additive and provider-neutral.
  - Mutation/provider execution remains explicitly blocked.
  - Workcell output is a compact projection of existing plan/run/outcome data, not a second source
    of truth.
