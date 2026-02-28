# Module Imports

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

```python
# Exceptions
from di_effect_core.exceptions.base import Error
from di_effect_core.exceptions.missing import DependencyNotFoundError

# Result
from di_effect_core.result.base import Result

# Effect
from di_effect_core.runtime.effect import Effect

# Computation
from di_effect_core.computation.core import Computation

# Injector
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_core.injector.threading import ThreadSafeInjector
from di_effect_core.injector.asyncio import AsyncInjector

# Dependency graph
from di_effect_core.graph.core import DependencyGraph

# Lazy
from di_effect_core.runtime.lazy import Lazy

# Keep symbols visible for quick reference tools.
_imports = (
    Error,
    DependencyNotFoundError,
    Result,
    Effect,
    Computation,
    Injector,
    Scope,
    ThreadSafeInjector,
    AsyncInjector,
    DependencyGraph,
    Lazy,
)
```

---
