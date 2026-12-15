---
subject: di-effect:decision:dr-0025
role: decision
state: canonical
relations:
  current_owner:
    - ../../packages/di-effect-core/src/di_effect_core/optional/core.py
decision_id: DR-0025
decision_status: accepted
owner: architecture-committee
date: 2026-01-24
decision_changed: 2026-12-01
record_reviewed: 2026-12-01
---

# DR-0025: Optional Dependency Resolution Policy

## Context

di-effect-core supports multiple optional capabilities: observability, backends, serde and
performance adapters. These features must not force hard dependencies at import time, and they must
stay discoverable, version-checked and observable when they are activated.

The core package holds its own implementations for exceptions, backend selection and serde. The
optional loader is a core module that coexists with them, and it replaces an earlier optional loader
that offered lazy imports, version validation, thread safety and hook integration.

The question is how the core resolves optional dependencies lazily while keeping the outcome
deterministic, the versions validated and the access thread-safe. Four invariants shape the answer:

- Lazy resolution: an optional package is not imported until its first access.
- Deterministic outcome: resolution is consistent after the first attempt.
- Explicit error boundary: a missing or incompatible dependency raises `DependencyError`.
- Thread safety: concurrent access results in a single import attempt.

The record also requires these properties:

- An `optional(name, spec=None, import_path=None)` call that returns a proxy object.
- A proxy with `.available`, `.version`, `.require(feature='')` and context-manager support.
- `optional_available(optional_proxy, override=None)` as the single availability check.
- `require_optional(optional_proxy, feature, label, module=None)` for consistent optional import
  handling.
- Version validation with PEP 440 specifiers and the standard-library `importlib.metadata` module.
- A bounded LRU cache for version lookup, so metadata is not read repeatedly.
- Errors surfaced only as `DependencyError` in
  [`exceptions/resolution/optional.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/optional.py).
- Optional adapters that state their mapping for scope and error boundary.

It rests on three assumptions:

- `DependencyError` is the canonical error type.
- `importlib.metadata` provides the version lookup.
- `lazy-object-proxy` and `packaging` are core dependencies.

The record sets these constraints of its own:

- pluggy, packaging and lazy-object-proxy are allowed in core.
- Reuse mature packages and write no bespoke framework.
- Version lookup uses `importlib.metadata`, and version validation uses `packaging.SpecifierSet`.
- The module imports no optional package at import time.
- Optional dependency failures are framework exceptions
  ([DR-0028](dr-0028-error-channel-policy.md)).

Other owners set the remaining constraints, and this record refers to them without restating them:

- Python 3.12 is the runtime floor, and the code also runs on Python 3.13 and 3.14. The
  [package manifest](../../packages/di-effect-core/pyproject.toml) declares the range under
  `requires-python`, and [`noxfile.py`](../../noxfile.py) runs the tests on the three interpreters.
- Standard-library APIs are imported directly, and optional third-party packages stay behind the
  optional-dependency helpers ([DR-0032](dr-0032-python-portability-boundary.md),
  [DR-0008](dr-0008-backports-integration.md)).
- Simple value objects use [`attrs.frozen`](https://www.attrs.org/en/stable/api.html), never
  dataclasses. [CONTRIBUTING.md](../../CONTRIBUTING.md) holds the engineering conventions.
- The package manifests own the dependency ranges and the extras.
- The official extensions are listed in [DR-0020](dr-0020-enterprise-architecture.md).

The boundary of the record:

- Its scope is the optional dependency resolution module of
  [di-effect-core](../../packages/di-effect-core/README.md). The module is part of the core and may
  depend on pluggy, packaging and lazy-object-proxy.
- No auto-installation of a missing package, and no network resolution or index lookup.
- No cross-process cache and no hot reload of dependencies.
- No replacement of package managers or extras management.
- The record sets no performance budget. The [benchmark guide](../guides/perf/benchmarks.md) holds
  the performance targets.

## Decision

`di_effect_core.optional.core` stays hook-free and provides lazy access with version validation.
Gate an optional feature with `optional()` and an extra, and keep the core import-safe when a
dependency is missing.

Each invariant has one guarantee:

| Invariant               | Guarantee                                       |
| ----------------------- | ----------------------------------------------- |
| Lazy resolution         | The proxy defers the import to the first access |
| Deterministic outcome   | One resolution per optional instance            |
| Explicit error boundary | `DependencyError` on use                        |
| Thread safety           | A lock and an event gate one import             |

Each public surface has one behavior:

| Surface                   | Behavior                                                                |
| ------------------------- | ----------------------------------------------------------------------- |
| `optional(...)`           | Returns a proxy bound to an internal resolution state                   |
| `optional_available(...)` | Returns availability, with an optional override                         |
| `require_optional(...)`   | Returns the module, or raises `DependencyError` with a normalized error |
| `.available`              | A boolean, resolved after the first access                              |
| `.version`                | The installed version string or None                                    |
| `.require()`              | Returns the module, or raises `DependencyError` with the feature        |
| Context manager           | Entering it requires the dependency and raises when it is missing       |

Each dependency has one use:

| Dependency                                                                        | Use                     |
| --------------------------------------------------------------------------------- | ----------------------- |
| `lazy_object_proxy.Proxy`                                                         | Transparent lazy proxy  |
| `packaging.specifiers`                                                            | PEP 440 validation      |
| [`importlib.metadata`](https://docs.python.org/3/library/importlib.metadata.html) | Metadata version lookup |
| `DependencyError`                                                                 | Dependency error type   |

An adapter that resolves an optional dependency meets four conditions:

1. It maps the external resource to a dependency key explicitly.
2. It declares its lifecycle expectation: singleton, request or session.
3. Operational failures raise core exceptions, and business failures use a Result.
4. Its optional dependencies are lazy and version-checked at first use.

Two further rules follow:

- An invalid specifier is treated as no specifier, so the loader degrades gracefully.
- The resolution state holds the module, the version and the error metadata.

The core emits no resolution event: no plugin reads one. A plugin that needs one revisits this
record.

The proxy prints its name, its specifier, its status and its version in its representation. Use
`optional()` for features that not every deployment needs, prefer `.require()` where a code path
must fail fast, use `optional_available()` for graceful fallback, use `require_optional()` in
adapters to normalize error handling and support a module override, and use `import_path` when the
import name differs from the distribution name.

Orchestration adapters follow the extension adapter contract, and the pipeline policy registry in
[`registry.toml`](../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)
follows the pipeline specification.

The selected form keeps parity with the prior loader and gives clear ergonomics and observable
outcomes. It adds dependencies to the core, which the policy allows.

## Alternatives Rejected

The record weighed four other forms and adopted none.

| Option                              | In its favor                           | Why it was rejected                                                                                                 |
| ----------------------------------- | -------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| No optional loader in core          | Minimal abstraction                    | It forces try and except at every call site, with repetitive code, inconsistent error handling and no observability |
| Manual try and except at call sites | Minimal abstraction                    | Repetitive code, inconsistent error handling, no observability                                                      |
| Eager imports with feature flags    | Simpler implementation                 | It breaks lazy resolution and increases startup failures                                                            |
| Custom proxy implementation         | The record states nothing in its favor | More maintenance, and a less battle-tested proxy                                                                    |

The record names no other alternative.

## Consequences and Boundary

The decision has three advantages:

- Consistent optional dependency behavior across the core.
- Version validation built in.
- Lazy loading, which avoids import-time failures.

It carries two risks:

| Risk                         | Impact                     | Level  | Mitigation                                  |
| ---------------------------- | -------------------------- | ------ | ------------------------------------------- |
| Dependency surface increases | Larger core dependency set | Medium | Allowed by policy; documented in the extras |
| Confusing proxy semantics    | Harder debugging for users | Low    | Clear representations and error messages    |

The record also sets three acceptance conditions:

1. `di_effect_core.optional.core` imports on every supported Python version.
2. `.available` and `.require()` behave as stated for a missing and for an installed dependency.
3. A version mismatch error names the installed and the required version.

For compatibility, version lookup keeps using `importlib.metadata`, validation keeps using
`packaging.SpecifierSet`, error semantics stay aligned with `DependencyError`, and the API keeps
parity with the prior optional loader to ease migration.

## Evidence and Revisit

The kept owners of these facts are:

- The loader: `optional`, `optional_available`, `require_optional` and `OptionalResolveEvent` in
  [`optional/core.py`](../../packages/di-effect-core/src/di_effect_core/optional/core.py).
- The error type: `DependencyError` in
  [`exceptions/resolution/optional.py`](../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/optional.py).
- The tests: `test_optional_extended.py` and `test_optional_extras.py`, under
  `tests/unit/di_effect_core/`.

Checked on 2026-11-15, the code stands against the decision as follows:

- `optional/core.py` imports `functools`, `importlib`, `importlib.metadata`, `threading`, attrs,
  `lazy_object_proxy.Proxy` and `packaging` at module level. None of those is an optional package,
  so the import-time boundary holds. The loader imports the target distribution inside the proxy
  factory on first access.
- The proxy is a `lazy_object_proxy.Proxy` built by `_make_proxy`. It exposes `available`,
  `version`, `require` and `__enter__`, and its representation is `_optional_repr`.
- Version lookup is `_get_version`, decorated with `functools.lru_cache` at 256 entries, and it
  reads `importlib.metadata.version`. Validation uses `packaging.specifiers.SpecifierSet`.
  `_parse_spec` returns None for an invalid specifier, so the dependency resolves without a version
  constraint.
- Thread safety rests on a `threading.Lock` and a `threading.Event` in `_State`, and on the
  `importing` flag that lets one thread import while others wait on the event.
- Read on 2026-12-01: `optional()` also accepts an `on_resolve` callback, which no package passes
  and which no condition of this record covers. `_emit_on_resolve` calls it after the state is
  final, inside `contained` of `hooks/core.py`, which logs at warning level what it raises.
- Package code reaches the loader through
  [`optional/dependencies.py`](../../packages/di-effect-core/src/di_effect_core/optional/dependencies.py),
  which builds a proxy from an `OptionalDependencyDescriptor` with `optional`.
- A probe resolved an installed module, a missing distribution and a version mismatch. The missing
  distribution gave `.available` false and a `DependencyError` from `.require('feature-x')`; the
  version mismatch raised a `DependencyError` whose context held `installed` and `required`; an
  invalid specifier left the dependency available; the context manager returned the module;
  `require_optional` returned the module override without an import; and a missing proxy is falsy.
- The adapter contract maps the extension adapter of `di_effect_data` and the pipeline policy
  registry. The registry file exists; this record states its rule and leaves both to the pipeline
  specification.

The original record carried one sketch, an optional loader example. Its imports and claims hold
today, so the sketch moved to the [appendix](dr-0025-optional-dependencies/appendix.md) with the
import line adjusted to the kept module path.

Related records: [DR-0007](dr-0007-exceptions-implementation.md) for the exception hierarchy,
[DR-0008](dr-0008-backports-integration.md) for the retired backport boundary,
[DR-0030](dr-0030-dependency-key-policy.md) for the dependency key policy,
[DR-0032](dr-0032-python-portability-boundary.md) for the runtime boundary,
[DR-0011](dr-0011-observability-strategy.md) for the observability strategy,
[DR-0020](dr-0020-enterprise-architecture.md) for the extension layout,
[DR-0027](dr-0027-hook-contracts.md) for the hook contracts and
[DR-0028](dr-0028-error-channel-policy.md) for the error channel policy. The libraries are
[pluggy](https://pypi.org/project/pluggy/), [packaging](https://pypi.org/project/packaging/) and
[lazy-object-proxy](https://pypi.org/project/lazy-object-proxy/).

Revisit if lazy optional access or version checking requires hook side effects in the core path, or
if a plugin needs a resolution event.

Retire only when the declared current owner preserves the selected choice, rejected alternatives,
consequences, and this review trigger, and no remaining consumer needs this record as its unique
rationale.

The Architecture Committee and the Tech Lead took the decision, with priority P1. The record changed
as follows:

| Version | Date       | Class     | Change                                                                          |
| ------- | ---------- | --------- | ------------------------------------------------------------------------------- |
| 1.6     | 2026-12-01 | Amended   | The hook adapter, the observability invariant and the telemetry condition leave |
| 1.5     | 2026-02-18 | Clarified | Align the optional module paths with `optional.core` and the hooks adapter      |
| 1.4     | 2026-02-01 | Amended   | Add the `require_optional()` helper for consistent import handling              |
| 1.3     | 2026-01-29 | Amended   | Add `optional_available()` for the availability check                           |
| 1.2     | 2026-01-28 | Amended   | Use the feature-oriented metadata module for optional dependencies              |
| 1.0     | 2026-01-24 | Accepted  | Initial version with the optional loader core                                   |
