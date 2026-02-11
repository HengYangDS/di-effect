---
apply: always
---

# Development Guidelines

- **Primary Audience:** AI Agents (execution guidance)
- **Secondary Audience:** Human developers (reference)

> **Design Philosophy:** "Transform complexity into simplicity through clear contracts, composable modules, and evolutionary design."

---

## Table of Contents
- [Quick Reference Card](#quick-reference-card)
- [Layer 1: Decision Lookup (AI Agent Quick Reference)](#layer-1-decision-lookup-ai-agent-quick-reference)
  - [1.1 Master Decision Matrix](#11-master-decision-matrix)
  - [1.2 Before Commit Checklist](#12-before-commit-checklist)
- [Layer 2: Implementation Reference](#layer-2-implementation-reference)
  - [2.1 Structural Patterns (Protocol, ABC, Composition)](#21-structural-patterns-protocol-abc-composition)
  - [2.2 Behavioral Patterns (Strategy, Observer, Adapter)](#22-behavioral-patterns-strategy-observer-adapter)
  - [2.3 Dependency Injection (3-Layer Model)](#23-dependency-injection-3-layer-model)
  - [2.4 Dependency Markers and Parameter Semantics](#24-dependency-markers-and-parameter-semantics)
  - [2.5 Lazy Dependencies and Cycle Breaks](#25-lazy-dependencies-and-cycle-breaks)
  - [2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)](#26-core-runtime-contracts-result-effect-computation-injector)
- [Layer 3: Context & Rationale](#layer-3-context--rationale)
  - [3.1 Code Standards](#31-code-standards)
  - [3.2 Python Idioms](#32-python-idioms)
  - [3.3 Quality](#33-quality)
  - [3.4 Core Principles](#34-core-principles)
  - [3.5 Repo Hygiene & Artifact Policy](#35-repo-hygiene--artifact-policy)
  - [3.6 Documentation & SSOT](#36-documentation--ssot)
  - [3.7 Package Metadata & Dependency Policy](#37-package-metadata--dependency-policy)
  - [3.8 CLI Conventions & Config Precedence](#38-cli-conventions--config-precedence)
- [Layer 4: Advanced Topics](#layer-4-advanced-topics)
  - [4.1 Decision Frameworks](#41-decision-frameworks)
  - [4.2 Refactoring Strategies](#42-refactoring-strategies)
  - [4.3 API Evolution](#43-api-evolution)
- [Layer 5: Quality Assurance](#layer-5-quality-assurance)
  - [5.1 Consolidated Self-Check Questions](#51-consolidated-self-check-questions)
  - [5.2 Progressive Enhancement Strategy](#52-progressive-enhancement-strategy)

---

## Quick Reference Card

### Core Principles (TL;DR)
```text
SSOT + MECE + DRY = Single source, no overlap, no redundancy
SOLID = S(ingle Responsibility), O(pen/Closed), L(iskov), I(nterface Segregation), D(ependency Inversion)
Zero-Overhead = Profile before optimize, no abstractions in hot paths
```

### Never Do
- Premature abstraction before 3rd duplication
- Deep inheritance (>3 levels)
- God objects (>10 methods or >500 LOC)
- Optimize without profiling first

### Always Do
- Composition over inheritance
- Protocol over ABC (95% cases)
- Type hints for public APIs
- Tests before commit (≥95% coverage)

### Syntax Rules
```python
# Variables/functions: snake_case
user_count = 0
def calculate_total(): ...

# Classes: PascalCase
class UserProfile: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRY_COUNT = 3

# Strings: single quotes '
message = 'hello'

# F-strings/docstrings: double quotes "
name = f"User {id}"
"""Docstring with double quotes."""
```

### Module Structure (TL;DR)
```text
1. Module docstring
2. Imports: stdlib -> third-party -> first-party
3. __all__ for module public API (package roots keep __all__ empty)
4. Types & constants
5. Implementations
```

### File Format (TL;DR)
```text
UTF-8 (no BOM), LF only
```

### Docstrings (TL;DR)
```text
Public API: Behavior + Args/Returns/Raises + Example
Trivial methods: skip
```

### Compatibility & Imports (TL;DR)
```text
Python 3.6-3.13: typing_extensions for Protocol/Literal/ParamSpec; use typing.List/Dict/Tuple
Runtime shims: di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo,metadata,constants}
Map backend: di_effect_compat.map_backend (auto selects immutables/pyrsistent); legacy di_effect_compat.patches is banned
No dataclasses; use di_effect_compat.attrs.frozen
No package-root re-exports; import explicit submodules (core TypeVars from di_effect_core.types)
```

### Package & Dependency Policy (TL;DR)
```text
Internal di-effect imports require declared pyproject deps (SSOT-16)
Optional deps must use optional()/require_optional + extras; update requirements via RUN-60..63
Extras are MECE; all is the union of extras
Tier boundaries are enforced by the ecosystem plan (SSOT-15); update docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md when deps change
```

### Repo Hygiene (TL;DR)
```text
All generated output lives under var/ (no root artifacts)
Source lives in packages/ + docs/ssot; runtime outputs stay under var/
Tool state lives under var/tools; tools/ is config-only
Rely on sitecustomize.py and PYTHONPYCACHEPREFIX=var/cache/pycache for caches
```

### DI & Graph (TL;DR)
```text
Markers required: Inject/Param/Value/ConfigKey (unmarked/missing are contract violations in strict mode)
DepKey policy: bare types -> TypeKey; NameKey for config/aliases; no implicit type/name conversion
Cycles are errors unless explicitly broken with Lazy (Lazy only with Inject)
Concurrency: Injector (single) -> ThreadSafeInjector (locked writes) -> AsyncInjector (async gather)
```

### Core Contracts (TL;DR)
```text
Result[E, T] only: use Result.success/Result.failure; no Ok/Err aliases
Effect.run / Injector.run return Result; handlers must return Result (use Computation.from_pure for pure values)
Framework failures raise Error; business failures are Result.failure; convert only at boundaries
Core returns data only; logging/metrics via hooks/plugins
```

### CLI Conventions (TL;DR)
```text
Use Typer + apply_cli_options; no argparse
Config precedence: CLI > env > config file > defaults
Update completions/CLI checks (SSOT-10/10A/10D/10E) when flags change
```

### Testing & Gates (TL;DR)
```text
Canonical commands live in the runbook registry (RUN/ENV/SSOT IDs)
Required: RUN-01 (policy gate) + RUN-10 (tests)
Property tests: DI_EFFECT_PROPERTY_TESTS=1; Legacy tests: DI_EFFECT_LEGACY_TESTS=1
Integration/E2E: DI_EFFECT_IT_REAL=1 + env
Zero-skip rule for default matrix (opt-in suites are deselected, not skipped)
```

Details: [Code Standards](#31-code-standards), [Python Idioms](#32-python-idioms), [Quality](#33-quality), [Repo Hygiene](#35-repo-hygiene--artifact-policy), [Docs/SSOT](#36-documentation--ssot), [Package Metadata](#37-package-metadata--dependency-policy), [CLI](#38-cli-conventions--config-precedence), [Structural Patterns](#21-structural-patterns-protocol-abc-composition), [Behavioral Patterns](#22-behavioral-patterns-strategy-observer-adapter), [Dependency Injection](#23-dependency-injection-3-layer-model), [Core Contracts](#26-core-runtime-contracts-result-effect-computation-injector)

---

## Layer 1: Decision Lookup (AI Agent Quick Reference)

### 1.1 Master Decision Matrix

**Usage:** Match your scenario → Get decision + threshold + implementation reference

| Category | Condition | Decision | Threshold | Code Ref |
|----------|-----------|----------|-----------|----------|
| **Abstraction** |  |  |  |  |
| When abstract? | 1st-2nd duplication | Concrete | 3rd use → abstract | [§2.1] |
| Protocol or ABC? | Default | Protocol | 95% cases | [§2.1] |
| Protocol or ABC? | Need shared methods | ABC | Mixin pattern | [§2.1] |
| Inheritance? | Depth >3 | Composition | Max 3 levels | [§2.1] |
| **Paradigm** |  |  |  |  |
| OOP or FP? | Stateful entity | OOP | Mutable state | [§2.1] |
| OOP or FP? | Transform data | FP | Stateless | [§2.1] |
| Data holder? | Simple value object (<5 fields, public/reused) | `di_effect_compat.attrs.frozen` | No methods | [§3.1] |
| **Type System** |  |  |  |  |
| Type hints? | Public API | Always | Contract required | [§3.1] |
| Type hints? | Private/script | Optional | Internal only | [§3.1] |
| `List[T]` or built-in generics? | Repo supports 3.6 | `List[T]` | Always (3.6 parser) | [§3.1] |
| Circular import? | Type hints | `TYPE_CHECKING` | Zero runtime | [§3.1] |
| TypeVars? | Core types | `di_effect_core.types` | Always | [§3.1] |
| Result type order? | Framework API | `Result[E, T]` | Always | [§2.6] |
| **Compatibility & Imports** |  |  |  |  |
| Runtime backports? | Stdlib gap | `di_effect_compat.*` | Always | [§3.1] |
| Legacy compat path? | `di_effect_compat.patches` | Avoid; use compat modules | Always | [§3.1] |
| Typing backports? | Protocol/Literal/ParamSpec | `typing_extensions` | Always | [§3.1] |
| graphlib? | Graph algorithms | stdlib `graphlib` | Always | [§3.1] |
| Package root export? | Public API | Avoid; import submodules | Always | [§3.1] |
| Public API map? | di-effect-core | Update `__meta__.py` | When adding API | [§3.1] |
| **Packaging & Dependencies** |  |  |  |  |
| Internal import? | `di_effect_*` cross-package | Declare pyproject dep (dependencies/optional) | Always | [§3.7] |
| Optional dependency? | Extra/optional import | `optional()`/`require_optional` + extras | Always | [§3.7] |
| Tier boundary? | New internal deps | Update ecosystem plan (SSOT-15) | Always | [§3.7] |
| pyproject metadata change? | PEP 621 fields | RUN-02..05 + RUN-08 + RUN-65..67 | Always | [§3.7] |
| **Performance** |  |  |  |  |
| Optimize? | No data | Don't | Profile first | [§3.3] |
| Optimize? | >100ms + >100 calls/s | Do optimize | User visible | [§3.3] |
| EAFP or LBYL? | Normal | EAFP | Pythonic | [§3.2] |
| EAFP or LBYL? | Hot loop >1K iter/s | LBYL | No exception cost | [§3.2] |
| List or Generator? | <100K + multi-pass | List | Need index/len | [§3.2] |
| List or Generator? | >100K OR one-pass | Generator | O(1) memory | [§3.2] |
| `__slots__`? | <1K instances | No | Negligible | [§3.2] |
| `__slots__`? | >1K instances | Yes | 40-50% savings | [§3.2] |
| Cache? | Pure + small domain | `@cache` (`di_effect_compat.cache.cache`) | Unbounded | [§3.2] |
| Cache? | Impure or large | `@lru_cache(N)` (`functools.lru_cache`) | Bounded LRU | [§3.2] |
| **Quality** |  |  |  |  |
| Class size? | >10 methods OR >500 LOC | Split (SRP) | God object | [§3.3] |
| Function CCN? | >10 | Extract subs | Too complex | [§3.3] |
| Coverage? | Line <95% | Add tests | Business logic | [§3.3] |
| Coverage? | Branch <90% | Edge cases | All paths | [§3.3] |
| Failure path coverage? | P1-5 critical | >80% | [§3.3] |
| Mutation tests? | Optional | RUN-14 | Opt-in | [§3.3] |
| Doc? | Public API | Always | Behavior+usage | [§3.3] |
| Doc? | Trivial | Skip | `__eq__`/getters | [§3.3] |
| **Testing & Gates** |  |  |  |  |
| Canonical commands? | Run/test ops | Runbook registry | Always | [§1.2] |
| Policy gate? | Pre-merge | RUN-01 | Always | [§1.2] |
| Property tests? | Hypothesis | `DI_EFFECT_PROPERTY_TESTS=1` | Opt-in | [§3.3] |
| Legacy tests? | Marked legacy | `DI_EFFECT_LEGACY_TESTS=1` | Opt-in | [§3.3] |
| Integration/E2E? | Real connectors | `DI_EFFECT_IT_REAL=1` + env | Opt-in | [§3.3] |
| Matrix skips? | Default matrix | Zero skips | Required | [§3.3] |
| Diff coverage? | Changed lines | RUN-07 (`coverage.json`) | When gating diffs | [§3.3] |
| **CLI & Tooling** |  |  |  |  |
| CLI framework? | Scripts/tools/cli | Typer + apply_cli_options (no argparse) | Always | [§3.8] |
| Config precedence? | CLI scripts | CLI > env > config > defaults | Always | [§3.8] |
| Completions/checks? | CLI flags changed | RUN-37 + SSOT-10A/10D/10E | Always | [§3.8] |
| **Anti-Patterns** |  |  |  |  |
| Abstract <3 uses? | Yes | Inline | Rule of Three | [§2.1] |
| Depth >3? | Yes | Composition | Max 3 | [§2.1] |
| >20 params? | Yes | Profiles | ≤20 | [§3.1] |
| Import in class? | Yes | DI via `__init__` | Decouple | [§2.3] |
| Doc <90%? | Yes | Add docstrings | ≥90% | [§3.3] |
| Optimize w/o data? | Yes | Profile first | Evidence | [§3.3] |
| **Refactoring** |  |  |  |  |
| When? | (Impact×Freq)/Cost | >15: Now, 10-15: Plan, <10: Skip | ROI | [§4.2] |
| Risk? | <1d isolated | Low | Tests green | [§4.2] |
| Risk? | 1-3d module | Medium | +Integration | [§4.2] |
| Risk? | 1-2w system | High | +Flags+monitor | [§4.2] |
| **DI** |  |  |  |  |
| Type safety? | Yes | Protocol DI | L1 | [§2.3] |
| Plugins? | Yes | Hook DI | L2 | [§2.3] |
| Optional? | Yes | Lazy load | L3 | [§2.3] |
| Param markers? | Constructor params | Inject/Param/Value/ConfigKey | Always | [§2.4] |
| DepKey? | Type vs name | TypeKey for types; NameKey for config/aliases | Always | [§2.4] |
| Lazy marker? | Param/Value/ConfigKey | Avoid; Lazy only with Inject | Always | [§2.4] |
| Cycles? | Strong-edge cycle | Error; break with Lazy | Always | [§2.5] |
| Parallel resolve? | Concurrency needed | AsyncInjector | I/O bound | [§2.5] |
| **Errors** |  |  |  |  |
| Business failure? | Domain validation | Result.failure | Always | [§2.6] |
| Framework failure? | DI/config/registry | Error subclass | Always | [§2.6] |
| Validation? | Helper/normalize input | ValueError | Explicit | [§3.2] |
| Expected fail? | File/network | EAFP | Pythonic | [§3.2] |
| Contract? | Type/null wrong | TypeError | Fail fast | [§3.1] |
| **Data** |  |  |  |  |
| Immutable simple? | Config | `di_effect_compat.attrs.frozen` | <5 fields | [§3.2] |
| Immutable complex? | Versions | `pyrsistent` | 40-60% save | [§3.2] |
| Hot-path maps? | Core/runtime | `di_effect_compat.map_backend` | MapBackend | [§3.2] |
| dict or class? | Internal + ephemeral (<3 fields) | dict | Ad-hoc | [§3.1] |
| dict or class? | Public/reused OR ≥3 fields | di_effect_compat.attrs.frozen | Type safe | [§3.1] |
| **Repo Hygiene** |  |  |  |  |
| Generated output? | Any artifacts | `var/` only | Always | [§3.5] |
| Tool state? | Runtime data | `var/tools/<tool>` | Always | [§3.5] |
| Root caches? | `.pytest_cache`, `.coverage*` | Never at root | Use `sitecustomize.py` | [§3.5] |
| **Docs/SSOT** |  |  |  |  |
| SSOT metadata? | docs/ssot | Status + Last Updated + Reference map | Always | [§3.6] |
| Doc registry? | New SSOT doc | Update DOC_REGISTRY + counts | Always | [§3.6] |
| Doc style? | Diagrams/tables | Follow design style guide | Always | [§3.6] |
| Markdown rules? | docs/ssot | No `<br>`, no heading jumps, consistent tables, no CJK | Always | [§3.6] |

### 1.2 Before Commit Checklist

Run the canonical gates in the runbook:
- Policy: RUN-01.
- Tests: RUN-10.
- Fast iteration: RUN-11 (no coverage, maxfail=1).
- Diff selection: RUN-12.
- Matrix: RUN-13 (3.6-3.13).
- Lint: RUN-91 (ruff) or RUN-92 (flake8 for Python 3.6).
- Format: RUN-93 (black --check).
- Coverage: RUN-94.

If the runbook is unavailable, run:
```bash
python scripts/run/run_policy.py
python scripts/run/run_tests.py
ruff check .  # Python 3.7+
flake8 packages/di-effect-core/src/di_effect_core  # Python 3.6 baseline
black --check packages/di-effect-core/src/di_effect_core
```

**Verify:**
- ✅ Policy gate green (RUN-01)
- ✅ All tests green
- ✅ Coverage ≥95% (line), ≥90% (branch)
- ✅ No ruff/flake8 violations
- ✅ Code reduced OR complexity justified

Conditional gates (run when relevant):
- Docs/SSOT edits: SSOT-01/02/03/09/18/19/25/26 (or RUN-01).
- Dependencies/pyproject: RUN-02..05, RUN-08, RUN-60..67; internal deps -> SSOT-15/16.
- CLI scripts/options: SSOT-10/10A/10D/10E; RUN-37.
- Diff coverage gating: RUN-07 (requires `coverage.json`).

---

## Layer 2: Implementation Reference

### 2.1 Structural Patterns (Protocol, ABC, Composition)

#### Protocol vs ABC (See §1.1 for decision criteria)

```python
from abc import ABC, abstractmethod
from typing import Any, List
from typing_extensions import Protocol, runtime_checkable

# Protocol: Duck typing (95% of cases)
@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict: ...

class User:
    def to_dict(self) -> dict:
        return {'name': 'Alice'}

assert isinstance(User(), Serializable)  # ✓

# ABC: Shared implementation
class BaseValidator(ABC):
    @abstractmethod
    def validate(self, value: Any) -> bool: ...
    def validate_batch(self, values: List[Any]) -> List[bool]:
        return [self.validate(v) for v in values]
```

#### Composition Over Inheritance (Always prefer at depth >3)

```python
# ❌ Bad: 4 levels
class Animal: ...
class Mammal(Animal): ...
class Dog(Mammal): ...
class Retriever(Dog): ...

# ✅ Good: Composition
class Retriever:
    def __init__(self) -> None:
        self.locomotion = WalkBehavior()
        self.vocalization = BarkBehavior()
```

#### Paradigm Selection Matrix

```text
Has mutable state over time?
├─ YES → OOP (class with methods)
│   └─ Complex invariants? → Rich domain object
│       Simple data? → di_effect_compat.attrs.frozen
└─ NO → FP (pure functions)
    └─ Data pipeline? → Comprehensions/generators
        Single operation? → Utility function
```

### 2.2 Behavioral Patterns (Strategy, Observer, Adapter)

#### Strategy - Multiple algorithms, runtime selection

```python
from typing import Any, List, Type, TypeVar
from typing_extensions import Protocol

T = TypeVar('T')

class CastStrategy(Protocol):
    def can_cast(self, value: Any, target: type) -> bool: ...
    def cast(self, value: Any, target: type) -> Any: ...

def cast(value: Any, target: Type[T], strategies: List[CastStrategy]) -> T:
    for s in strategies:
        if s.can_cast(value, target):
            return s.cast(value, target)
    raise TypeError(f"Cannot cast {type(value)} to {target}")
```

#### Observer - Multiple components react to event

```python
from typing import Any
from pluggy import HookimplMarker, HookspecMarker

hookspec, hookimpl = HookspecMarker("proj"), HookimplMarker("proj")

class ErrorHooks:
    @hookspec
    def on_error(self, error, phase, context): ...

class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        metrics.increment(f"error.{phase}")
```

#### Adapter - Legacy interface compatibility

```python
from typing import Any
class LegacyData:
    def get_user_info(self) -> Any:
        return {'userName': 'Alice', 'userAge': 30}

class ModernDataAdapter:
    def __init__(self, legacy: LegacyData) -> None:
        self._legacy = legacy
    def get_user(self) -> User:
        info = self._legacy.get_user_info()
        return User(name=info['userName'], age=info['userAge'])
```

### 2.3 Dependency Injection (3-Layer Model)

```python
# Layer 1: Protocol-Based (compile-time type safety)
from typing import Any
class DataProcessor:
    def __init__(self, storage: Serializable) -> None:
        self.storage = storage
    def process(self) -> dict:
        return self.storage.to_dict()

# Layer 2: Hook-Based (runtime extensibility)
from di_effect_core.hooks import hookimpl

class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        log_metrics(error)

# Layer 3: Lazy Loading (optional dependencies)
from di_effect_core.optional import optional

pandas = optional('pandas', '>=1.0')

def process_data(data: Any) -> Any:
    if pandas.available:
        return pandas.DataFrame(data).groupby('key').sum()
    return manual_groupby(data)
```

### 2.4 Dependency Markers and Parameter Semantics

Use explicit markers to make DI intent obvious. Unmarked params are treated as runtime-only.

```python
from di_effect_core.markers import ConfigKey, Inject, Param, Value

class Service:
    def __init__(
        self,
        repo: Inject[Repo],         # DI dependency
        timeout: Param[int],        # runtime-only param
        region: Value[str],         # NameKey from param name
        dsn: ConfigKey[str],        # NameKey with "config." prefix
    ) -> None:
        self.repo = repo
        self.timeout = timeout
        self.region = region
        self.dsn = dsn
```

### 2.5 Lazy Dependencies and Cycle Breaks

Cycles are errors unless explicitly broken with `Lazy`.

```python
from di_effect_core.lazy import Lazy
from di_effect_core.markers import Inject

class A:
    def __init__(self, b: Inject[Lazy['B']]) -> None:
        self._b = b

class B:
    def __init__(self, a: Inject[Lazy[A]]) -> None:
        self._a = a

    def use_a(self) -> None:
        a = self._a.get()
        ...
```

### 2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)

Result and Effect are the core contracts; keep error channels explicit.

```python
from di_effect_core.computation import Computation
from di_effect_core.effect import Effect
from di_effect_core.injector import Injector
from di_effect_core.markers import Param
from di_effect_core.result.core import Result

def handler(limit: Param[int]) -> Result[ValueError, int]:
    if limit < 0:
        return Result.failure(ValueError('limit must be >=0'))
    return Result.success(limit)

effect = Effect.pure(1).map(lambda x: x + 1)
result = effect.run({})  # Result[Exception, int]

comp = Computation.from_function(handler)
injector = Injector()
result = injector.run(comp, limit=1)
```

Rules:
- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use `Computation.from_pure` for pure values).
- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only at boundaries.
- Core returns data only; logging/metrics via hooks/plugins.

---

## Layer 3: Context & Rationale

### 3.1 Code Standards

#### File Encoding & Line Endings

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only

#### Feature Compatibility (Python 3.6-3.13)

| Feature | Native | Backport | When |
|---------|--------|----------|------|
| Protocol | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| ParamSpec | 3.10+ | `typing_extensions>=4.0` | Decorator signatures |
| Literal | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| TYPE_CHECKING | 3.5.2+ | Built-in `typing` | Circular imports |
| cache / cached_property | 3.8+ / 3.9+ | `di_effect_compat.cache` | Always import from compat |
| singledispatchmethod | 3.8+ | `di_effect_compat.dispatch` | Always import from compat |
| asynccontextmanager | 3.7+ | `di_effect_compat.contextlib` | Always import from compat |
| nullcontext | 3.7+ | `di_effect_compat.contextlib` | Always import from compat |
| importlib metadata | 3.8+ | `di_effect_compat.metadata` | Always import from compat |
| importlib resources | 3.7+ | `di_effect_compat.resources` | Always import from compat |
| ZoneInfo | 3.9+ | `di_effect_compat.zoneinfo` | Always import from compat |
| tomllib | 3.11+ | `di_effect_compat.toml` | Always import from compat |

#### Compatibility Boundary

- Runtime backports live in `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo,metadata}`.
- Direct compat modules include `di_effect_compat.constants` and `di_effect_compat.map_backend`.
- Legacy `di_effect_compat.patches` is banned; use capability modules instead.
- Use stdlib `graphlib` import path; `graphlib_backport` shadows it on older Python.
- Avoid direct backport-package imports or version checks in call sites (use compat).
- Backend selection uses `di_effect_compat.map_backend`; do not hard-code backends.

#### Imports & Public API

- Import explicit submodules; avoid package-root re-exports (`__all__` stays empty at package roots).
- Core public API additions update `packages/di-effect-core/src/di_effect_core/__meta__.py`.
- TypeVars are SSOT in `di_effect_core.types` (SSOT-13); never redeclare or re-export them.

#### Naming

```python
# Variables/functions: snake_case
from typing import List

user_count: int = 0
def calculate_total(items: List[Decimal]) -> Decimal: ...

# Classes: PascalCase
class UserProfile: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRY_COUNT: int = 3

# Private: leading underscore
_internal_cache: dict = {}

# Protocols: Adjective or NounStrategy
class Serializable(Protocol): ...
```

#### Module Structure

```python
"""Module docstring: What it does + How to use it."""

# 1. Imports: stdlib → third-party → first-party
import sys
from typing_extensions import Protocol
from myproject.core import base

# 2. Public API
__all__ = ['PublicClass', 'public_function']

# 3. Types & Constants
DEFAULT_TIMEOUT: int = 30

# 4. Implementations
class PublicClass: ...
def public_function(): ...
```

#### Docstring Format

```python
def calculate_discount(user: User, amount: Decimal) -> Decimal:
    """Calculate discount based on user membership tier.

    Args:
        user: User object with membership info
        amount: Purchase amount before discount

    Returns:
        Discounted amount (Decimal)

    Raises:
        ValueError: If amount is negative

    Example:
        >>> calculate_discount(vip_user, Decimal('100'))
        Decimal('80.00')
    """
    ...
```

#### Type System

```python
from typing import TypeVar, overload, TYPE_CHECKING
from typing_extensions import Literal, ParamSpec, Protocol

# Generic: T = TypeVar('T')
# ParamSpec: Preserves decorator signatures
# @overload: Multiple signatures
# Literal: Restricted values ('lru', 'ttl')
# TYPE_CHECKING: Circular import fix (zero runtime cost)
```

Use `typing.List/Dict/Tuple` for annotations; built-in generics (`list[T]`, `dict[K, V]`) are 3.9+ only.
Avoid `from __future__ import annotations` to preserve Python 3.6 parsing compatibility.

### 3.2 Python Idioms

#### Context Managers (Always for resources, see Quick Ref)

```python
# ✅ Good: Automatic cleanup
with open('file.txt') as f:
    data = f.read()

# ❌ Bad: Leak risk
f = open('file.txt')
data = f.read()
f.close()  # May not execute
```

#### Attrs (Reduce boilerplate)

```python
from di_effect_compat.attrs import frozen

@frozen
class Point:
    x: float
    y: float

    def translate(self, dx: float, dy: float) -> 'Point':
        return Point(self.x + dx, self.y + dy)
```

Project standard: use `di_effect_compat.attrs.frozen` for data holders (wrapper over attrs with capability-driven slots guard for Generic + slots); do not use `dataclasses`. Use dict only for internal, ephemeral maps without a public contract.
`cached_property` relies on `__dict__` on older Python; avoid slots-only classes when using it.

#### EAFP vs LBYL

```python
# EAFP (default, Pythonic)
try:
    return obj.to_dict()
except AttributeError:
    return obj.__dict__

# LBYL (hot loops only, >1K iter/sec)
if hasattr(obj, 'to_dict'):
    return obj.to_dict()
```

#### Caching

```python
from typing import Any
from di_effect_compat.cache import cache
from functools import lru_cache

# @cache: Pure functions, small domain
@cache
def fibonacci(n: Any) -> Any:
    if n < 2: return n
    return fibonacci(n - 1) + fibonacci(n - 2)

# @lru_cache: Bounded cache, LRU eviction
@lru_cache(maxsize=1000)
def get_user(user_id: int) -> Any:
    return db.query(User).get(user_id)
```

#### Memory Optimization

```python
# __slots__: 40-50% memory for >1K instances
from typing import Any
class Point:
    __slots__ = ('x', 'y')
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

# Generator: O(1) memory for >100K items
def process_stream(data_source: Any) -> Any:
    return (transform(item) for item in data_source if item.is_valid())

# pyrsistent: Structural sharing, 40-60% savings
from pyrsistent import pmap

class Error:
    def __init__(self, message: str, **context: Any) -> None:
        self.context = pmap(context)  # O(log n) updates
```

#### MapBackend (Hot Path Maps)

```python
from di_effect_compat.map_backend import map_backend

state = map_backend()
state = state.set('key', 'value')
```

Use `map_backend_info()` for diagnostics; `immutables` is preferred when installed (ENV-13).

#### Async Design (I/O-bound only)

```python
# Use async for: Network I/O, File I/O, Database queries
# DON'T use async for: CPU-bound tasks (use multiprocessing)

import asyncio

async def fetch_user(user_id: int) -> User:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"/users/{user_id}")
        return User(**response.json())

# Run: asyncio.run(fetch_user(123))
```

### 3.3 Quality

#### Testing Strategy (Pyramid) (Coverage thresholds in §1.1)

| Type | Ratio | Speed | Purpose |
|------|-------|-------|---------|
| Unit | 70% | <1ms | Functions/classes isolated, no I/O |
| Integration | 20% | <100ms | Module interactions, real dependencies |
| E2E | 10% | Seconds | Full system, business-critical paths |

#### Coverage Thresholds
- Line: ≥95% (business logic, exclude trivial getters)
- Branch: ≥90% (all if/else paths)
- Critical paths: 100%
- Mutation: ≥80% (tests catch real bugs)

#### Failure Path Coverage (P1-5)
- Failure scenarios must reach >80% coverage on critical paths.
- Cover factory exceptions, concurrent failures, and async cancellations (see core testing SSOT).

#### Test Layers & Gates
- Unit + integration are default; property/E2E/benchmarks are opt-in.
- Property tests run only when `DI_EFFECT_PROPERTY_TESTS=1`; avoid Hypothesis imports at module import time.
- Real connector runs require `DI_EFFECT_IT_REAL=1` plus env vars for the target services.
- Legacy tests run only when `DI_EFFECT_LEGACY_TESTS=1`; mark with `@pytest.mark.legacy`.

#### Zero-Skip Rule

Default matrix runs must be green with **zero skips**. Opt-in suites are deselected (not skipped).

#### Observability & Reports

- RUN-10 emits `summary.json` + `summary.md` under `var/reports/tests/`.
- Allure output defaults to `var/reports/tests/allure-results/` and `var/reports/tests/allure-report/`.
- JUnit and coverage XML default to `var/reports/tests/` unless overridden.
- Keep all outputs under `var/` (see repo hygiene).

#### Diff Coverage

- Generate `coverage.json` via RUN-10, then gate changed lines with RUN-07.
- Use `DI_EFFECT_DIFF_BASE` to pin the base ref for diff coverage.

#### Mutation Testing

RUN-14 is optional and requires `mutmut`.

#### Tests vs Examples

Examples are narrative; tests verify behavior. Never leave a behavior only in examples.

#### Test Hygiene

- Use the shared `build_test_injector()` harness for deterministic overrides.
- If you use the default `di` injector, call `di.reset()` between tests.
- Snapshot updates: set `DI_EFFECT_SNAPSHOT_UPDATE=1` (see `tests/_snapshots.py`).

#### Documentation Hierarchy

| Level | Format | Required |
|-------|--------|----------|
| Module | `"""What + How to use"""` | Always |
| Class | `"""Responsibility + Architecture"""` | Always |
| Public method | `"""Behavior + Args/Returns/Raises + Example"""` | Always |
| Private method | Inline comment if non-obvious | Optional |
| Skip | `__eq__`, `__hash__`, trivial getters, `@overload` signatures | Never |

#### Security Note

Never include secrets, credentials, or sensitive data in docstrings. Use environment variables or secure vaults.

#### Performance Profiling

```python
# CPU: cProfile + pstats
import cProfile, pstats
profiler = cProfile.Profile()
profiler.enable()
expensive_function()
profiler.disable()
pstats.Stats(profiler).sort_stats('cumulative').print_stats(10)

# Memory: tracemalloc
import tracemalloc
tracemalloc.start()
# ... run code ...
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics('lineno')[:10]:
    print(f"{stat.filename}:{stat.lineno} - {stat.size / 1024:.1f} KB")
```

#### Optimization Gates (must pass BOTH)
- Profiling evidence collected (cProfile/tracemalloc)
- At least one trigger is true:
  - Function >10ms AND >100 calls/sec (>1s total impact)
  - OR memory >100MB AND growing unbounded
  - OR user latency >100ms (perceptible delay)

### 3.4 Core Principles

#### SSOT (Single Source of Truth)

Each concept has exactly one authoritative definition. All references point to it.

#### MECE (Mutually Exclusive, Collectively Exhaustive)

Complete coverage, no overlap. Every concern has exactly one home.

#### DRY (Don't Repeat Yourself)

Extract and abstract common patterns. Single point of change.

#### SOLID (See §2.1-2.3 for implementation patterns)
- **S** - Single Responsibility: One class, one reason to change
- **O** - Open/Closed: Extend via Protocol, don't modify core
- **L** - Liskov Substitution: Subtypes honor base contract
- **I** - Interface Segregation: Small, focused protocols (Readable, Writable)
- **D** - Dependency Inversion: Depend on Protocol, not concrete class

#### Design Values
- **Zero-Overhead**: Profile before optimize (>10K ops/sec hot paths)
- **First Principles**: Question convention, pursue essence
- **Evolution**: Start simple, refactor on 3rd duplication (Rule of Three)

#### Error Channel & Output Neutrality
- **Error channel**: Business failures use `Result.failure`; framework failures raise `Error` subclasses; convert only at boundaries (ADR-028).
- **Output**: Core returns data only; emit telemetry via hooks/plugins (ADR-011).

---

### 3.5 Repo Hygiene & Artifact Policy

Keep the repo root clean; all generated output goes under `var/`.

**Canonical output locations:**

| Path | Purpose |
| --- | --- |
| `var/artifacts/` | Generated assets (docs, E2E outputs). |
| `var/benchmarks/` | Benchmark storage and baselines. |
| `var/cache/` | Pycache, pytest, Hypothesis, ruff, mypy caches. |
| `var/data/` | Local DBs and snapshots (DuckDB/SQLite). |
| `var/evidence/` | Evidence logs from policy/tests/examples. |
| `var/reports/tests/` | JUnit, coverage.xml, htmlcov, Allure reports. |
| `var/tools/` | External tool runtime state (Airflow/Dagster/etc). |
| `var/tmp/` | Scratch space. |
| `var/venvs/` | Local virtualenvs. |

**Rules:**
- Never create root artifacts (`.pytest_cache`, `.coverage*`, `.hypothesis`, `.benchmarks`, `.mypy_cache`, `.ruff_cache`, `.tox`, `.venv`, `venv`, `htmlcov`, `junit.xml`).
- `tools/` is config-only; state lives in `var/tools/<tool>/`.
- Use `sitecustomize.py` to route pycache/Hypothesis/benchmark storage into `var/`.
- Propagate `PYTHONPYCACHEPREFIX=var/cache/pycache` to tool containers.
- Normalize layout with RUN-50; clean stray artifacts with RUN-51; normalize tool state with RUN-52.

### 3.6 Documentation & SSOT

SSOT documents live under `docs/ssot/` and are policy-gated.

**SSOT metadata (required):**
- After H1: **Status**, **Last Updated/Date**, **Reference map** (SSOT-26).
- Docs must be registered in `docs/ssot/DOC_REGISTRY.md` with Doc IDs (SSOT-03).
- Maintain doc counts with SSOT-09 (update after edits).

**Style rules:**
- Use ATX headings only; keep heading hierarchy intact.
- Follow Mermaid/table/code conventions in `docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md`.
- Use numeric prefixes once (folder or file, not both); never renumber existing docs.

**Lint rules (SSOT):**
- No CJK in SSOT docs (SSOT-07).
- Avoid `<br>`, trailing `\`, and unseparated thematic breaks (SSOT-18).
- Keep heading levels and table columns consistent; escape `\|` in table cells (SSOT-25).
- No BOM; UTF-8 only (SSOT-17).

Run SSOT-01/02/03/07/09/17/18/19/25/26 when editing SSOT docs (RUN-01 covers the full set).

Docs build output goes to `var/artifacts/docs/` via RUN-16.

---

### 3.7 Package Metadata & Dependency Policy

Package metadata is SSOT in `docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md`.

**PEP 621 metadata (SSOT):**
- Use `hatchling` everywhere; keep version, `requires-python`, license, readme, and authors uniform.
- `requires-python` is `>=3.6,<3.14` (aligns with the CI matrix and tox envlist).
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

**Dependency rules:**
- Declare direct deps only; transitive deps are not a contract.
- Internal imports (`di_effect_*`) require pyproject deps (dependencies/optional-dependencies); run SSOT-16.
- Optional deps must use `optional()`/`require_optional` and be declared in extras with minimum versions; update requirements via RUN-60..63.
- Extras are MECE; `all` is the union of extras and must be complete and consistent across packages.
- Tier boundaries are enforced by `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md`; update it and run SSOT-15 when internal deps change.

**Sync & gates:**
- Dependency/metadata gates: RUN-02, RUN-02B, RUN-03, RUN-04, RUN-05, RUN-08.
- Sync helpers: RUN-65..67.

---

### 3.8 CLI Conventions & Config Precedence

CLI guidance is SSOT in `docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md`.

**Framework & options:**
- Use Typer (`scripts/_shared/_typer.py`); argparse is banned (SSOT-10).
- Apply shared options via `apply_cli_options` with `--config`, `--config-section`, `--log-json`.
- Config precedence: CLI options > env vars > config file > defaults.
- Env prefix derives from script path (example: `scripts/run/run_policy.py` -> `DI_EFFECT_RUN_POLICY_`).

**Checks & tooling:**
- Run SSOT-10/10A/10D/10E when editing CLI scripts or options.
- Update completions via RUN-37; use `di-effect init` to scaffold templates.

---

## Layer 4: Advanced Topics

### 4.1 Decision Frameworks

#### Trade-off Hierarchy (High weight wins)

| Factor | Weight | Decision Rule | Hard Constraint |
|--------|--------|---------------|-----------------|
| Simplicity | High | Fewer parts wins | >3 components = too complex |
| Maintainability | High | Understandable in 6mo wins | >15 min = refactor |
| Risk | High | Smaller blast radius wins | System-wide failure = no |
| Performance | Medium | Profiled >100ms wins | User lag = must fix |
| Extensibility | Medium | Supports next 2 features wins | Locked design = debt |

#### Refactoring Priority

(See §1.1 for formula: `Priority = (Impact × Frequency) / Cost`)

#### Scoring (1-10)

Impact (cosmetic → SOLID fix → architecture), Frequency (<10×/day → 1K×/day), Cost (<1hr → 8+hrs)

#### Thresholds

>15: Immediate | 10-15: Schedule | <10: Defer

### 4.2 Refactoring Strategies

#### 4-Phase Methodology

1. **Understand**: Characterization tests (>80%), bug patterns, dependency map
2. **Define**: Check SOLID/DRY/MECE (fix if >2 violations), match patterns (>30% complexity reduction)
3. **Implement**: Single principle/commit, tests green, reversible, <200 lines diff
4. **Validate**: LOC -20% (DRY), CCN <10, coupling -30% (DI), test speed <10% slower

#### Rule of Three

1st → Concrete | 2nd → Tolerate | 3rd → **Abstract**

#### Risk

Low (<1d) → Tests green | Medium (1-3d) → Integration tests + review | High (1-2w) → Feature flags + rollout

#### Refactoring Metrics (Track monthly)

##### Coupling Metrics
- Average dependencies per module: < 3 (excellent)
- Circular dependencies: 0 (mandatory)
- Import chain depth: ≤ 4

##### Extensibility Metrics
- Protocol count trend (increasing = good)
- Hook coverage (% of key events with hooks)
- Plugin ecosystem health

##### Code Quality
- Linting errors: 0
- Test coverage: ≥ 95%
- Type checking: 100% pass rate

### 4.3 API Evolution

#### 4-Phase Model

1. **Add** (v0.5): Keep old + add new side-by-side
2. **Document** (v0.5): Deprecation warnings + migration guide
3. **Deprecate** (v0.6-0.9): 3+ minor versions grace period
4. **Remove** (v1.0): Major version bump, old API deleted

#### Versioning

MAJOR (breaking) | MINOR (new features, compatible) | PATCH (bug fixes)

---

## Layer 5: Quality Assurance

### 5.1 Consolidated Self-Check Questions

#### Purpose

Ask at each phase to validate design, architecture, testing, and code quality.

#### Design Phase
- [ ] Can you explain your design in one sentence per component?
- [ ] Would this design accommodate 10x usage increase without major rewrites?
- [ ] Can a new team member understand the core flow in 30 minutes?
- [ ] Have you applied "Rule of Three" before abstracting?
- [ ] Does each abstraction earn its complexity tax?

#### Architecture Maturity
- [ ] Foundation: Can I explain data flow in <5 min? Everything convention-driven?
- [ ] Robustness: Are changes localized? Clear module boundaries?
- [ ] Scalability: Can new devs contribute in <1 day? Observability comprehensive?

#### Testing Quality
- [ ] Can tests run in isolation (no shared state)?
- [ ] Do tests fail for the right reason (behavior, not implementation)?
- [ ] Coverage ≥95% on business logic?
- [ ] Are mocks/stubs minimal (testing real behavior)?
- [ ] Can new developers understand test intent in 30 seconds?

#### Code Quality Audit
- [ ] Can a new developer understand this module in 15 minutes?
- [ ] Does each function/class have single, clear responsibility?
- [ ] Can this be tested without external systems?
- [ ] If requirements change, is modification localized?
- [ ] Would this code pass review by Python experts?

#### Refactoring Readiness
- [ ] Have I identified the core essence (what cannot be removed)?
- [ ] Can I list 3+ reasons why current code is complex?
- [ ] Would deleting this make the system simpler without breaking features?

### 5.2 Progressive Enhancement Strategy

#### Architectural maturity stages

1. **Foundation** (Rapid validation)
   - Goal: Validate ideas quickly
   - Approach: Convention over configuration, declarative over imperative
   - Success metric: Data flow explainable in 5 minutes

2. **Robustness** (Managing growth)
   - Goal: Handle increasing complexity gracefully
   - Approach: Domain-driven decomposition, composition over inheritance
   - Success metric: Changes localized to single modules

3. **Scalability** (Long-term sustainability)
   - Goal: Maintain comprehensibility at scale
   - Approach: Observability, immutable infrastructure, versioning
   - Success metric: New developers productive within one day

#### Migration trigger

Move to next stage when current approach creates more friction than value.

---

**Document Metadata:**

- **Status:** Active
- **Version:** v7.4 2026-02-11
- **Last Updated:** 2026-02-11
- **Lines:** 1137
- **Architecture:** Quick Reference + 5-layer decision model (Decision Matrix → Implementation → Context → Advanced → QA) + TL;DR card + ToC + Repo/SSOT + packaging + CLI policies
- **Primary Audience:** AI Agents (execution guidance)
- **Secondary Audience:** Human developers (reference)
- **Python Support:** 3.6-3.13 with backports
- **Decision Matrix:** 86 rules × 16 categories
- **Completeness:** Master Matrix + QA checklists cover SOLID/DRY/MECE, compat boundary, DI, testing/gates, repo hygiene, SSOT docs, packaging policy, CLI conventions
