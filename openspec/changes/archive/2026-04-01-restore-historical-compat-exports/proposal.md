# Proposal: Restore Historical Compatibility Exports

---

## Why

Current `dev` has compatibility regressions on historical wrapper surfaces after helper ownership
narrowed behind deeper modules. The logging compatibility proof can no longer import
`FilteringBoundLogger` from `di_effect_stdlib.logging.core`, and explicit map-backend failure proofs
no longer observe `ImportError` deterministically because optional backend loading bypasses the
standard import hook path. Repo-local runtime wrappers also stopped re-exposing a small set of
constants that older callers still target.

---

## What Changes

In scope:

- restore compatibility exports on `di_effect_stdlib.logging.core` for `FilteringBoundLogger` and
  `Processor`
- re-expose MCP config environment tokens from `di_effect_tooling.mcp.runtime.host.clients`
- re-expose `QUALITY_INVENTORY_POLICY_MODES` from `scripts.run.governance.policy`
- restore explicit optional-backend import failures in `di_effect_foundation.runtime.map_backend`

Out of scope:

- redesign logging abstractions, MCP client selection, or policy execution flow
- broader runtime-boundary or CI workflow convergence work
- new compatibility shims beyond the historical names already exercised by proofs

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=compatibility wrapper surfaces MUST preserve stable exports when helper
  ownership narrows behind repo-local runtime modules; facet:lifecycle=runtime,validation;
  facet:surface=compat,script; facet:authority=repo-local
- `proof-lane-execution`: change=compatibility proofs MUST keep optional-backend import failures and
  historical exports observable on supported runtime surfaces; facet:lifecycle=validation;
  facet:surface=compat,ci; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-foundation/src/di_effect_foundation/runtime/maps/backend.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/logging/core.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/host/clients.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`
  - `tests/unit/di_effect_foundation/test_map_backend.py`
  - `tests/unit/di_effect_stdlib/test_context_logging_validation.py`
  - `tests/unit/di_effect_tooling/test_mcp_clients.py`
  - `tests/unit/di_effect_tooling/test_lint_gate_policy.py`
  - `tests/unit/di_effect_cli/test_run_policy.py`

- Interfaces, migrations, or operational risks:

  - historical imports remain valid without retargeting callers to deeper modules
  - explicit optional-backend selection regains deterministic `ImportError` behavior
  - no user-facing workflow or CLI semantics change
