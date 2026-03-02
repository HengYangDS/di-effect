"""Fake database and stream client modules for the connector example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

# ============================================================================
# Helpers
# ============================================================================


class _FakePsycopg2:
    """Private fake Psycopg2."""

    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('postgres', dsn, kwargs)


class _FakePyMySQL:
    """Private fake Py My S Q L."""

    @staticmethod
    def connect(**kwargs: Any) -> Any:
        return ('mysql', kwargs)


class _FakePyOdbc:
    """Private fake Py Odbc."""

    @staticmethod
    def connect(dsn: str, **kwargs: Any) -> Any:
        return ('mssql', dsn, kwargs)


class _FakeRedis:
    """Private fake Redis."""

    @staticmethod
    def from_url(url: str, **kwargs: Any) -> Any:
        return ('redis', 'url', url, kwargs)

    class Redis:
        def __init__(self, **kwargs: Any) -> None:
            self.kwargs = kwargs


class _FakeKafkaConsumer:
    """Private fake Kafka Consumer."""

    def __init__(self, *topics: str, **kwargs: Any) -> None:
        self.topics = topics
        self.kwargs = kwargs


class _FakeKafkaProducer:
    """Private fake Kafka Producer."""

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs


class _FakeKafka:
    """Private fake Kafka."""

    KafkaConsumer = _FakeKafkaConsumer
    KafkaProducer = _FakeKafkaProducer


class _FakePikaURLParameters:
    """Private fake Pika U R L Parameters."""

    def __init__(self, url: str) -> None:
        self.url = url


class _FakePikaConnection:
    """Private fake Pika Connection."""

    def __init__(self, params: Any) -> None:
        self.params = params


class _FakePika:
    """Private fake Pika."""

    URLParameters = _FakePikaURLParameters
    BlockingConnection = _FakePikaConnection


class _FakeDolphinDbSession:
    """Private fake Dolphin Db Session."""

    def __init__(self) -> None:
        self.connected = False
        self.args = None

    def connect(self, *args: Any) -> None:
        self.connected = True
        self.args = args


class _FakeDolphinDb:
    """Private fake Dolphin Db."""

    @staticmethod
    def session() -> Any:
        return _FakeDolphinDbSession()


class _FakeDuckDB:
    """Private fake Duck D B."""

    @staticmethod
    def connect(path: str, **kwargs: Any) -> Any:
        return ('duckdb', path, kwargs)
