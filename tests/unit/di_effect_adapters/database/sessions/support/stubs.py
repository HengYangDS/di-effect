"""Shared test doubles for database-session helpers."""

# ============================================================================
# Private Helpers
# ============================================================================


class Session:
    def __init__(self) -> None:
        self.closed = False
        self.committed = False
        self.rolled_back = False

    def close(self) -> None:
        self.closed = True

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.rolled_back = True


class AsyncSession:
    def __init__(self) -> None:
        self.closed = False
        self.committed = False
        self.rolled_back = False

    def close(self) -> None:
        self.closed = True

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None:
        self.rolled_back = True


class NoCloseSession:
    pass


class SessionNoCommit:
    def __init__(self) -> None:
        self.closed = False
        self.rolled_back = False

    def close(self) -> None:
        self.closed = True

    def rollback(self) -> None:
        self.rolled_back = True


class SessionNoRollback:
    def __init__(self) -> None:
        self.closed = False
        self.committed = False

    def close(self) -> None:
        self.closed = True

    def commit(self) -> None:
        self.committed = True


class AsyncSessionNoCommit:
    def __init__(self) -> None:
        self.closed = False
        self.rolled_back = False

    def close(self) -> None:
        self.closed = True

    async def rollback(self) -> None:
        self.rolled_back = True


class AsyncSessionNoRollback:
    def __init__(self) -> None:
        self.closed = False
        self.committed = False

    def close(self) -> None:
        self.closed = True

    async def commit(self) -> None:
        self.committed = True


class Connection:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True
