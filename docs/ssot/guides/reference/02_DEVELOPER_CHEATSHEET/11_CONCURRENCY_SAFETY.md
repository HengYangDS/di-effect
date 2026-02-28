# Concurrency Safety

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

### Single-threaded - default

```python
from di_effect_core.injector.core import Injector

injector = Injector()  # no locks, fastest
```

### Multi-threaded

```python
from typing import Any
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.registry.scope import Scope
import threading


class Databasee:
    pass


# ADR-012: lock-free reads + scope write locks
injector = ThreadSafeInjector()

injector.register(Databasee, lambda: Databasee(), scope=Scope.SINGLETON)


def worker() -> Any:
    db = injector.resolve(Databasee)
    _ = db


threads = [threading.Thread(target=worker) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

### Async

```text
# ADR-010: AsyncInjector + ScopeManager + contextvars
async_injector = AsyncInjector()
result = await async_injector.run(handler)
```

---
