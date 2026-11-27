---
subject: di-effect:decision:dr-0009
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/types.py
decision_id: DR-0009
decision_status: accepted
owner: architecture-committee
date: 2026-01-26
decision_changed: 2026-02-28
record_reviewed: 2026-11-15
---

# DR-0009: Type Variable Management

## Context

di-effect-core relies on algebraic types and effect composition to keep error handling and
computation paths predictable over long time horizons. Type variables are the abstraction that makes
these types composable and mechanically checkable.

Historically, type variables were defined separately in each module. That introduced semantic
drift, variance mismatches and inference failures, which in an enterprise setting become slower
review cycles, fragile integrations and ambiguous type intent. A single governance model is needed.

The record governs the core type variable definitions and naming rules of di-effect-core. User code
and plugins are out of scope. No dual-path dependency exists for this: enforcement is through review
and type-checking policy, and runtime backport wrappers are retired. The record asks its readers to
start from first principles rather than from existing code.

The core question is how type variable definitions stay variance-correct, composable and stable
across the core modules on Python 3.12 to 3.14.

Two invariants hold:

- Semantic: the same conceptual parameter maps to the same type variable binding across all core
  modules, which is parametricity and representation independence.
- Behavioral: public core signatures are variance-correct and compose without manual remapping or
  casting.

The functional requirements are these:

- An authority registry defines the core type variables once, and core modules import them directly,
  with no local redefinition and no renamed forwarding alias.
- Core and user code import the type variables from `di_effect_core.types`. The package root does not
  provide forwarding aliases.
- Naming discipline: public APIs use T, U and V for values and E and F for errors. A and B are
  reserved for theory.
- Variance discipline: a type variable that appears in both positive and negative positions stays
  invariant.
- Contravariant inputs use the `_contra` suffix for callback inputs only, never for a public data
  structure.
- Promotion rule: a local type variable used across three or more core modules is promoted to the
  registry.
- A module-local type variable is permitted when it does not shadow a registry name.
- Decorator signatures use `ParamSpec` and `Concatenate` from the standard library. `ParamSpec` is
  local-only and is not part of the core registry.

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

The selected approach is a core type variable registry with strict naming and variance rules, and
module-local type variables governed by the Rule of Three.

The design guarantees the invariants as follows:

| Invariant                       | How the design guarantees it                                            |
| ------------------------------- | ----------------------------------------------------------------------- |
| Parametricity across modules    | A single registry holds the core type variables                         |
| Variance soundness              | Invariance for mixed positions, contravariance only for callback inputs |
| Composability without remapping | Naming and promotion rules prevent binding drift                        |

The authority is the module `di_effect_core.types` with R, E, T, `E_contra` and `T_contra`;
module-local mapping names such as U, V and F carry clear intent in a combinator without polluting
the registry; and a read-only view is a local covariant protocol, which gives safe covariance
without changing core invariance.

A and B are reserved for theoretical laws and must not appear in a public API signature. A read-only
covariant protocol is allowed only as a local view and must not shadow a registry name. The registry
module is the only authority for core type variables.

The decision follows three derivations. Parametricity across modules leads to the single registry.
Mixed variance positions lead to invariant core type variables. The composability requirement bans A
and B from APIs and adopts the T, U, V, E and F names.

A type parameter enters the registry when three or more modules use it. Otherwise it stays local,
and a local type variable that appears in both variance positions stays invariant.

## Alternatives Rejected

The record weighs three alternatives:

| Option                     | Assessment                                | Outcome     |
| -------------------------- | ----------------------------------------- | ----------- |
| Distributed type variables | High drift and low composability          | Not adopted |
| Covariance by default      | Unsound for mixed positions               | Not adopted |
| PEP 695 syntax             | Not supported in the compatibility window | Not adopted |

The rationale gives each reason. Distributed type variables offer local freedom and minimal
upfront governance, against semantic drift, variance mismatches and broken cross-module
composition. Covariance by default offers a simpler mental model for success types, and is unsound
when a type variable appears in both positions. PEP 695 syntax reads more cleanly, and the record
states that it is not available in the Python 3.12 to 3.14 support window.

The statement that PEP 695 is unavailable is false of the code today; see Evidence and Revisit.

## Consequences and Boundary

The decision has three advantages, and one cost the record states with the selected option: the
single registry requires discipline and periodic governance. The risk table keeps that cost as a
row.

The advantages:

- Stable semantics: type meanings are consistent across the core modules.
- Predictable inference: a type checker sees a single binding per concept.
- Lower review cost: the naming convention encodes intent and reduces ambiguity.

It carries three risks:

| Risk                 | Impact                      | Level  | Mitigation                                   |
| -------------------- | --------------------------- | ------ | -------------------------------------------- |
| Migration friction   | Inconsistent existing usage | Medium | Phase-in policy and a review checklist       |
| Over-centralization  | Slower local iteration      | Low    | The Rule of Three for promotion              |
| Governance cost      | The registry needs upkeep   | Low    | A periodic governance review of the registry |
| Misuse of covariance | Unsound signatures          | Medium | Covariance only in local read-only protocols |

The boundary of the record:

- The registry and its rules are authoritative in the core. An extension may define a local type
  variable but cannot shadow a core name.
- The record does not constrain external libraries or user code, and it does not mandate an
  automated rewrite.
- Type variable identity is the binding, not the name. Two modules that each declare a type
  variable called E create different bindings even though the names match, which breaks
  cross-module composition and violates the parametricity invariant. That is the reason the single
  registry exists.
- If a type variable appears in both an input (negative) and an output (positive) position in the
  same public type, only invariance preserves substitution safety. Covariance is permitted only for
  a read-only view that never accepts the type variable as an input.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the registry. `di_effect_core/types.py` declares R, E, T, K, `KType`, `KName`,
`E_contra` and `T_contra`, and every other core module imports the shared names or declares its own
local variables. The package root holds no code, so it provides no forwarding alias.

Checked on 2026-11-15, the code stands against the decision as follows:

- `R`, `E` and `T` are invariant type variables, and `E_contra` and `T_contra` are the only
  contravariant ones in the module.
- The registry declares three more names than the record lists: `K` bound to `DepKey`, `KType`
  bound to `TypeKey` and `KName` bound to `NameKey`. The record's naming table already reserves
  K, KType and KName for dependency keys, so the code matches the rule; the object table simply
  lists five names.
- No declaration of `E` carries a bound of `Exception`. The record's original appendix and its
  table said `E` and `E_contra` are bound to `Exception`; in the code they are unbound, and
  a bare type variable is the whole declaration. The record's error typing holds by convention, not
  by the type variable's bound.
- The record's table assigns `T_co` and `E_co` to read-only views. No module declares either name;
  a tracked-tree search finds nothing, and the same search finds `PlanT_co` and `ResultT_co` in
  `compiler/spec_plan.py`.
- Covariant type variables do exist in the core, as `PlanT_co` and `ResultT_co` in
  `compiler/spec_plan.py`, and they appear in the public `SpecCompiler` and `PlanRunner` protocols.
  The record permits covariance only in local read-only views; these two are module-local, and they
  power protocols rather than registry entries: they are module-local covariant variables, not
  registry entries, and the code does not use the names the record reserves for views.
- The code uses PEP 695 syntax in 35 declarations under `packages/di-effect-core/src` and two under
  `packages/di-effect-stdlib/src` (a class or function with a bracketed type-parameter list), and
  Ruff runs with the `UP` rule family, which includes the PEP 695 upgrades. The record's rule
  against PEP 695 syntax and its rationale that the syntax is unavailable in the window are false
  of the code today; the syntax is available from Python 3.12. The record states this as a
  difference rather than a repair.
- `ParamSpec` from the standard library and `Concatenate` are not used in any package (a
  tracked-tree search finds neither; the same search finds `TypeVar` imports in many modules). The
  name `ParamSpec` in `markers/spec.py` is a local marker class, not the typing construct.
- No module repeats a registry name in the classic assignment form: a tracked-tree search for
  `R`, `E`, `T`, `E_contra` or `T_contra` declared with `TypeVar` outside `types.py` finds nothing,
  and the same search finds the declarations in `types.py`. A PEP 695 declaration does bind its own
  parameters, and that is a live difference: 23 class or function declarations under
  `packages/di-effect-core/src` declare R, E or T in their type-parameter list, among them the
  `Result` class in `result/base.py` and the `Computation` class in `computation/core.py`.
  A probe shows that `Result.__type_params__[0] is types.E` is false and
  `Computation.__type_params__[0] is types.R` is false, so these are separate bindings from the
  registry's. The registry rule therefore holds for the classic form and for imports, not for a
  PEP 695 declaration's own parameters.

The record's original appendix held two prototype code blocks: the registry module with R, E bound
to `Exception`, T, `E_contra` bound to `Exception` and `T_contra`, plus an `__all__` list, and a
`map_result` example with local U and F. The code differs: `E` and `E_contra` are unbound, the
module defines no `__all__` (CONTRIBUTING.md item 3 forbids it), and the registry also declares K,
`KType` and `KName`. Both blocks were dropped. The appendix page keeps the registry table, the
naming table and the variance reasoning as prose, with the binding corrected to the code.

Related records: [DR-0008](dr-0008-backports-integration.md) for the retired runtime-backport
boundary and [DR-0023](dr-0023-result-type-definition.md), which depends on this type variable
policy. External references are PEP 483, PEP 484 and the Python `typing` documentation.

Revisit if the public type surface needs a variance relation that the canonical registry and local
read-only protocols cannot express without duplicate identities.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record changed
as follows:

| Version | Date       | Class     | Change                                                 |
| ------- | ---------- | --------- | ------------------------------------------------------ |
| 3.6     | 2026-02-28 | Amended   | Doc maintenance: update the Result import paths        |
| 3.5     | 2026-01-26 | Clarified | R as dependency or context; the Reader wording is gone |
| 1.0     | 2026-01-21 | Accepted  | Initial policy draft                                   |
