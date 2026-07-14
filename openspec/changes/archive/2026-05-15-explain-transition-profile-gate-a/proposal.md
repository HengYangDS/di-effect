# Proposal: explain-transition-profile-gate-a

---

## Why

The repository now exposes current governance and capability packs through
`di-effect repo transition packs`, and external governance can run Gate A observe/advise profiles.
The remaining usability gap is the step before running: users and agents need to understand what a
profile will select, which pack it maps to, which proofs and evidence sinks it declares, and which
actions remain unsupported.

Without that static explanation surface, agents either run the profile just to inspect it or
re-parse the JSON ad hoc. That wastes tokens, raises cognitive load, and recreates local profile
interpretation logic outside the kernel.

---

## What Changes

In scope:

- move external governance profile JSON loading into a reusable governance-owned module
- keep `repo governance external-run` using the same loader
- add `di-effect repo transition explain-profile --profile <profile.json>`
- emit JSON and compact summary output for static profile explanation
- report selected rail, selected pack, profile mode, subjects, proof commands, evidence sinks,
  diagnostics, and unsupported runtime actions

Out of scope:

- executing proof commands or filesystem adapters
- writing evidence, Chronicle rows, projections, or provider payloads
- mutation, block mode, auto mode, rollback, or provider persistence
- capability-pack profile execution
- changing current runtime line package topology or importing extraction corpus target backends as
  current support

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-profile-explain-gate-a; reuse=extend; change=Gate A transition
  profiles must be statically explainable through the command plane before runtime execution, with
  clear pack selection, proof/evidence declarations, diagnostics, and unsupported action posture;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di-effect repo transition explain-profile --profile <profile.json>`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/profiles.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/explain.py`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `tests/unit/di_effect_governance/`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- Interfaces, migrations, or operational risks:

  - New output is additive and static-analysis-only.
  - Existing `external-run` command keeps its behavior while reusing the canonical loader.
  - Unsupported actions stay explicit so profile explanation cannot be mistaken for execution
    support.
