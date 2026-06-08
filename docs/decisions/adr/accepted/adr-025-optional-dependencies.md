---
id: ADR-025-optional-dependencies
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-24
decision_version: 1.5
decision_changed: 2026-02-18
record_reviewed: 2026-05-13
summary: Optional Dependency Resolution Policy
supersedes:
superseded_by:
links:
---

# ADR-025: Optional Dependency Resolution Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-24
- **Decision Version**: 1.5
- **Decision Change Date**: 2026-02-18
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Module / optional
  dependency management
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the optional dependency resolution module for
> di-effect-core; it is part of core and may depend on pluggy, packaging, and lazy-object-proxy.
>
> **Ops Note**: Dependency ranges and extras are SSOT in
> [`pyproject.toml`](../../../../pyproject.toml); hook contracts are defined in
> [ADR-027](adr-027-hook-contracts.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Gate optional features with `optional()` and extras; core must remain import-safe when
> dependencies are missing.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core supports multiple optional capabilities (observability, backends, serde, performance
adapters). These features should not force hard dependencies at import time, but must remain
discoverable, version-checked, and observable when activated.

The core package includes independent implementations for exceptions, backend selection, and serde;
the optional loader is a core module that coexists with these foundations.

The existing optional loader in prior code provides a strong baseline: lazy imports, version
validation, thread safety, and hook integration. di-effect-core will implement an independent module
with equivalent semantics, aligned with core exceptions and backend selection.

---

## Problem Statement

**Core Question**: How should di-effect-core resolve optional dependencies lazily while ensuring
deterministic behavior, version validation, thread safety, and observability?

### First-Principles Requirements - Invariants

- **Lazy resolution**: Optional packages are not imported until first access.
- **Deterministic outcome**: Resolution is consistent after the first attempt.
- **Explicit error boundary**: Missing or incompatible dependencies raise `DependencyError`.
- **Thread Safety**: Concurrent access results in a single import attempt.
- **Observability**: Resolution can emit dependency hooks via an opt-in adapter.

### Functional Requirements

- Provide `optional(name, spec=None, import_path=None)` that returns a proxy object.
- Proxy exposes `.available`, `.version`, `.require(feature='')`, and context manager support.
- Provide `optional_available(optional_proxy, override=None)` for SSOT availability checks.
- Provide `require_optional(optional_proxy, feature, label, module=None)` for consistent optional
  import handling.
- Version validation uses PEP 440 specifiers and Python 3.12 stdlib `importlib.metadata`.
- Version lookup uses a bounded LRU cache to avoid repeated metadata calls.
- Provide an opt-in hook adapter (`optional_with_hooks`) that emits `di.optional.resolve`
  ([ADR-027](adr-027-hook-contracts.md)).
- All errors are surfaced as
  [`di_effect_core.exceptions.DependencyError`][implementation-optional-implementation].
- Optional adapters must expose explicit mapping for scope, error boundary, and observability hooks
  (when enabled).

### Assumptions

- [`di_effect_core.exceptions.DependencyError`][implementation-optional-implementation] exists and
  is the canonical error type.
- [`importlib.metadata`][external-importlib-metadata] provides `version()` for package lookup.
- [`di_effect_core.hooks.core.HookManager`][implementation-di-effect-core-hooks-core-implementation]
  is the plugin manager; optional hook emission uses it ([ADR-027](adr-027-hook-contracts.md)).
- `lazy-object-proxy` and `packaging` are core dependencies.

### Non-Goals

- Auto-installing missing packages.
- Network resolution or index lookup.
- Cross-process caching or hot-reload of dependencies.
- Replacing package managers or extras management.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Dependency Policy**: `pluggy`, `packaging`, and `lazy-object-proxy` are allowed in core.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **Error Type**: Use
  [`di_effect_core.exceptions.DependencyError`][implementation-optional-implementation] only.
- **Package metadata**: Version lookup must use Python 3.12 stdlib
  [`importlib.metadata`][external-importlib-metadata].
- **Extension index**: Optional extensions are listed in
  [ADR-020](adr-020-enterprise-architecture.md).

**Continued**:

- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Python runtime boundary**: Python 3.12 stdlib APIs are imported directly; optional third-party
  packages stay behind optional-dependency helpers
  ([ADR-032](adr-032-python-portability-boundary.md)).
- **Isolation**: The module does not import optional packages at import time.
- **Observability safety**: Hook failures must not raise
  ([ADR-011](adr-011-observability-strategy.md)).
- **Error policy**: Optional dependency failures are framework exceptions
  ([ADR-028](adr-028-error-channel-policy.md)).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Keep [`di_effect_core.optional.core`][implementation-core-implementation]
hook-free for lazy access and version validation; provide
[`optional_with_hooks`][implementation-hooks-implementation] as an opt-in observability adapter that
emits `di.optional.resolve`.

**Public Module**: [`di_effect_core.optional.core`][implementation-core-implementation].

### Key Properties Coverage

| Invariant               | How the design guarantees it                     |
| ----------------------- | ------------------------------------------------ |
| Lazy resolution         | Proxy defers import until first attribute access |
| Deterministic outcome   | Single resolution per optional instance          |
| Explicit error boundary | `DependencyError` raised on use                  |
| Thread safety           | Lock + event gate single import                  |
| Observability           | Hook fired when `optional_with_hooks` is used    |

### Public API Mapping - SSOT

| API Surface               | Behavior                                                                  |
| ------------------------- | ------------------------------------------------------------------------- |
| `optional(...)`           | Returns a proxy bound to an internal resolution state                     |
| `optional_available(...)` | Returns availability with optional override (SSOT)                        |
| `require_optional(...)`   | Returns module or raises `DependencyError` with a normalized import error |
| `.available`              | Boolean, resolved after first access                                      |
| `.version`                | Installed version string or None                                          |
| `.require()`              | Returns module or raises `DependencyError` with optional feature          |
| Context manager           | `with optional(...).require():` raises on missing dependency              |

### Integration Mapping

| Dependency                                                                                                                              | Usage                   |
| --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| `lazy_object_proxy.Proxy`                                                                                                               | Transparent lazy proxy  |
| `packaging.specifiers`                                                                                                                  | PEP 440 validation      |
| [`importlib.metadata`](https://docs.python.org/3/library/importlib.metadata.html)                                                       | Metadata version lookup |
| [`di_effect_core.exceptions.DependencyError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/optional.py) | DependencyError type    |
| [`di_effect_core.optional.hooks`](../../../../packages/di-effect-core/src/di_effect_core/optional/hooks.py)                             | Hook dispatch adapter   |

### Adapter Contract - SSOT

1. **Provider mapping**: External resources map to DepKey explicitly.
1. **Scope mapping**: Adapter declares lifecycle expectations (singleton/request/session).
1. **Boundary mapping**: Operational failures raise core exceptions; business failures use Result.
1. **Observability mapping**: Adapters emit core hook payloads via optional hooks
   ([ADR-027](adr-027-hook-contracts.md)).
1. **Dependency gating**: Optional dependencies are lazy and version-checked at first use.

**Notes**:

- Invalid specifiers are treated as missing specifiers, preserving graceful degradation.
- Resolution state includes module, version, and error metadata.
- Hook calls (via `optional_with_hooks`) are invoked after state is finalized.
- Hook dispatch (via `optional_with_hooks`) is wrapped to prevent plugin exceptions from propagating
  ([ADR-011](adr-011-observability-strategy.md)).
- Proxy `__repr__` includes name, spec, status, and version for debugging.
- Orchestration adapters follow the extension adapter contract; pipeline policy registry
  ([`di_effect_data/pkgdata/policy/registry.toml`][registry-policy-registry-config]) rules follow
  the pipeline spec.

---

## Rationale

### Lazy proxy with version validation - Selected

- **Strengths**: Full feature parity with prior behavior; clear user ergonomics; observable
  outcomes.
- **Constraints**: Introduces additional dependencies in core (allowed by policy).

### Manual try/except at call sites

- **Strengths**: Minimal abstraction.
- **Constraints**: Repetitive code, inconsistent error handling, no observability.

### Eager imports with feature flags

- **Strengths**: Simpler implementation.
- **Constraints**: Breaks lazy resolution and increases startup failures.

---

## Selection Guidance

- Use `optional()` for features that are not required by all deployments.
- Prefer `.require()` in code paths that must fail fast on missing dependencies.
- Use `optional_available()` for graceful fallback behavior (SSOT); `.available` remains available.
- Use `require_optional()` in adapters to normalize error handling and support module overrides.
- Use `import_path` when the import name differs from the package name.

### Derivation Steps - From Invariants to Design

1. Lazy resolution -> proxy-based import deferral.
1. Deterministic outcome + thread safety -> single importer with lock and event.
1. Observability -> hook emission via `optional_with_hooks`.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 U["User code"] --> O["core.optional"]
 U["User code"] --> OH["optional.hooks"]
 OH --> O
 O --> P["lazy_object_proxy"]
 O --> M["compat metadata"]
 O --> S["SpecifierSet"]
 OH --> H["HookManager"]
 H --> G["pluggy hooks"]
 O --> D["DependencyError"]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class D,G,H,M,O,OH,P,S,U step
```

---

## Impact Assessment

### Advantages

- Consistent optional dependency behavior across the core.
- Version validation is built in; observability is opt-in via `optional_with_hooks`.
- Lazy loading avoids import-time failures.

### Risks and Mitigations

| Risk                         | Impact                     | Level  | Mitigation                                      |
| ---------------------------- | -------------------------- | ------ | ----------------------------------------------- |
| Dependency surface increases | Larger core dependency set | Medium | Allowed by policy; document in pyproject extras |
| Hook failures suppressed     | Lost telemetry signal      | Low    | Validate hooks in tests and plugin CI           |
| Confusing proxy semantics    | Harder debugging for users | Low    | Clear `__repr__` and error messages             |

**Acceptance**: Implementation stage only.

1. Import [`di_effect_core.optional.core`][implementation-core-implementation] across supported
   Python versions.
1. Verify `.available` and `.require()` semantics for missing and installed dependencies.
1. Validate hook emission on success and failure when using `optional_with_hooks`.
1. Validate version mismatch errors include installed and required versions.
1. Validate hook exceptions do not affect dependency resolution when using `optional_with_hooks`.

---

## Compatibility Strategy

- Use Python 3.12 stdlib [`importlib.metadata`][external-importlib-metadata] for version lookup.
- Use PEP 440 validation via `packaging.SpecifierSet`.
- Keep error semantics aligned with `DependencyError`.
- Maintain API parity with prior optional loader to ease migration.

---

## Alternatives

| Option                           | Assessment                           | Conclusion  |
| -------------------------------- | ------------------------------------ | ----------- |
| No optional loader in core       | Forces call-site try/except          | Not adopted |
| Eager imports with feature flags | Fails at import time                 | Not adopted |
| No optional hook adapter         | Loses observability                  | Not adopted |
| Custom proxy implementation      | More maintenance, less battle-tested | Not adopted |

---

## References

- **[ADR-007](adr-007-exceptions-implementation.md)**: Exceptions implementation strategy
- **[ADR-008](adr-008-backports-integration.md)**: Retired runtime-backport boundary
- **[ADR-030](adr-030-dependency-key-policy.md)**: Dependency key policy
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary
- **[ADR-011](adr-011-observability-strategy.md)**: Observability Strategy
- **[ADR-020](adr-020-enterprise-architecture.md)**: Enterprise architecture and ecosystem layout
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy

**Continued**:

- **[ADR-028](adr-028-error-channel-policy.md)**: Error channel policy
- pluggy: <https://pypi.org/project/pluggy/>
- packaging: <https://pypi.org/project/packaging/>
- lazy-object-proxy: <https://pypi.org/project/lazy-object-proxy/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Optional Loader Sketch - Illustrative Only

```python
from di_effect_core.optional import optional
from di_effect_core.optional import optional_available

dynaconf = optional("dynaconf", ">=3.1.0")

if optional_available(dynaconf):
    settings = dynaconf.Dynaconf(settings_files=["settings.toml"])
else:
    settings = {"feature_flag": False}
```

Notes:

- `optional` resolves once per proxy instance and caches the outcome.
- `.require()` can be used to fail fast with `DependencyError`.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                    | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ------------------------------------------------------------------ | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.5     | 2026-02-18 | Clarified    | Align optional module paths with `optional.core` and hooks adapter | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.4     | 2026-02-01 | Amended      | Add `require_optional()` helper for consistent import handling     | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.3     | 2026-01-29 | Amended      | Add `optional_available()` for SSOT availability checks            | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.2     | 2026-01-28 | Amended      | Use feature-oriented metadata module for optional deps             | Changes active ruling while preserving the decision identity.      | frontmatter + [Decision Change Ledger](#decision-change-ledger)         |
| 1.0     | 2026-01-24 | Accepted     | Initial version, optional loader core                              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[external-importlib-metadata]: https://docs.python.org/3/library/importlib.metadata.html
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/optional/core.py
[implementation-di-effect-core-hooks-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/hooks/core.py
[implementation-hooks-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/optional/hooks.py
[implementation-optional-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/optional.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
[registry-policy-registry-config]: ../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
