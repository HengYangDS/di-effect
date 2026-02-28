# Decision

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../ADR-023-RESULT_TYPE_DEFINITION.md](../ADR-023-RESULT_TYPE_DEFINITION.md)

**Selected Approach**: Result Core (Exact API) with explicit Safe API boundary and a safe log
encoder contract.

### Key Properties Coverage

| Invariant             | How the design guarantees it                  |
| --------------------- | --------------------------------------------- |
| Sum type semantics    | Two explicit branches with mutual exclusivity |
| Explicit boundary     | Core composition does not catch exceptions    |
| Deterministic failure | Failure short-circuits in O(1)                |
| Safe logging          | Safe encoder and redaction defaults           |

### Key Object Mapping - SSOT

| Component   | Data Structure                              | Rationale                                       |
| ----------- | ------------------------------------------- | ----------------------------------------------- |
| Result Core | Closed hierarchy (Result, Success, Failure) | Algebraic correctness and composability         |
| Exact API   | Core combinators (no capture)               | Transparency, lawfulness, and minimal overhead  |
| Safe API    | Explicit boundary layer                     | Opt-in exception capture without polluting core |
| Metadata    | Immutable tracing/audit context maps (PMap) | Observability with predictable merge semantics  |
| Error Chain | Cause/context traversal                     | Diagnostic fidelity with cycle guard            |
| Log Encoder | Safe serialization contract                 | Logging must never throw                        |

**Notes**:

- Metadata merge is shallow and right-biased across tracing and audit contexts.
- Metadata participates in equality and hashing when components are hashable; value-only comparisons
  are an explicit opt-in outside the core.
- Redaction applies to metadata only; value/error payloads are never redacted by the core.
- Safe encoder contract is defined in ADR-026; Result logging delegates to
  `di_effect_core.serde.safe_encode`.
- Naming convention is T for current value, U/V for mapped values, E for error, F for mapped error.
  A/B are reserved for theoretical laws only.
- typing.Union is a convenience for local type narrowing, not a semantic definition.
- Core naming avoids short aliases (ok/err); explicit constructors are required for auditability.

**Continued**:

- Error channel policy is defined in ADR-028; framework errors only enter Result via explicit
  boundary APIs.

### Core API Surface - SSOT

- **Constructors**: `Result.success(value, *, tracing=None, audit=None)`,
  `Result.failure(error, *, tracing=None, audit=None)`, `Success(...)`, `Failure(...)`.
- **Predicates**: `is_success()`, `is_failure()`.
- **Exact combinators**: `map`, `flat_map`, `map_error`, `or_else`, `fold` (exact combinators never
  capture exceptions).
- **Batch combinators**: `sequence(results)`, `traverse(items, f)` (fail-fast; accumulation is not
  part of core).
- **Diagnostics and observability**: `error_chain`, `with_tracing`, `with_audit`.

### Boundary APIs - SSOT

- **Exception capture**: `attempt(...)` and `safe(exceptions=...)` in `di_effect_core.result.safe`.
- **Safe combinators**: `map_safe(result, f, exceptions=...)` and
  `flat_map_safe(result, f, exceptions=...)` in `di_effect_core.result.safe`.
- **Explicit extraction**: `unwrap()` and `expect(message)` are boundary-only and must not be used
  for control flow.
- **Boundary exception**: UnwrapError includes the halted Result instance for audit and debugging.
- **Safe logging**: `to_log_dict(...)` in `di_effect_core.result.logging`, delegating to
  `di_effect_core.serde.safe_encode` (ADR-026).

### Metadata Merge Rules - SSOT

- `map` / `map_error`: preserve tracing and audit metadata unchanged.
- `flat_map` / `or_else`: merge caller metadata with returned Result metadata (right-biased).
- `sequence` / `traverse`: merge metadata in iteration order (right-biased).
- `with_tracing` / `with_audit`: merge provided keys into existing metadata (right-biased).

---
