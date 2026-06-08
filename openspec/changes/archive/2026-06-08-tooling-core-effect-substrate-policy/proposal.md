# Proposal: Tooling Core Effect Substrate Policy Registration

---

## Why

The governance core effect-substrate package is an already landed runtime-heavy policy lane. The
tooling core-authority policy discovers it under `repo/policy/runtime`, but the lane was not
declared in `.config/tooling/repo/tooling_core_authority.toml`.

That omission makes the proof-lane governance check reject the current repository state. The policy
must register the lane explicitly so future agents can distinguish converged core-backed substrates
from migration inventory.

---

## What Changes

In scope:

- Register `repo/policy/runtime/effect_substrate` in tooling core-authority policy.
- Mark the lane as converged because it directly imports core computation, planning, and event
  families.
- Synchronize DocOS machine artifacts affected by the policy registration.

Out of scope:

- Changing the effect-substrate implementation.
- Reclassifying other policy runtime lanes.
- Relaxing the tooling core-authority check.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=tooling-core-effect-substrate-policy-registration-20260608;
  reuse=extend; change=Proof-lane governance must register the core effect-substrate policy lane so
  runtime-heavy tooling authority checks treat it as explicit converged core-authority evidence;
  facet:lifecycle=validation; facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/tooling_core_authority.toml`
  - `docs/_meta/catalog.json`
  - `docs/_meta/fact_ledger.json`

- Interfaces, migrations, or operational risks:

  - No executable behavior changes.
  - The policy now matches the already tracked `effect_substrate` lane.
