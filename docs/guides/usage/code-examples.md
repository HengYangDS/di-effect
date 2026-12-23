---
subject: di-effect:guides:usage:code-examples
role: how-to
state: canonical
relations:
  part_of: README.md
---

# Core Code Examples

A first example of the container, and where the other examples are.

## First Injection

`register` with a class and no factory builds the class through its constructor and resolves every
parameter marked `Inject[...]`.

```python
import logging

from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject

logging.basicConfig(level="INFO", format="%(message)s")
logger = logging.getLogger(__name__)


# Define services
class Database:
    def query(self, sql: str) -> str:
        return f"Result for: {sql}"


class UserService:
    def __init__(self, db: Inject[Database]):
        self.db = db

    def get_user(self, user_id: int) -> str:
        return self.db.query(f"SELECT * FROM users WHERE id={user_id}")


# Create injector and register services
injector = Injector()
injector.register(Database)
injector.register(UserService)

# Resolve and use
user_service = injector.resolve(UserService)
logger.info(user_service.get_user(1))
```

## More Examples

- [Application Patterns](application-patterns.md): sixteen patterns for the assembly code of an
  application, and
  [SystemSpec and Pipeline Patterns](application-patterns/system-spec-and-pipeline-patterns.md),
  which describe a system as data.
- [Migration Guide](migration-guide.md): the same registrations written for dependency-injector,
  injector and pinject, and for di-effect.
- [`examples/`](../../../examples/README.md): the runnable example modules of the repository, with
  the command that runs one.
