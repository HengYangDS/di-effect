---
subject: di-effect:decision:dr-0006
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/factory.py
decision_id: DR-0006
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-01-29
record_reviewed: 2026-11-15
---

# DR-0006: Constructor Injection Strategy

## Context

Injection must balance an explicit dependency declaration with usability. Hidden injection reduces
testability and type clarity. Constructor injection keeps dependencies explicit and alignable with
static type checking, which long-term maintainability requires.

The record defines the core injection strategy for
[di-effect-core](../../packages/di-effect-core/README.md). User construction flows may differ.
Dependencies are explicit in constructors, and registration is a separate concern.

The core question is how the framework can enforce explicit dependencies without excessive
boilerplate.

Two invariants hold:

- Explicitness: dependencies are visible in the constructor signature.
- Testability: an object can be instantiated with explicit inputs.

The functional requirements are these:

- Type checkers can infer dependencies from signatures.
- Injection aligns with the registration mechanism.
- There is no runtime reflection beyond the construction that is required.
- Helpers that generate callables preserve the signature, through makefun or wrapt.
- A registered provider signature matches the target constructor signature.
- `inspect.signature` is captured once at registration and the metadata is reused.
- Dependency inference rejects private and dunder parameters and varargs.
- Explicit registration helpers reduce application boilerplate without hiding a dependency.

Three assumptions hold: constructor parameters are annotated, providers are registered through
decorators or explicit calls, and provider signatures do not mutate at runtime.

Four things are non-goals in the core: field and property injection, a service locator, a runtime
wiring DSL, and implicit discovery through scanning or magic registration. Application code stays
explicit.

The record sets no performance budget of its own. Targets are centralized in the
[benchmark guide](../guides/perf/benchmarks.md), and this record names which budgets apply.

The constraints are these:

- Public APIs are typed.
- Core objects favor `attrs.frozen` where appropriate ([DR-0001](dr-0001-immutability.md)).
- Core type variables follow [DR-0009](dr-0009-type-variable-management.md).
- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Every package
  manifest declares the range under `requires-python`, and [`noxfile.py`](../../noxfile.py) runs
  the tests on the three interpreters.
- Typing names come from the standard library. Runtime backport wrappers are retired, and a future
  typing backport needs a new governed Python portability contract
  ([DR-0032](dr-0032-python-portability-boundary.md)).
- Simple value objects use `attrs.frozen`, never dataclasses.
  [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the convention.
- Signature-safe helpers use makefun or wrapt, declared in the package manifest.
- Curated dependencies are allowed. Zero dependencies is not a goal.
- Only explicit constructors and callables are inspected. Dependencies are never inferred from
  magic or private names.
- The package manifest owns the dependency ranges and versions, and they are referenced here rather
  than repeated.

## Decision

The selected approach is constructor injection with explicit registration hooks. Dependencies
appear as constructor parameters, and manual construction uses the same signature, so a test can
build the object directly.

The rules that follow:

- Constructor injection serves every core service.
- When boilerplate grows, the registration helpers improve. Dependencies are not hidden instead.
- Explicit registration packs and typed configuration adapters keep application code small, and no
  facade is introduced.
- Explicitness leads to constructor injection. Testability rules out a service locator and hidden
  dependencies.

The design is bounded by one bridge: provider registration is the only path by which a user
constructor enters the core, and the core never inspects a user object outside registration.

## Alternatives Rejected

The record rejects two alternatives:

| Option             | Assessment          | Outcome     |
| ------------------ | ------------------- | ----------- |
| Service locator    | Hidden dependencies | Not adopted |
| Property injection | Breaks immutability | Not adopted |

The rationale adds that a service locator has low boilerplate as its strength, against hidden
dependencies and weak testability. Constructor injection has explicit dependencies and strong static
typing as its strengths, at the cost of more verbose signatures. The record gives no separate reason
for rejecting property injection beyond the immutability break it names in the table.

## Consequences and Boundary

The decision has two advantages:

- Clarity: dependencies are explicit and reviewable.
- Testing: a unit test can construct the object directly.

It carries two risks:

| Risk                     | Impact            | Level  | Mitigation                          |
| ------------------------ | ----------------- | ------ | ----------------------------------- |
| Boilerplate growth       | Larger signatures | Medium | Registration helpers and examples   |
| Implicit injection creep | Reduced clarity   | Medium | Code review and documentation rules |

The boundary of the record:

- Only constructor injection is supported in the core. Field and property injection, a service
  locator and a runtime wiring DSL stay out.
- Implicit discovery stays out of the core: no scan and no magic registration, and application code
  stays explicit.
- Dependencies are not inferred from private or magic names.
- Core objects that hold data are `attrs.frozen` where appropriate, and the record assesses
  property injection as breaking immutability.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the targets.

## Evidence and Revisit

The code owns the injection path. `Injector` in
[`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py)
registers a provider under a dependency key and resolves the call in
[`injector/resolve_ops/factory.py`](../../packages/di-effect-core/src/di_effect_core/injector/resolve_ops/factory.py),
which reads the provider's parameters, collects the injectable ones from annotations, resolves them
and calls the provider with them as keyword arguments. The markers `Inject`, `Param`, `Value` and
`ConfigKey` say how a parameter is filled, and
`computation/marker_contracts.py::infer_dependency_map` builds the same map for a computation.
`runtime/wrapping.py::wraps` prefers makefun, then wrapt, then `functools.wraps`, which is the
signature-preserving helper the record requires.

Checked on 2026-11-15, the code stands against the decision as follows:

- A probe shows that a provider with one `Inject[Service]` parameter yields the map
  `{'service': Service}` in both `infer_dependency_map` and the resolver's collector, so a
  dependency flows from an annotation to a resolve.
- An unannotated parameter is skipped, and so is a varargs or kwargs parameter. Neither becomes a
  dependency, which holds the record's rule for varargs.
- A parameter named with a leading underscore is **not** rejected: the probe yields
  `{'_hidden': Service}`, because the collector skips only `self` and `cls` and the varargs kinds.
  The record's rule that private and dunder parameters are rejected is not implemented. The
  boundary sentence says dependencies are never inferred from private or magic names, so the gap is
  real and is recorded here rather than repaired in code.
- Signature caching is partial. `computation/marker_contracts.py::cached_signature` caches
  `inspect.signature` per callable, and a probe confirms that two calls return the same object. The
  resolver's `_collect_dep_map` calls `inspect.signature` directly, so the registration path does
  not reuse that cache.
- The record's helper sketch calls `injector.register(typ, factory=factory, signature=sig)`. No
  `register` method accepts a `signature` argument: `Injector.register` takes a dependency key, a
  factory, a scope and an override flag, and reads the signature itself. The sketch was false of
  the code and was dropped.
- Two registration forms exist. `register(Service)` with the key and no factory returns the class
  itself, and `register()` with no key returns the decorator that registers the class it decorates;
  the probe confirms both returns.
- The dependency map is built once, when the factory is created: `build_provider_factory` and
  `build_ctor_factory` call `_collect_dep_map` before they return the factory, and the factory body
  only resolves the collected map. The signature read therefore happens once per registration and
  not once per call.
- No module names a service locator or property injection (a tracked-tree search over `packages`
  finds neither phrase; the same search finds `Inject[` in the markers, the computation and the
  adapters).
- The core declares six runtime dependencies, read from the `dependencies` list of
  `packages/di-effect-core/pyproject.toml`: attrs, packaging, pyrsistent, pluggy, lazy-object-proxy
  and cachetools. The record's position holds: zero dependencies is not a goal.

The record's original appendix also held a `provider` decorator built on `makefun.wraps` and the
registration helper above. Neither matches the code, so both were dropped, and the record keeps the
ruling and the wrapping owner names instead. The record's boundary diagram moved to the
[appendix](dr-0006-constructor-injection/appendix.md).

Related records: [DR-0005](dr-0005-scope-abstraction.md) for the Scope abstraction and
[DR-0009](dr-0009-type-variable-management.md) for type variable management.

Revisit if a real provider needs property or method injection that constructor injection and
explicit registration cannot represent without weakening type inspection.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class    | Change                                                 |
| ------- | ---------- | -------- | ------------------------------------------------------ |
| 2.3     | 2026-01-29 | Amended  | Reinforce app-layer minimization and dependency policy |
| 2.2     | 2026-01-26 | Amended  | Centralize ADR budget targets in the benchmark spec    |
| 1.0     | 2026-01-21 | Accepted | Initial constructor injection decision                 |
