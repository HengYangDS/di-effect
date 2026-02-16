"""Basic sync Injector example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_core.injector.core import Injector

# ============================================================================
# Helpers
# ============================================================================


class Database:
    def query(self, sql: Any) -> Any:
        return f'Result: {sql}'


class UserService:
    def __init__(self, db: Database) -> None:
        self.db = db

    def get_user(self, user_id: Any) -> Any:
        return self.db.query(f'SELECT * WHERE id={user_id}')


def build_basic_di_demo() -> Any:
    injector = Injector()
    injector.register(Database, lambda: Database())
    injector.register(UserService, lambda: UserService(injector.resolve(Database)))

    service = injector.resolve(UserService)
    return service.get_user(123)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    build_basic_di_demo()
