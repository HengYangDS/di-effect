---
subject: di-effect:decision:dr-0009:appendix
role: explanation
state: canonical
relations:
  part_of: ../../decisions/dr-0009-type-variable-management.md
---

# DR-0009 Appendix

This page holds the naming table and the variance reasoning of
[DR-0009](../../decisions/dr-0009-type-variable-management.md). They illustrate the decision and add nothing to
it. The code owns the declarations: each generic declares its own type parameters.

## Naming conventions

| Use case                  | Names | Notes                                       |
| ------------------------- | ----- | ------------------------------------------- |
| Context of an effect type | R     | `Effect`, `Computation` and `Reader`        |
| Wrapped callable          | P, R  | A decorator's parameters and return; or T   |
| Dependency key            | K     | `DepKeyInput` and its wrappers              |
| Success value, current    | T     | Primary value type                          |
| Success value, mapped     | U, V  | Results of map and flat_map                 |
| Error, current            | E     | Primary error type                          |
| Error, mapped             | F     | Results of map_error or an error transform  |
| Theory-only symbols       | A, B  | Laws and proofs only, never in a public API |

## Variance reasoning

If a type parameter appears in both an input (negative) and an output (positive) position within one
public type, only invariance preserves substitution safety, and the type checker infers it.
Covariance is inferred only for a parameter that never appears as an input.

A type parameter is bound by its declaration. Two declarations that both name E have separate
parameters, and they compose because each parameter is substituted where it is used.
