# Proposal: generalize-capability-pack-contract

---

## Why

The transition pack catalog now exposes current governance and capability packs, and readiness
capsules can select the next implementation slice. The capability rail still requires callers to
infer authoring rules from pack manifests and profile templates. That keeps the current
data/orchestration path usable, but it is too implicit for extending the rail to quant, ML, service,
or external project capability scenarios.

---

## What Changes

In scope:

- Add a repo-owned capability pack contract projection over current `TransitionPackManifest`
  objects.
- Expose the contract through transition pack catalog JSON and transition readiness payloads.
- Include bounded contract refs in readiness capsules so agents can continue from a compact
  authoring/runtime boundary.
- Add focused contract, catalog, and readiness tests.

Out of scope:

- New target backends, provider execution, provider persistence, mutation, rollback, block, or auto
  mode.
- New package topology, Python floor changes, or P312 target activation.
- Replacing the existing `TransitionPackManifest` or profile-template surfaces.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=capability-pack-contract-current-lts; reuse=extend;
  change=Capability packs expose a current-LTS authoring and runtime-plan contract before target
  backend support can be claimed; facet:lifecycle=authoring,runtime,validation;
  facet:surface=schema,cli
- `kernel`: subject=dual-rail-transition-pack-contract-projection; reuse=extend;
  change=The shared transition pack catalog and readiness surfaces project capability-pack contracts
  without executing providers or mutations; facet:lifecycle=runtime,validation;
  facet:surface=schema,cli
- `agent-surface-contracts`: subject=bounded-capability-contract-continuation; reuse=extend;
  change=Readiness capsules carry compact capability contract refs for continuation without loading
  the full catalog payload; facet:lifecycle=runtime,validation; facet:surface=schema,cli

---

## Impact

- Affected code/tests:

  - `di_effect_contracts.repo.transitions.runtime.context.capability_packs`
  - `di_effect_tooling.repo.transition_packs.catalog`
  - `di_effect_tooling.repo.transition_packs.readiness.projection`
  - `tests/unit/di_effect_contracts/test_transition_runtime_contracts.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_catalog.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py`

- Interfaces, migrations, or operational risks:

  - Additive JSON fields only.
  - Existing pack ids, profile templates, and run commands remain unchanged.
  - The new contract is a projection over current manifests and stays read-only.
