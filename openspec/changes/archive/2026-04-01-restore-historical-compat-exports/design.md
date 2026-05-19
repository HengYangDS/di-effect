# Design: Restore historical compatibility exports

---

## Context

This change is a narrow compatibility repair across four existing wrapper surfaces:

- `di_effect_stdlib.logging.core`
- `di_effect_tooling.mcp.runtime.host.clients`
- `scripts.run.governance.policy`
- `di_effect_foundation.runtime.map_backend`

The common failure mode is the same: helper refactors kept runtime behavior largely intact, but
compatibility proofs and older callers still depend on stable names from these wrapper modules. When
those names disappear, validation shifts from testing supported contracts to testing incidental
implementation details.

---

## Goals / Non-Goals

**Goals:**

- restore the historical export names that current proofs and callers still target
- keep optional-backend import failures observable through the standard import hook path
- limit the repair to additive exports and backend load behavior only

**Non-Goals:**

- introduce new wrapper layers or long-term alias churn
- expand the change into broader runtime-boundary convergence work
- alter logging, MCP client, or policy execution semantics beyond compatibility surfaces

---

## Decisions

- Decision: restore missing names via additive re-exports on the existing wrapper modules.
  Rationale: governed callers already target these modules, so moving callers again would widen the
  blast radius and weaken proof stability.
- Decision: route explicit `immutables` and `pyrsistent` backend loads through `__import__`.
  Rationale: compat proofs simulate missing backends by intercepting the built-in import path, so
  backend loading must stay observable through that path.
- Decision: keep this change isolated from the larger MCP/runtime convergence stack. Rationale: the
  current failures are concrete and independently fixable without taking on the larger control-plane
  or CI refactors.

---

## Validation

- `di-effect test run --pytest-args "tests/unit/di_effect_stdlib/test_context_logging_validation.py
  tests/unit/di_effect_foundation/test_map_backend.py
  tests/unit/di_effect_tooling/test_mcp_clients.py
  tests/unit/di_effect_tooling/test_lint_gate_policy.py tests/unit/di_effect_cli/test_run_policy.py
  --no-cov"`
- `openspec validate --changes`
