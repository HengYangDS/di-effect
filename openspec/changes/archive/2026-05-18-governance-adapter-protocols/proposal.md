# Proposal: Governance Adapter Protocols

---

## Why

BP-033 defines adapter-backed observe/advise runtime as the next implementation phase after the
dual-rail architecture record. The repository already has governance runtime adapter slots and local
filesystem adapters, but the current adapter set is still too implicit: adapter roles are plain
`object` slots and the observe/advise path has no dedicated advice producer stage.

That leaves an avoidable gap for external project governance and future MCP/Python API consumers:
scanning, advice, proof, evidence, Chronicle, and projection refs should be distinct bounded outputs
without enabling provider execution or mutation.

---

## What Changes

In scope:

- Define explicit current-LTS governance runtime adapter protocols for state scanning, advice
  production, proof running, evidence publishing, Chronicle publishing, and projection publishing.
- Add an optional advice producer slot to the governance runtime adapter set.
- Merge advice refs into evidence refs, backend refs, run metadata, and outcome metadata using the
  same bounded-ref path as other adapters.
- Keep absent adapters as no-op success and missing adapter methods as fail-closed governance
  errors.
- Extend focused unit tests for full adapter invocation, alternate advice method naming, missing
  adapter methods, and external governance runtime ref merging.

Out of scope:

- Provider execution, provider persistence, mutation, rollback, block mode, or auto mode.
- Built-in project scanners or built-in advice engines.
- Changing local filesystem proof/evidence adapter behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `provider-boundaries`: subject=governance-runtime-adapters; reuse=extend; change=governance
  observe/advise runtime adapters MUST expose distinct bounded protocol roles for scanning, advice,
  proofs, evidence, Chronicle, and projection while keeping provider execution and mutation blocked;
  facet:surface=schema; facet:consumer=agent,human; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/runtime.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/observe_protocols.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/proof_protocols.py`
  - Path:

    ```text
    packages/di-effect-governance/src/di_effect_governance/kernel/adapters/publication_protocols.py
    ```

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/projection_protocols.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/payloads.py`
  - `packages/di-effect-governance/pyproject.toml`
  - `tests/unit/di_effect_governance/test_kernel_runtime_plans.py`
  - `tests/unit/di_effect_governance/test_external_runtime.py`

- Interfaces, migrations, or operational risks:

  - `GovernanceRuntimeAdapters` gains an additive optional `advice_producer` field.
  - `di-effect-governance` declares `typing-extensions` directly because its protocol modules import
    the current-runtime-compatible typing backport at runtime.
  - Existing adapters remain compatible because absent adapters still normalize to empty refs.
  - Advice refs are bounded refs only; they do not authorize provider execution or mutation.
