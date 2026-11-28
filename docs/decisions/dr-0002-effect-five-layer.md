---
subject: di-effect:decision:dr-0002
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/runtime/effect.py
    - ../../packages/di-effect-core/src/di_effect_core/computation/core.py
    - ../../packages/di-effect-core/src/di_effect_core/registry/core.py
    - ../../packages/di-effect-core/src/di_effect_core/scope/manager.py
    - ../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
decision_id: DR-0002
decision_status: accepted
owner: architecture-committee
date: 2026-01-21
decision_changed: 2026-02-28
record_reviewed: 2026-11-15
---

# DR-0002: Five-Layer Effect Architecture

## Context

di-effect-core must balance formal functional-programming semantics with enterprise extension needs.
A single-layer design blends computation, dependency management and runtime concerns. Excessive
decomposition raises cognitive overhead for the same callers. The framework also needs a stable
layering that holds over a long lifetime, with clear ownership and testable boundaries.

The question is how the core should structure its layers so that pure composition keeps its
semantics while extension and runtime orchestration stay possible.

Three invariants shape the answer:

- Semantic separation: pure composition does not depend on runtime execution or on dependency
  injection state.
- Boundary clarity: each layer has a single responsibility, and no dependency cycle runs between
  layers.
- Deterministic composition: composition semantics stay the same whatever the runtime
  configuration.

The record also requires these properties:

- Layered responsibilities: computation semantics, dependency management and runtime execution
  are isolated.
- Type alignment: the R, E and T semantics match [DR-0009](dr-0009-type-variable-management.md)
  and [DR-0023](dr-0023-result-type-definition.md).
- Extension safety: observability and policy hooks do not pollute core composition.
- Testability: each layer can be tested on its own.
- Evolution: layer boundaries stay stable across major versions.
- Runtime isolation: the runtime layers respect Scope version binding and the retention policy of
  [DR-0001](dr-0001-immutability.md) and [DR-0005](dr-0005-scope-abstraction.md).
- Minimal application workflow: register, then resolve or run, then handle a Result or a framework
  exception, with no extension.
- Surface discipline: the default path uses the Registry and the Injector only, and optional
  features stay outside core flows.
- Dependency reuse: hooks and metadata reuse existing packages, `pluggy`, `attrs` and
  `pyrsistent`, instead of a custom framework.
- No duplication: the runtime layers reuse the registry, graph and Scope components instead of a
  parallel runtime stack.

The record assumes enterprise scale: several teams and long-lived deployments need strict
boundaries.

It sets two non-goals. It does not constrain the architecture of user business code. It does not add
core effect types; type expansion belongs to [DR-0003](dr-0003-effect-standardization.md).

Other owners set the constraints, and this record refers to them:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. Each package
  manifest declares the range under `requires-python`, and the session `tests` in
  [`noxfile.py`](../../noxfile.py) runs on the three interpreters. The job `verify` in
  [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) has a step named "Execute installed
  verification", which runs the full ETHOS host proof on the runners that
  [`.config/ci/verification.toml`](../../.config/ci/verification.toml) names. The workflow does not
  call the test suite itself.
- Typing names come from the standard library. Runtime backport wrappers are retired
  ([DR-0008](dr-0008-backports-integration.md)).
- Simple value objects are `attrs` classes with `attrs.frozen`, and no package imports
  `dataclasses`. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds that rule and the other engineering
  conventions.
- Core data structures are immutable ([DR-0001](dr-0001-immutability.md)), core type variables
  follow [DR-0009](dr-0009-type-variable-management.md), and Result follows
  [DR-0023](dr-0023-result-type-definition.md).
- Dependency ranges live in each package manifest and are pinned by `uv.lock`. Prefer the standard
  library and the admitted packages, and write no bespoke core framework.

## Decision

The core is organized in five layers, numbered 0 to 4, with one responsibility per layer. The
dependencies run downward only.

| Layer | Responsibility        | Core components                                    |
| ----- | --------------------- | -------------------------------------------------- |
| 0     | Type foundation       | `Result`                                           |
| 1     | Effect composition    | `Effect`                                           |
| 2     | Policy wrapper        | `Computation`                                      |
| 3     | Dependency management | `Registry`, registration, `ScopeManager`           |
| 4     | Runtime execution     | `Injector`, with its executor, resolver and scopes |

Each invariant maps to one structural choice:

| Invariant                 | How the design guarantees it                                    |
| ------------------------- | --------------------------------------------------------------- |
| Semantic separation       | Layers 0 to 2 define composition only; runtime is Layer 3 and 4 |
| Boundary clarity          | Each layer maps to a single responsibility                      |
| Deterministic composition | Composition does not depend on runtime execution                |

Five properties of the layering follow:

- Functor and monad laws are a Layer 1 capability, not a layer of their own.
- The core type set belongs to [DR-0003](dr-0003-effect-standardization.md); the table above is a
  layering view.
- `Computation` carries metadata and policy hooks but does not execute.
- Runtime orchestration stays isolated from pure composition.
- The runtime layers enforce Scope version binding and avoid mixed-version instances.

The split between `Effect` and `Computation` answers a difference between two kinds of dependency.
An `Effect` accepts a structural context, such as a Protocol, a tuple or a union, which suits
static composition and type checking. The registry resolves nominal classes at run time and cannot
resolve an arbitrary structural type. `Computation` bridges the gap: its `dep` map enumerates the
concrete parameter targets, which keeps runtime resolution deterministic while the effect keeps its
type-level expressiveness.

The design derives from the invariants in three steps. Semantic separation places runtime concerns
outside Layers 0 to 2. Extension safety isolates metadata and policies in Layer 2. Runtime
orchestration places dependency management and execution in Layers 3 and 4.

The isolation mechanism is the same at each step: the core layers define semantics, the runtime
layers execute them, and user code stays unconstrained. The
[appendix](dr-0002-effect-five-layer/appendix.md) holds the selection tree and the boundary
diagram.

## Alternatives Rejected

The record weighed three alternatives and adopted none.

| Option                        | Assessment                                | Conclusion  |
| ----------------------------- | ----------------------------------------- | ----------- |
| Single-layer core             | Simple, with tight coupling               | Not adopted |
| Three-layer model             | Lower learning cost but weaker boundaries | Not adopted |
| Business-layered architecture | Outside the scope of the core framework   | Not adopted |

The record names two rejected designs with their strengths and constraints. A single-layer core has
fewer concepts to learn, and its coupling of semantics and runtime makes testing and extension
harder. The five-layer architecture was selected for its clear boundaries, stable semantics and
isolated extension points. Its constraint is a higher initial learning cost, which documentation and
examples mitigate.

For the three-layer model and the business-layered alternative the record gives the assessment in
the table and nothing more.

## Consequences and Boundary

The decision has three advantages:

- Clear responsibilities: less coupling between semantics and runtime.
- Testability: each layer can be validated on its own.
- Evolvability: a new feature can target Layer 2 or Layer 4 without breaking core semantics.

It carries three risks:

| Risk                 | Impact             | Level  | Mitigation                             |
| -------------------- | ------------------ | ------ | -------------------------------------- |
| Higher learning cost | Slower onboarding  | Medium | Layered examples and documentation     |
| Boundary misuse      | Semantic drift     | Medium | Review checklist and cross-references  |
| Over-engineering     | Excess abstraction | Low    | The rule of three for new abstractions |

The record sets three acceptance conditions for the implementation:

1. Public type signatures match [DR-0009](dr-0009-type-variable-management.md) and
   [DR-0023](dr-0023-result-type-definition.md).
2. A computation extension does not alter Effect semantics.
3. Core examples cover the minimal paths of Layers 0 to 4.

The boundary of the record: it defines the layered architecture from the type foundation to runtime
execution, business code and plugins are out of scope, and it applies to
[di-effect-core](../../packages/di-effect-core/README.md).

The record sets no performance budget; the [benchmark guide](../guides/perf/benchmarks.md) owns the
performance targets.

## Evidence and Revisit

The code owns the layer map:

- Layer 0 is [`result/base.py`](../../packages/di-effect-core/src/di_effect_core/result/base.py).
- Layer 1 is [`runtime/effect.py`](../../packages/di-effect-core/src/di_effect_core/runtime/effect.py),
  a frozen class over one callable field, `_fn`, whose `run` returns the `Result` of the context
  function.
- Layer 2 is
  [`computation/core.py`](../../packages/di-effect-core/src/di_effect_core/computation/core.py).
- Layer 3 is [`registry/core.py`](../../packages/di-effect-core/src/di_effect_core/registry/core.py)
  with `registry/registration.py`, `registry/scope.py`, `registry/versions.py` and
  [`scope/manager.py`](../../packages/di-effect-core/src/di_effect_core/scope/manager.py).
- Layer 4 is
  [`injector/variants/core.py`](../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py).

The code stands against the decision as follows:

- The composition layers import no runtime layer. `runtime/effect.py` imports only
  `result/base.py`, and `computation/core.py` imports no module of `injector`, `registry` or
  `scope`.
- The layers are responsibilities, not subpackages. Checked on 2026-11-15, the map helper
  `runtime/maps/backend.py` sits in the same subpackage as the Layer 1 module and is imported by
  modules of four layers: `result/base.py`, `result/outcomes.py` and `result/combinators.py` in
  Layer 0, `computation/core.py` and `computation/marker_contracts.py` in Layer 2, `registry/core.py`,
  `registry/versions.py` and five modules of `scope` in Layer 3, and six modules of `injector` in
  Layer 4. `runtime/effect.py` does not import it. The helper itself imports one package module,
  `typing/dynamic.py`, and only for type checking.
- `Computation` has no run, execute or call method, so it does not execute.
- A probe composing an `Effect` against a string context returned the expected value, so the effect
  context stays structural. The `dep` map of a computation built from an annotated function held the
  parameter names and their targets.
- `ScopeContext.bind_version` accepts one registry version, returns the same context for that
  version and raises `ContractError` for another, so the code refuses a mixed-version instance where
  the ruling says avoid. `ScopeManager` holds the registry version of its registry snapshot.
- A probe registered a class, ran a computation that injects it and received a `Success`. A
  missing registration raised `DependencyNotFoundError`.

Two statements of the original record do not hold today:

- Layer 3 was written as the Registry, a Provider and the Scope. No class named `Provider` exists in
  the core package today. A registration holds a factory callable
  (`registry/registration.py::Registration`), and `Registry.register` takes the key, the factory, the
  scope and the override flag.
- The original constraint named a portability authority file and `tox.ini` as the owners of the
  Python lanes. The authority file left the repository on 2026-11-14 and `tox.ini` on 2026-11-15.
  The range under `requires-python` in
  [`packages/di-effect-core/pyproject.toml`](../../packages/di-effect-core/pyproject.toml) and the
  interpreter tuple in [`noxfile.py`](../../noxfile.py) now own them.

The original record also carried two Python sketches in its appendix. Both used constructors that
the kept code does not have, `Effect` with a keyword named `run` and `Computation` without its
`fn`, so they were dropped and the appendix keeps the two diagrams only.

Related records: [DR-0001](dr-0001-immutability.md) for immutability,
[DR-0003](dr-0003-effect-standardization.md) for the core type set,
[DR-0004](dr-0004-di-run-return.md) for the run return type,
[DR-0009](dr-0009-type-variable-management.md) for type variables,
[DR-0011](dr-0011-observability-strategy.md) for observability,
[DR-0013](dr-0013-progressive-compilation.md) for progressive compilation,
[DR-0022](dr-0022-operator-overloading.md) for operators and laws,
[DR-0023](dr-0023-result-type-definition.md) for Result and
[DR-0027](dr-0027-hook-contracts.md) for hook contracts.

Revisit if an accepted capability needs runtime execution inside a pure composition layer, or if a
dependency direction crosses the five-layer boundary.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P0. The record
changed as follows:

| Version | Date       | Class    | Change                                          |
| ------- | ---------- | -------- | ----------------------------------------------- |
| 3.5     | 2026-02-28 | Amended  | Doc maintenance: update Result import paths     |
| 3.4     | 2026-01-26 | Amended  | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Accepted | Initial three-layer concept                     |
