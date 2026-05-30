# Design: strict-convergence-shape-modernization

## Decision

Use the existing convergence-shape scanner as the authority and close the live residuals it already
reports. After the residual count reaches zero, replace the policy catalog's partial no-growth
budget with `--strict` so every convergence-shape category defaults to zero.

## Rationale

This is more durable than adding a new modernization scanner. The scanner already has the semantic
categories, the policy catalog already runs it, and the strict mode already expresses the target
state. The missing step is eliminating residuals and making strict mode the normal proof lane.

## Reuse Decision

- `reuse`: keep `di-effect repo check governance convergence-shape` as the scanner and proof owner.
- `extend`: update the policy catalog step to invoke strict mode after the current residue is
  eliminated.
- `reuse`: use existing `attrs.frozen` value objects and command-surface option helpers.

## Implementation Notes

- Convert `NamedTuple` classes to `@frozen` classes with typed attributes. Preserve iterable
  unpacking only where call sites require it; otherwise preserve attribute access and immutable
  construction semantics.
- Replace local dynamic mapping helpers in skill convergence with `mapping_sequence(...)` and
  `int_value(..., default=0)` from `di_effect_tooling.runtime.shape`.
- Replace copied dry-run option declarations with `dry_run_option(...)` from the command-surface
  contract owner.
- Remove or make explicit bare `pass` blocks so the scanner no longer treats them as hidden missing
  semantics.

## Risks

- Some existing callers may unpack old `NamedTuple` values positionally. Focused tests and targeted
  search cover those call sites before the strict policy gate is promoted.
- `attrs` equality is class-aware like `NamedTuple` equality is tuple-aware. Existing tests should
  expose any intentional cross-type tuple comparison; such comparisons should be replaced with
  explicit attribute assertions.
