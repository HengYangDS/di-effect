---
apply: always
---

# Development Guidelines

- **Primary Audience:** AI Agents (execution guidance)
- **Secondary Audience:** Human developers (reference)

> **Design Philosophy:** "Transform complexity into simplicity through clear contracts, composable modules, and evolutionary design."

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

# Constants: UPPER_CASE
MAX_RETRY_COUNT = 3

# Strings: single quotes '
message = 'hello'

# F-strings/docstrings: double quotes "
name = f"User {id}"
"""Docstring with double quotes."""
```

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
| Data holder? | Simple value object (<5 fields, public/reused) | `di_effect_compat.patches.frozen` | No methods | [§3.1] |
| **Type System** |  |  |  |  |
| Type hints? | Public API | Always | Contract required | [§3.1] |
| Type hints? | Private/script | Optional | Internal only | [§3.1] |
| `list[T]` or `List[T]`? | Python 3.9+ | `list[T]` | Built-in generic | [§3.1] |
| `list[T]` or `List[T]`? | Python 3.6-3.8 | `List[T]` | Need import | [§3.1] |
| Circular import? | Type hints | `TYPE_CHECKING` | Zero runtime | [§3.1] |
| **Performance** |  |  |  |  |
| Optimize? | No data | Don't | Profile first | [§3.3] |
| Optimize? | >100ms + >100 calls/s | Do optimize | User visible | [§3.3] |
| EAFP or LBYL? | Normal | EAFP | Pythonic | [§3.2] |
| EAFP or LBYL? | Hot loop >1K iter/s | LBYL | No exception cost | [§3.2] |
| List or Generator? | <100K + multi-pass | List | Need index/len | [§3.2] |
| List or Generator? | >100K OR one-pass | Generator | O(1) memory | [§3.2] |
| `__slots__`? | <1K instances | No | Negligible | [§3.2] |
| `__slots__`? | >1K instances | Yes | 40-50% savings | [§3.2] |
| Cache? | Pure + small domain | `@cache` (`di_effect_compat.patches.cache`) | Unbounded | [§3.2] |
| Cache? | Impure or large | `@lru_cache(N)` (`functools.lru_cache`) | Bounded LRU | [§3.2] |
| **Quality** |  |  |  |  |
| Class size? | >10 methods OR >500 LOC | Split (SRP) | God object | [§3.3] |
| Function CCN? | >10 | Extract subs | Too complex | [§3.3] |
| Coverage? | Line <95% | Add tests | Business logic | [§3.3] |
| Coverage? | Branch <90% | Edge cases | All paths | [§3.3] |
| Doc? | Public API | Always | Behavior+usage | [§3.3] |
| Doc? | Trivial | Skip | `__eq__`/getters | [§3.3] |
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
| **Errors** |  |  |  |  |
| Validation? | User input | ValueError | Explicit | [§3.2] |
| Expected fail? | File/network | EAFP | Pythonic | [§3.2] |
| Contract? | Type/null wrong | TypeError | Fail fast | [§3.1] |
| **Data** |  |  |  |  |
| Immutable simple? | Config | `di_effect_compat.patches.frozen` | <5 fields | [§3.2] |
| Immutable complex? | Versions | `pyrsistent` | 40-60% save | [§3.2] |
| dict or class? | Internal + ephemeral (<3 fields) | dict | Ad-hoc | [§3.1] |
| dict or class? | Public/reused OR ≥3 fields | di_effect_compat.patches.frozen | Type safe | [§3.1] |

### 1.2 Before Commit Checklist

Run the canonical gates in the runbook:
- Tests: RUN-10.
- Lint: RUN-91 (ruff) or RUN-92 (flake8 for Python 3.6).
- Coverage: RUN-94.

**Verify:**
- ✅ All tests green
- ✅ Coverage ≥95% (line), ≥90% (branch)
- ✅ No ruff violations
- ✅ Code reduced OR complexity justified

---

## Layer 2: Implementation Reference

### 2.1 Structural Patterns (Protocol, ABC, Composition)

**Protocol vs ABC** (See §1.1 for decision criteria)

```python
from abc import ABC, abstractmethod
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
    def validate(self, value) -> bool: ...
    def validate_batch(self, values: list) -> list:
        return [self.validate(v) for v in values]
```

**Composition Over Inheritance** (Always prefer at depth >3)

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

**Paradigm Selection Matrix:**

```text
Has mutable state over time?
├─ YES → OOP (class with methods)
│   └─ Complex invariants? → Rich domain object
│       Simple data? → di_effect_compat.patches.frozen
└─ NO → FP (pure functions)
    └─ Data pipeline? → Comprehensions/generators
        Single operation? → Utility function
```

### 2.2 Behavioral Patterns (Strategy, Observer, Adapter)

**Strategy** - Multiple algorithms, runtime selection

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

**Observer** - Multiple components react to event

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

**Adapter** - Legacy interface compatibility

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

---

## Layer 3: Context & Rationale

### 3.1 Code Standards

**File Encoding & Line Endings**:

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only

**Feature Compatibility** (Python 3.6-3.13):

| Feature | Native | Backport | When |
|---------|--------|----------|------|
| Protocol | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| ParamSpec | 3.10+ | `typing_extensions>=4.0` | Decorator signatures |
| Literal | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| TYPE_CHECKING | 3.5.2+ | Built-in `typing` | Circular imports |
| cache / cached_property | 3.8+ / 3.9+ | `di_effect_compat.patches` | Always import from compat |

**Naming:**

```python
# Variables/functions: snake_case
user_count: int = 0
def calculate_total(items: list) -> Decimal: ...

# Classes: PascalCase
class UserProfile: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRY_COUNT: int = 3

# Private: leading underscore
_internal_cache: dict = {}

# Protocols: Adjective or NounStrategy
class Serializable(Protocol): ...
```

**Module Structure:**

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

**Docstring Format:**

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

**Type System:**

```python
from typing import TypeVar, overload, TYPE_CHECKING
from typing_extensions import Literal, ParamSpec, Protocol

# Generic: T = TypeVar('T')
# ParamSpec: Preserves decorator signatures
# @overload: Multiple signatures
# Literal: Restricted values ('lru', 'ttl')
# TYPE_CHECKING: Circular import fix (zero runtime cost)
```

### 3.2 Python Idioms

**Context Managers** (Always for resources, see Quick Ref)

```python
# ✅ Good: Automatic cleanup
with open('file.txt') as f:
    data = f.read()

# ❌ Bad: Leak risk
f = open('file.txt')
data = f.read()
f.close()  # May not execute
```

**Attrs** (Reduce boilerplate)

```python
from di_effect_compat.patches import frozen

@frozen
class Point:
    x: float
    y: float

    def translate(self, dx: float, dy: float) -> 'Point':
        return Point(self.x + dx, self.y + dy)
```

Project standard: use `di_effect_compat.patches.frozen` for data holders (wrapper over attrs with capability-driven slots guard for Generic + slots); do not use `dataclasses`. Use dict only for internal, ephemeral maps without a public contract.

**EAFP vs LBYL:**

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

**Caching:**

```python
from typing import Any
from di_effect_compat.patches import cache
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

**Memory Optimization:**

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

**Async Design** (I/O-bound only):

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

**Testing Strategy (Pyramid):** (Coverage thresholds in §1.1)

| Type | Ratio | Speed | Purpose |
|------|-------|-------|---------|
| Unit | 70% | <1ms | Functions/classes isolated, no I/O |
| Integration | 20% | <100ms | Module interactions, real dependencies |
| E2E | 10% | Seconds | Full system, business-critical paths |

**Coverage Thresholds:**
- Line: ≥95% (business logic, exclude trivial getters)
- Branch: ≥90% (all if/else paths)
- Mutation: ≥80% (tests catch real bugs)

**Documentation Hierarchy:**

| Level | Format | Required |
|-------|--------|----------|
| Module | `"""What + How to use"""` | Always |
| Class | `"""Responsibility + Architecture"""` | Always |
| Public method | `"""Behavior + Args/Returns/Raises + Example"""` | Always |
| Private method | Inline comment if non-obvious | Optional |
| Skip | `__eq__`, `__hash__`, trivial getters, `@overload` signatures | Never |

**Security Note:** Never include secrets, credentials, or sensitive data in docstrings. Use environment variables or secure vaults.

**Performance Profiling:**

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

**Optimization Gates (must pass BOTH):**
- Profiling evidence collected (cProfile/tracemalloc)
- At least one trigger is true:
  - Function >10ms AND >100 calls/sec (>1s total impact)
  - OR memory >100MB AND growing unbounded
  - OR user latency >100ms (perceptible delay)

### 3.4 Core Principles

**SSOT** (Single Source of Truth): Each concept has exactly one authoritative definition. All references point to it.

**MECE** (Mutually Exclusive, Collectively Exhaustive): Complete coverage, no overlap. Every concern has exactly one home.

**DRY** (Don't Repeat Yourself): Extract and abstract common patterns. Single point of change.

**SOLID** (See §2.1-2.3 for implementation patterns):
- **S** - Single Responsibility: One class, one reason to change
- **O** - Open/Closed: Extend via Protocol, don't modify core
- **L** - Liskov Substitution: Subtypes honor base contract
- **I** - Interface Segregation: Small, focused protocols (Readable, Writable)
- **D** - Dependency Inversion: Depend on Protocol, not concrete class

**Design Values:**
- **Zero-Overhead**: Profile before optimize (>10K ops/sec hot paths)
- **First Principles**: Question convention, pursue essence
- **Evolution**: Start simple, refactor on 3rd duplication (Rule of Three)

---

## Layer 4: Advanced Topics

### 4.1 Decision Frameworks

**Trade-off Hierarchy (High weight wins):**

| Factor | Weight | Decision Rule | Hard Constraint |
|--------|--------|---------------|-----------------|
| Simplicity | High | Fewer parts wins | >3 components = too complex |
| Maintainability | High | Understandable in 6mo wins | >15 min = refactor |
| Risk | High | Smaller blast radius wins | System-wide failure = no |
| Performance | Medium | Profiled >100ms wins | User lag = must fix |
| Extensibility | Medium | Supports next 2 features wins | Locked design = debt |

**Refactoring Priority** (See §1.1 for formula: `Priority = (Impact × Frequency) / Cost`)

**Scoring (1-10):** Impact (cosmetic → SOLID fix → architecture), Frequency (<10×/day → 1K×/day), Cost (<1hr → 8+hrs)

**Thresholds:** >15: Immediate | 10-15: Schedule | <10: Defer

### 4.2 Refactoring Strategies

**4-Phase Methodology:**

1. **Understand**: Characterization tests (>80%), bug patterns, dependency map
2. **Define**: Check SOLID/DRY/MECE (fix if >2 violations), match patterns (>30% complexity reduction)
3. **Implement**: Single principle/commit, tests green, reversible, <200 lines diff
4. **Validate**: LOC -20% (DRY), CCN <10, coupling -30% (DI), test speed <10% slower

**Rule of Three:** 1st → Concrete | 2nd → Tolerate | 3rd → **Abstract**

**Risk:** Low (<1d) → Tests green | Medium (1-3d) → Integration tests + review | High (1-2w) → Feature flags + rollout

**Refactoring Metrics** (Track monthly):

**Coupling Metrics:**
- Average dependencies per module: < 3 (excellent)
- Circular dependencies: 0 (mandatory)
- Import chain depth: ≤ 4

**Extensibility Metrics:**
- Protocol count trend (increasing = good)
- Hook coverage (% of key events with hooks)
- Plugin ecosystem health

**Code Quality:**
- Linting errors: 0
- Test coverage: ≥ 95%
- Type checking: 100% pass rate

### 4.3 API Evolution

**4-Phase Model:**

1. **Add** (v0.5): Keep old + add new side-by-side
2. **Document** (v0.5): Deprecation warnings + migration guide
3. **Deprecate** (v0.6-0.9): 3+ minor versions grace period
4. **Remove** (v1.0): Major version bump, old API deleted

**Versioning:** MAJOR (breaking) | MINOR (new features, compatible) | PATCH (bug fixes)

---

## Layer 5: Quality Assurance

### 5.1 Consolidated Self-Check Questions

**Ask at each phase to validate design, architecture, testing, and code quality.**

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

**Architectural maturity stages:**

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

**Migration trigger**: Move to next stage when current approach creates more friction than value.

---

**Document Metadata:**

- **Version:** v7.1 (Final) 2026-01-20
- **Lines:** 666 (from 1174 original, -43.3% compression)
- **Architecture:** 5-layer decision model (Quick Ref → Decision Matrix → Implementation → Context → Advanced → QA)
- **Primary Audience:** AI Agents (instant decision lookup, human reference)
- **Python Support:** 3.6-3.13 with backports
- **Completeness:** 95%+ verified (Master Matrix: 70+ rules × 10 categories, all SOLID/DRY/MECE patterns, complete testing/quality standards)
