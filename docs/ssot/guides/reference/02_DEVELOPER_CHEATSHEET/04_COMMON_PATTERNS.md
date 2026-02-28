# Common Patterns

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Register Dependencies

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Databasee:
    def __init__(self, conn: str) -> None:
        self.conn = conn


class Logger:
    pass


class RequestContext:
    pass


class TenantState:
    pass


# Create an Injector
injector = Injector()

# SINGLETON (default)
injector.register(Databasee, lambda: Databasee("conn"))

# TRANSIENT (new instance each time)
injector.register(Logger, lambda: Logger(), Scope.TRANSIENT)

# REQUEST (request scope)
injector.register(RequestContext, lambda: RequestContext(), Scope.REQUEST)

# SESSION (session scope)
injector.register(TenantState, lambda: TenantState(), Scope.SESSION)
```

### Resolve Dependencies

```python
from typing import Any
from di_effect_core.injector.core import Injector


class Databasee:
    pass


class Cache:
    pass


# Create an Injector
injector = Injector()

# Resolve directly
db = injector.resolve(Databasee)

# Resolve in batch
resolved_dependencies = injector.resolve_all({"db": Databasee, "cache": Cache})

# Resolve with overrides (use run)
test_config = object()


def handler(config: Any) -> Any:
    return config


result = injector.run(handler, config=test_config)
```

### Circular Dependencies

```python
from typing import Any
from di_effect_core.runtime.lazy import Lazy
from di_effect_core.markers.injection import Inject


# Incorrect: direct cycle
class A1:
    def __init__(self, b: Inject["B1"]) -> None:
        self.b = b


class B1:
    def __init__(self, a: Inject[A1]) -> None:
        self.a = a


# Correct: break the cycle with Lazy
class A:
    def __init__(self, b: Lazy[Inject["B"]]) -> None:
        self.b = b

    def use_b(self) -> Any:
        return self.b.get().method()  # deferred resolve


class B:
    def __init__(self, a: Inject[A]) -> None:
        self.a = a
```

---
