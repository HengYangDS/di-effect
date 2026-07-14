# Proposal: explain-shared-transition-profile

---

## Why

`di-effect repo transition explain-profile` now explains external governance profiles before runtime
execution. That closes the governance Gate A inspection gap, but it still leaves the capability rail
one step behind: users and agents can discover capability packs, yet cannot hand a shared
`TransitionProfile` JSON file to the same explanation surface and see pack selection, diagnostics,
proof declarations, evidence sinks, and unsupported runtime actions.

That gap matters because the terminal model is dual rail. Governance and capability work are meant
to share one transition grammar; forcing capability profiles into ad hoc parsing reintroduces
package topology and raises token cost for agents.

---

## What Changes

In scope:

- extend `di-effect repo transition explain-profile` to accept shared `TransitionProfile` JSON
  mappings in addition to external governance profiles
- add `--kind auto|external-governance|transition-profile`
- add `--pack <pack-id>` to disambiguate capability pack selection when the profile rail alone is
  insufficient
- reuse the shared `TransitionProfile` coercion contract and current transition pack catalog
- report unknown or ambiguous pack selection as diagnostics without executing or mutating anything
- add focused tests for governance and capability shared profile explanation

Out of scope:

- adding a new profile DSL
- running capability providers, proof commands, filesystem adapters, or projections
- writing evidence, Chronicle rows, provider payloads, or runtime state
- enabling mutation, block mode, auto mode, rollback, or provider persistence
- changing package topology or current runtime line constraints

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-profile-explain-shared; reuse=extend; change=Gate A profile
  explanation must support shared TransitionProfile JSON for governance and capability rails using
  the same static command-plane surface; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di-effect repo transition explain-profile --profile <profile.json>`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/explain.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_cli.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_explain.py`
  - `openspec/specs/kernel/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing external governance profile behavior remains the default through auto-detection.
  - Shared capability profiles require an explicit `--pack` when capability rail selection is
    ambiguous.
  - Diagnostics are advisory unless `--strict` is supplied.
