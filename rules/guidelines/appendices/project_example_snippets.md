# Project Example Snippets

Project-flavored examples referenced in Layer 2. Do not copy import paths from them. Use SSOT
Reference Map for authoritative paths and policy details.

---

## Snippets

### Protocol vs ABC

```python
from abc import ABC, abstractmethod
from typing import Any, List
from typing_extensions import Protocol, runtime_checkable


@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict: ...


class User:
    def to_dict(self) -> dict:
        return {"name": "Alice"}


assert isinstance(User(), Serializable)  # OK


class BaseValidator(ABC):
    @abstractmethod
    def validate(self, value: Any) -> bool: ...
    def validate_batch(self, values: List[Any]) -> List[bool]:
        return [self.validate(v) for v in values]
```

### Composition Over Inheritance

```python
# Bad: 4 levels
class Animal: ...


class Mammal(Animal): ...


class Dog(Mammal): ...


class Retriever(Dog): ...


# Good: Composition
class Retriever:
    def __init__(self) -> None:
        self.locomotion = WalkBehavior()
        self.vocalization = BarkBehavior()
```

### Strategy Pattern

```python
from typing import Any, List, Type, TypeVar
from typing_extensions import Protocol

T = TypeVar("T")


class CastStrategy(Protocol):
    def can_cast(self, value: Any, target: type) -> bool: ...
    def cast(self, value: Any, target: type) -> Any: ...


def cast(value: Any, target: Type[T], strategies: List[CastStrategy]) -> T:
    for s in strategies:
        if s.can_cast(value, target):
            return s.cast(value, target)
    raise TypeError(f"Cannot cast {type(value)} to {target}")
```

### Observer Pattern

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

### Adapter Pattern

```python
from typing import Any


class SourceUserData:
    def get_user_info(self) -> Any:
        return {"userName": "Alice", "userAge": 30}


class ModernDataAdapter:
    def __init__(self, source: SourceUserData) -> None:
        self._source = source

    def get_user(self) -> User:
        info = self._source.get_user_info()
        return User(name=info["userName"], age=info["userAge"])
```

### DI 3-Layer Model

```python
# Layer 1: Protocol-Based (compile-time type safety)
from typing import Any


class DataProcessor:
    def __init__(self, storage: Serializable) -> None:
        self.storage = storage

    def process(self) -> dict:
        return self.storage.to_dict()


# Layer 2: Hook-Based (runtime extensibility)
from di_effect_core.hooks.core import hookimpl  # project hook system


class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        log_metrics(error)


# Layer 3: Lazy Loading (optional dependencies)
from di_effect_core.optional.core import optional  # project optional-dep helper

pandas = optional("pandas", ">=1.0")


def process_data(data: Any) -> Any:
    if pandas.available:
        return pandas.DataFrame(data).groupby("key").sum()
    return manual_groupby(data)
```

### Dependency Markers

```python
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value


class Service:
    def __init__(
        self,
        repo: Inject[Repo],  # DI dependency
        timeout: Param[int],  # runtime-only param
        region: Value[str],  # NameKey from param name
        dsn: ConfigKey[str],  # NameKey with "config." prefix
    ) -> None:
        self.repo = repo
        self.timeout = timeout
        self.region = region
        self.dsn = dsn
```

### Lazy Cycle Break

```python
from di_effect_core.markers.injection import Inject
from di_effect_core.runtime.lazy import Lazy  # project Lazy wrapper


class A:
    def __init__(self, b: Inject[Lazy["B"]]) -> None:
        self._b = b


class B:
    def __init__(self, a: Inject[Lazy[A]]) -> None:
        self._a = a

    def use_a(self) -> None:
        a = self._a.get()
        ...
```

### Core Runtime Contracts

```python
from di_effect_core.computation.core import Computation  # core abstractions
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Param
from di_effect_core.runtime.effect import Effect
from di_effect_core.result.base import Result


def handler(limit: Param[int]) -> Result[ValueError, int]:
    if limit < 0:
        return Result.failure(ValueError("limit must be >=0"))
    return Result.success(limit)


effect = Effect.pure(1).map(lambda x: x + 1)
result = effect.run({})  # Result[Exception, int]

comp = Computation.from_function(handler)
injector = Injector()
result = injector.run(comp, limit=1)
```

### Naming Conventions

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

### Module Structure

```python
"""Module docstring: what it does and how to use it."""

# Imports: stdlib -> third-party -> first-party
import sys
from typing_extensions import Protocol
from myproject.core import base

# Exports
__all__ = ["PublicClass", "public_function"]
# Types & Constants
DEFAULT_TIMEOUT: int = 30


# Public API
class PublicClass: ...


def public_function(): ...
def _private_helper(): ...


# Module state (contiguous, last block)
_state = {}
```

### Docstring Format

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

### Type System

```python
from typing import TypeVar, overload, TYPE_CHECKING
from typing_extensions import Literal, ParamSpec, Protocol

# Generic: T = TypeVar('T')
# ParamSpec: Preserves decorator signatures
# @overload: Multiple signatures
# Literal: Restricted values ('lru', 'ttl')
# TYPE_CHECKING: Circular import fix (zero runtime cost)
```

### Context Managers

```python
# Good: Automatic cleanup
with open("file.txt") as f:
    data = f.read()

# Bad: Leak risk
f = open("file.txt")
data = f.read()
f.close()  # May not execute
```

### Attrs

```python
from di_effect_compat.attrs import frozen  # import path per SSOT Reference Map


@frozen
class Point:
    x: float
    y: float

    def translate(self, dx: float, dy: float) -> "Point":
        return Point(self.x + dx, self.y + dy)
```

### EAFP vs LBYL

```python
# EAFP (default, Pythonic)
try:
    return obj.to_dict()
except AttributeError:
    return obj.__dict__

# LBYL (hot loops only, >1K iter/sec)
if hasattr(obj, "to_dict"):
    return obj.to_dict()
```

### Caching

```python
from typing import Any
from di_effect_compat.cache import cache  # import path per SSOT Reference Map
from functools import lru_cache


# @cache: Pure functions, bounded domain <= 1K keys
@cache
def fibonacci(n: Any) -> Any:
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


# @lru_cache: Bounded cache, LRU eviction
@lru_cache(maxsize=1000)
def get_user(user_id: int) -> Any:
    return db.query(User).get(user_id)
```

### Memory Optimization

```python
# __slots__: 40-50% memory for >1K instances
from typing import Any


class Point:
    __slots__ = ("x", "y")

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

### MapBackend

```python
from di_effect_compat.map_backend import (
    map_backend,
)  # import path per SSOT Reference Map

state = map_backend()
state = state.set("key", "value")
```

### Async Design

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

### Performance Profiling

```python
# CPU: cProfile + pstats
import cProfile, pstats

profiler = cProfile.Profile()
profiler.enable()
expensive_function()
profiler.disable()
pstats.Stats(profiler).sort_stats("cumulative").print_stats(10)

# Memory: tracemalloc
import sys
import tracemalloc

tracemalloc.start()
# ... run code ...
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics("lineno")[:10]:
    sys.stdout.write(f"{stat.filename}:{stat.lineno} - {stat.size / 1024:.1f} KB\n")
```
