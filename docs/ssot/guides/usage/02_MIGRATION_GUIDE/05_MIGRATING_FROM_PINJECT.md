# Migrating from pinject

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework Migration Guide](../02_MIGRATION_GUIDE.md)

## Basic binding

**pinject**:

```python
from typing import Any
import pinject


class Database:
    pass


class DatabaseSpec(pinject.BindingSpec):
    def configure(self, register: Any) -> Any:
        register("database", to_class=Database, in_scope=pinject.SINGLETON)


obj_graph = pinject.new_object_graph(binding_specs=[DatabaseSpec()])
```

**di_effect_core**:

```python
from di_effect_core.injector.core import Injector
from di_effect_core.registry.scope import Scope


class Database:
    pass


di = Injector()

di.register(Database, lambda: Database(), scope=Scope.SINGLETON)
```

### Implicit binding

**pinject**:

```python
# pinject auto-discovers dependencies
from typing import Any
import pinject

obj_graph = pinject.new_object_graph()


class UserService:
    def __init__(self, database: Any) -> None:  # auto-injected
        self.database = database


service = obj_graph.provide(UserService)
```

**di_effect_core**:

```python
# di-effect-core requires explicit registration (safer)
from di_effect_core.injector.core import Injector


class Database:
    pass


class UserService:
    def __init__(self, database: Database) -> None:
        self.database = database


di = Injector()

di.register(Database, lambda: Database())
di.register(UserService, lambda: UserService(database=di.resolve(Database)))

service = di.resolve(UserService)
```

### Migration checklist (continued 3)

- [ ] Convert BindingSpec to register() calls
- [ ] Declare all dependencies explicitly (pinject implicit -> di-effect-core explicit)
- [ ] Convert in_scope=SINGLETON -> scope=SINGLETON
- [ ] Replace provide() with resolve()
- [ ] Add type annotations (required by di-effect-core)
