# Proposal: render-transition-profile-template

---

## Why

Users can now discover packs and statically explain governance or capability transition profiles.
The remaining friction is the first profile file: users still need to know the exact
`TransitionProfile` JSON shape, metadata key for pack selection, and useful default fields before
they can ask the system to explain it.

That is unnecessary cognitive load. The command plane already owns the current pack catalog and the
shared profile contract, so it can render a starter profile without executing or writing anything.

---

## What Changes

In scope:

- add `di-effect repo transition profile-template --pack <pack-id>`
- render a shared `TransitionProfile` JSON template to stdout
- derive rail, mode, pack metadata, proof ids, and evidence sink refs from the selected pack
- allow small overrides for profile id, mode, root, subject, proof, command, and evidence sink
- add focused tests and command-plane help coverage

Out of scope:

- writing template files to disk
- executing packs, proofs, providers, or governance runtime
- adding a new profile DSL
- enabling mutation, rollback, provider persistence, or runtime floor topology changes

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-profile-template; reuse=extend; change=The command plane must render
  static shared TransitionProfile templates from current pack manifests so users can start from pack
  identity rather than hand-authoring JSON; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di-effect repo transition profile-template --pack <pack-id>`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/templates.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/template_cli.py`
  - command-plane registry catalog
  - transition pack unit tests and CLI help tests

- Interfaces, migrations, or operational risks:

  - New command is additive and stdout-only.
  - Missing pack id returns non-zero without mutating files.
  - Generated JSON is intentionally minimal and explainable by existing static profile explanation.
