"""Fake database and stream client modules for the connector example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

# ============================================================================
# Helpers
# ============================================================================


class _FakePsycopg2:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('postgres', dsn, kwargs)


class _FakePyMySQL:
    @staticmethod
    def connect(**kwargs: Any) -> Any:
        return ('mysql', kwargs)


class _FakePyOdbc:
    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('mssql', dsn, kwargs)


class _FakeRedis:
    @staticmethod
    def from_url(url: str, **kwargs: Any) -> Any:
        return ('redis', 'url', url, kwargs)

    class Redis:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs


class _FakeKafkaConsumer:
    def __init__(self, *topics: str, **kwargs: Any) -> None:
        self.topics = topics
        self.kwargs = kwargs


class _FakeKafkaProducer:
    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class _FakeKafka:
    KafkaConsumer = _FakeKafkaConsumer
    KafkaProducer = _FakeKafkaProducer


class _FakePikaURLParameters:
    def __init__(self, url: str) -> None:
        self.url = url


class _FakePikaConnection:
    def __init__(self, params: Any) -> None:
        self.params = params


class _FakePika:
    URLParameters = _FakePikaURLParameters
    BlockingConnection = _FakePikaConnection


class _FakeDolphinDbSession:
    def __init__(self) -> None:
        self.connected = False
        self.args = None

    def connect(self, *args: Any) -> None:
        self.connected = True
        self.args = args


class _FakeDolphinDb:
    @staticmethod
    def session() -> Any:
        return _FakeDolphinDbSession()


class _FakeDuckDB:
    @staticmethod
    def connect(path: str, **kwargs: Any) -> Any:
        return ('duckdb', path, kwargs)
