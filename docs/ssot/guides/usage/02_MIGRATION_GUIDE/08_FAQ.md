# FAQ

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Q: Do I have to use Effect?

**A**: No. Effect is optional. You can use only Injector, similar to other DI frameworks:

```python
# Simple mode (like other frameworks)
from di_effect_core.injector.core import Injector
from di_effect_core.computation.core import Computation
from di_effect_core.runtime.effect import Effect
from di_effect_core.markers.injection import Inject
from di_effect_core.result.base import Result


class UserService:
    def hello(self) -> str:
        return "ok"


di = Injector()
di.register(UserService, lambda: UserService())
service = di.resolve(UserService)


# Effect mode (functional programming)
@Computation.from_function
def handler(service: Inject[UserService]) -> Result[Exception, str]:
    effect = Effect.pure(service.hello())
    return effect.run({})
```

### Q: How is performance?

**A**: di-effect-core uses progressive compilation; targets and measurements live in
guides/perf/01_BENCHMARKS.md. Expect faster warm runs after initial compilation; actual gains depend
on workload and environment.

See the P1-6 performance targets.

### Q: How do I test?

**A**: Use test doubles:

```python
# Production code
from typing import Any
from di_effect_core.injector.core import Injector
from di_effect_core.markers.injection import Inject


class Database:
    pass


class ProductionDatabase(Database):
    pass


class MockDatabase(Database):
    pass


class UserService:
    def __init__(self, db: Inject[Database]) -> None:
        self.db = db

    def get_user(self, user_id: int) -> object:
        return {"id": user_id}


di = Injector()
di.register(Database, lambda: ProductionDatabase())

# Test code
test_di = Injector()
test_di.register(Database, lambda: MockDatabase())
test_di.register(UserService)


# Use test_di in tests
def test_user_service() -> Any:
    service = test_di.resolve(UserService)
    assert service.get_user(1) is not None
```

### Q: How long does migration take?

**A**: It depends on project size:

- **Small** (\<1000 LOC): 1-2 days
- **Medium** (1000-10000 LOC): 1-2 weeks
- **Large** (>10000 LOC): 2-4 weeks

Recommended staged migration:

1. New features use di-effect-core
1. Migrate prior modules gradually
1. Run both frameworks in parallel for a while
