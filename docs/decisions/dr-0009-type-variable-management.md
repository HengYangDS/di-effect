---
subject: di-effect:decision:dr-0009
role: decision
state: canonical
relations:
  current_owner:
    - ../../.config/checks/ruff/ruff.toml
decision_id: DR-0009
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0009: Type Variable Management

## Context

di-effect-core relies on algebraic types and effect composition to keep error handling and
computation paths predictable over long time horizons. Type variables are the abstraction that makes
these types composable and mechanically checkable.

Historically, type variables were defined separately in each module. That introduced semantic
drift, variance mismatches and inference failures, which in an enterprise setting become slower
review cycles, fragile integrations and ambiguous type intent. A single governance model is needed.

The record governs how di-effect-core declares and names its type parameters. User code and
plugins are out of scope. No dual-path dependency exists for this: enforcement is through review
and type-checking policy, and runtime backport wrappers are retired. The record asks its readers to
start from first principles rather than from existing code.

The core question is how type variable definitions stay variance-correct, composable and stable
across the core modules on Python 3.12 to 3.14.

Two invariants hold:

- Semantic: a type parameter is local to the declaration that declares it. The effect types
  (`Effect`, `Computation`, `Reader`) name the context `R`, the error `E` and the value `T`; a
  decorator names the parameters of the callable it wraps `P`, and its return `R` or `T`.
- Behavioral: public core signatures are variance-correct and compose without manual remapping or
  casting.

The functional requirements are these:

- Each generic class, function and type alias declares its own type parameters with the
  type-parameter syntax of Python 3.12. No module declares a type variable with `TypeVar`, and no
  module holds type variables for others to import.
- Naming discipline: the effect types and `Result` use T, U and V for values and E and F for errors;
  a decorator names its wrapped return R or T; a protocol may name a parameter for its role, such as
  `SpecT`, `PlanT` and `ResultT`. A and B are reserved for theory.
- Variance is inferred by the type checker from the positions in which a parameter occurs, and no
  declaration states it.
- A decorator that keeps a signature declares a parameter specification, `**P`, in its type
  parameters. A decorator that changes the signature, such as `injectable`, is outside the rule.

Two assumptions hold: a static type checker is part of the core development workflow, and the core
APIs expose generic signatures to users and extensions.

Three things are non-goals: constraining external libraries or user code, mandating automated
rewrites of earlier code, and runtime validation of type variables.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- The project standard in [CONTRIBUTING.md](../../CONTRIBUTING.md) governs the type surface.
- The standard library `typing` is preferred, and core adds no extra typing library.
- Mature packages are preferred over bespoke frameworks, and the package manifest owns the
  dependency ranges and versions, which are referenced here rather than repeated.

## Decision

Each generic declares its own type parameters with the syntax of Python 3.12, under the naming
conventions below, and the type checker infers their variance. The core holds no registry of type
variables.

The design guarantees the invariants as follows:

| Invariant                       | How the design guarantees it                               |
| ------------------------------- | ---------------------------------------------------------- |
| Names local to a declaration    | Each declaration declares the parameters that it uses      |
| Variance soundness              | The type checker infers variance from each parameter's use |
| Composability without remapping | A parameter is bound by the declaration that uses it       |

In the effect types R names the context, T the value and E the error; U and V name mapped values
and F a mapped error. A decorator names the wrapped callable's parameters P and its return R or T,
and a dependency key is K. A and B are reserved for theoretical laws and must not appear in a public
API signature. A parameter that occurs in both an input and an output position is inferred
invariant; one that occurs only as a return type, such as `ResultT` of `PlanRunner`, is inferred
covariant.

The error parameter is unbound. `Result[E, T]` accepts any error value, and a function that
captures exceptions states the bound where it captures, as `safe` does with `F: Exception`.

The decision follows two derivations. A parameter of the type-parameter syntax is scoped to its
declaration, so a shared variable adds an import and no guarantee, and the naming rule carries the
shared meaning instead. Inferred variance is computed from the positions that the rule for mixed
positions names, so the type checker applies that rule and no declaration restates it. The
[appendix](dr-0009-type-variable-management/appendix.md) holds the naming table and the variance
reasoning.

## Alternatives Rejected

The record weighs three alternatives:

| Option                       | Assessment                                                 | Outcome     |
| ---------------------------- | ---------------------------------------------------------- | ----------- |
| A registry of type variables | Two bindings of one name beside the type-parameter syntax  | Withdrawn   |
| Covariance by default        | Unsound for mixed positions                                | Not adopted |
| `TypeVar` declarations       | Superseded by the type-parameter syntax of the floor, 3.12 | Not adopted |

The registry was the selected approach until 2026-12-01. It gave each name one binding across
modules, but a declaration in the type-parameter syntax binds its own parameters: once the core's
generics used that syntax, a registry name and a declaration's parameter of the same name were two
bindings, the drift the registry was meant to prevent. 0.5.0 removes the registry and its last
importers. Covariance by default offers a simpler mental model for success types, and is unsound
when a parameter occurs in both positions. `TypeVar` declarations state variance by hand and sit
apart from the declaration that uses them.

## Consequences and Boundary

The decision has three advantages, and one cost: the naming rule is kept by review.

The advantages:

- Stable semantics: a name means the same kind of parameter across the core modules.
- Local declarations: a generic's parameters stand in its own signature, with no import.
- Lower review cost: the naming convention encodes intent and reduces ambiguity.

It carries one risk:

| Risk                 | Impact             | Level  | Mitigation                                        |
| -------------------- | ------------------ | ------ | ------------------------------------------------- |
| Misuse of covariance | Unsound signatures | Medium | Variance inferred and checked by the type checker |

The boundary of the record:

- The naming and variance rules are authoritative in the core. An extension declares its own
  parameters under the same rules.
- The record does not constrain external libraries or user code, and it does not mandate an
  automated rewrite.
- A type parameter is bound by its declaration. Two declarations that both name `E` have separate
  parameters, and they compose because a parameter is substituted at each use, not because they
  share a binding.
- If a type parameter occurs in both an input (negative) and an output (positive) position in the
  same public type, only invariance preserves substitution safety, and the type checker infers it.
  Covariance is inferred only for a parameter that is never an input.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the declarations: each generic in the core declares its parameters in its own
signature, for example `Result[E, T]` in
[`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py), and
[`ruff.toml`](../../.config/checks/ruff/ruff.toml) targets `py312` with the `UP` rule family, which
includes the upgrades to the type-parameter syntax.

Checked on 2026-12-01, the code stands against the decision as follows:

- No module under `packages/` declares a type variable with `TypeVar`, and none imports
  `di_effect_core.types`, which 0.5.0 removes.
- `Result[E, T]` declares no bound for `E`, and a test builds a failure from a string. The bound
  `F: Exception` stands on `safe` in `result/safe.py`.
- `SpecCompiler[SpecT, PlanT]` and `PlanRunner[PlanT, ResultT]` in `compiler/spec_plan.py` state no
  variance; the `_co` variables of the earlier code are gone.
- Decorators that keep a signature declare `**P`, for example `safe[F: Exception, **P, T]` in
  `result/safe.py` and `cached[**P, R]` in `runtime/cache.py`, where `R` is the return type.
  `Injector.register` declares `K: DepKeyInput`. The name `ParamSpec` in `markers/spec.py` is
  a local marker class, not the typing construct.

The record ruled a registry module, `di_effect_core.types`, from 2026-01-21 until 2026-12-01. Its
original appendix bound `E` and `E_contra` to `Exception`, while the code left them unbound; the
registry, its tables and that bound left the record together.

Related records: [DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport
boundary and [DR-0023](dr-0023-result-type-definition.md), which depends on this type variable
policy. External references are PEP 483, PEP 484 and the Python `typing` documentation.

Revisit if a public type needs a variance that the type checker cannot infer from the positions of
its parameters, or a name of the naming rule comes to mean two kinds of parameter.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                                  |
| ------- | ---------- | --------- | ----------------------------------------------------------------------- |
| 3.7     | 2026-12-01 | Amended   | Type-parameter syntax; registry withdrawn; variance inferred; E unbound |
| 3.6     | 2026-02-28 | Amended   | Doc maintenance: update the Result import paths                         |
| 3.5     | 2026-01-26 | Clarified | R as dependency or context; the Reader wording is gone                  |
| 1.0     | 2026-01-21 | Accepted  | Initial policy draft                                                    |
