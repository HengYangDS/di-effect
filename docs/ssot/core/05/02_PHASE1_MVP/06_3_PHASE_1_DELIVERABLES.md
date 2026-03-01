# 05 Phase 1 Deliverables

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [05 Phase 1: MVP Implementation - 10 Days](../02_PHASE1_MVP.md)

| Deliverable   | Description                 |
| ------------- | --------------------------- |
| Working code  | 5 core modules (~400 lines) |
| Test suite    | 30+ test cases              |
| Example code  | examples/core/basic_di.py   |
| Documentation | README.md + API docs        |

**Demo script**:

```python
# examples/core/basic_di.py
from typing import Any
from di_effect_core.injector.core import Injector


class Database:
    def query(self, sql: Any) -> Any:
        return f"Result: {sql}"


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, user_id: Any) -> Any:
        return self.db.query(f"SELECT * WHERE id={user_id}")


# Configure DI
injector = Injector()
injector.register(Database, lambda: Database())
injector.register(UserService, lambda: UserService(injector.resolve(Database)))

# Use
service = injector.resolve(UserService)
user_row = service.get_user(123)
_ = user_row
```
