"""Tests for database connector helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.db.sqlalchemy._shared as _shared
from di_effect_adapters.db.duckdb import create_duckdb_connection
from di_effect_adapters.db.mssql import create_mssql_connection
from di_effect_adapters.db.mssql import create_mssql_pool
from di_effect_adapters.db.mysql import create_mysql_connection
from di_effect_adapters.db.mysql import create_mysql_pool
from di_effect_adapters.db.postgres import create_postgres_connection
from di_effect_adapters.db.postgres import create_postgres_pool
from di_effect_adapters.db.redis import create_redis_client
from di_effect_adapters.db.sql_builder import build_select_literal_sql
from di_effect_adapters.db.sqlalchemy.config import SqlAlchemyEngineConfig
from di_effect_adapters.db.sqlalchemy.config import SqlAlchemySessionConfig
from di_effect_adapters.db.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_adapters.db.sqlalchemy.engine import create_sqlalchemy_session_factory
from di_effect_adapters.db.sqlalchemy.executor import SqlAlchemyExecutor
from di_effect_adapters.db.sqlalchemy.executor import create_sqlalchemy_executor
from di_effect_adapters.db.sqlalchemy.providers import sqlalchemy_engine
from di_effect_adapters.db.sqlalchemy.providers import sqlalchemy_executor
from di_effect_adapters.db.sqlalchemy.providers import sqlalchemy_session_factory

# ============================================================================
# Tests
# ============================================================================


def test_create_postgres_connection_uses_connect():
    calls = []

    class FakePsycopg:
        @staticmethod
        def connect(dsn, **kwargs):
            calls.append((dsn, kwargs))
            return 'pg'

    result = create_postgres_connection(
        ' postgres://demo ', module=FakePsycopg, application_name='app'
    )
    assert result == 'pg'
    assert calls == [('postgres://demo', {'application_name': 'app'})]


def test_create_postgres_connection_requires_connect():
    class FakePsycopg:
        connect = None

    with pytest.raises(AttributeError):
        create_postgres_connection('postgres://demo', module=FakePsycopg)


def test_create_postgres_pool_uses_pool_factory():
    calls = []

    class FakePool:
        def __init__(self, minconn, maxconn, dsn, **kwargs):
            calls.append((minconn, maxconn, dsn, kwargs))

    class FakePsycopg:
        class pool:
            ThreadedConnectionPool = FakePool

    pool = create_postgres_pool(' postgres://demo ', min_size=1, max_size=2, module=FakePsycopg)
    assert isinstance(pool, FakePool)
    assert calls == [(1, 2, 'postgres://demo', {})]


def test_create_postgres_pool_rejects_invalid_sizes():
    with pytest.raises(ValueError):
        create_postgres_pool('postgres://demo', min_size=0, max_size=1, module=object())
    with pytest.raises(ValueError):
        create_postgres_pool('postgres://demo', min_size=1, max_size=0, module=object())
    with pytest.raises(ValueError):
        create_postgres_pool('postgres://demo', min_size=2, max_size=1, module=object())


def test_create_postgres_pool_requires_factory():
    class FakePsycopg:
        pool = None

    with pytest.raises(AttributeError):
        create_postgres_pool('postgres://demo', module=FakePsycopg, pool_factory=None)


def test_create_duckdb_connection_uses_connect():
    calls = []

    class FakeDuckDB:
        @staticmethod
        def connect(path, **kwargs):
            calls.append((path, kwargs))
            return 'duckdb'

    result = create_duckdb_connection(' analytics.db ', module=FakeDuckDB, read_only=True)
    assert result == 'duckdb'
    assert calls == [('analytics.db', {'read_only': True})]


def test_create_duckdb_connection_requires_connect():
    class FakeDuckDB:
        connect = None

    with pytest.raises(AttributeError):
        create_duckdb_connection('analytics.db', module=FakeDuckDB)


def test_create_mysql_connection_uses_connect():
    calls = []

    class FakeMySQL:
        @staticmethod
        def connect(**kwargs):
            calls.append(kwargs)
            return 'mysql'

    result = create_mysql_connection(
        'localhost',
        user='root',
        password='secret',
        database='db',
        port=3307,
        module=FakeMySQL,
        charset='utf8',
    )
    assert result == 'mysql'
    assert calls == [
        {
            'host': 'localhost',
            'user': 'root',
            'password': 'secret',
            'database': 'db',
            'port': 3307,
            'charset': 'utf8',
        }
    ]


def test_create_mysql_pool_reuses_connections():
    calls = []

    class FakeMySQL:
        @staticmethod
        def connect(**kwargs):
            calls.append(kwargs)
            return f'conn-{len(calls)}'

    pool = create_mysql_pool('localhost', module=FakeMySQL, max_size=1)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()
    assert first == second
    pool.release(second)


def test_create_mysql_connection_rejects_bad_port():
    with pytest.raises(ValueError):
        create_mysql_connection('localhost', port=0, module=object())


def test_create_mssql_connection_uses_connect():
    calls = []

    class FakeOdbc:
        @staticmethod
        def connect(dsn, **kwargs):
            calls.append((dsn, kwargs))
            return 'mssql'

    result = create_mssql_connection('Driver=SQL;', module=FakeOdbc, autocommit=True)
    assert result == 'mssql'
    assert calls == [('Driver=SQL;', {'autocommit': True})]


def test_create_mssql_connection_requires_connect():
    class FakeOdbc:
        connect = None

    with pytest.raises(AttributeError):
        create_mssql_connection('Driver=SQL;', module=FakeOdbc)


def test_create_mssql_pool_reuses_connections():
    calls = []

    class FakeOdbc:
        @staticmethod
        def connect(dsn, **kwargs):
            calls.append((dsn, kwargs))
            return f'conn-{len(calls)}'

    pool = create_mssql_pool('Driver=SQL;', module=FakeOdbc, max_size=1)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()
    assert first == second
    pool.release(second)


def test_create_redis_client_prefers_url():
    calls = []

    class FakeRedis:
        @staticmethod
        def from_url(url, **kwargs):
            calls.append((url, kwargs))
            return 'redis-url'

    client = create_redis_client(url='redis://localhost/0', module=FakeRedis, socket_timeout=1)
    assert client == 'redis-url'
    assert calls == [('redis://localhost/0', {'socket_timeout': 1})]


def test_create_redis_client_falls_back_when_from_url_missing():
    calls = []

    class FakeRedis:
        class Redis:
            def __init__(self, **kwargs):
                calls.append(kwargs)

    client = create_redis_client(url='redis://localhost/0', module=FakeRedis)
    assert isinstance(client, FakeRedis.Redis)
    assert calls == [{}]


def test_create_redis_client_uses_class():
    calls = []

    class FakeRedis:
        class Redis:
            def __init__(self, **kwargs):
                calls.append(kwargs)

    client = create_redis_client(host='localhost', port=6379, db=1, module=FakeRedis)
    assert isinstance(client, FakeRedis.Redis)
    assert calls == [{'host': 'localhost', 'port': 6379, 'db': 1}]


def test_create_redis_client_requires_class():
    class FakeRedis:
        Redis = None

    with pytest.raises(AttributeError):
        create_redis_client(host='localhost', port=6379, module=FakeRedis)


def test_create_redis_client_rejects_bad_port():
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', port=0, module=object())


def test_create_redis_client_rejects_bad_db():
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', db=-1, module=object())


def test_create_sqlalchemy_engine_uses_create_engine():
    calls = []

    class FakeSqlAlchemy:
        @staticmethod
        def create_engine(url, **kwargs):
            calls.append((url, kwargs))
            return 'engine'

    result = create_sqlalchemy_engine(' postgres://demo ', module=FakeSqlAlchemy, pool_size=5)
    assert result == 'engine'
    assert calls == [('postgres://demo', {'pool_size': 5})]


def test_create_sqlalchemy_session_factory_uses_sessionmaker():
    calls = []

    class FakeOrm:
        @staticmethod
        def sessionmaker(**kwargs):
            calls.append(kwargs)
            return ('sessionmaker', kwargs)

    class FakeSqlAlchemy:
        orm = FakeOrm

    factory = create_sqlalchemy_session_factory('engine', module=FakeSqlAlchemy, autoflush=False)
    assert factory == ('sessionmaker', {'bind': 'engine', 'autoflush': False})
    assert calls == [{'bind': 'engine', 'autoflush': False}]


def test_sqlalchemy_engine_config_normalizes_url():
    config = SqlAlchemyEngineConfig(url=' postgres://demo ', engine_kwargs={'pool_size': 5})
    assert config.url == 'postgres://demo'
    assert config.engine_kwargs == {'pool_size': 5}


def test_sqlalchemy_session_config_copies_kwargs():
    config = SqlAlchemySessionConfig(session_kwargs={'autoflush': False})
    assert config.session_kwargs == {'autoflush': False}


def test_create_sqlalchemy_engine_requires_factory():
    class FakeSqlAlchemy:
        create_engine = None

    with pytest.raises(AttributeError):
        create_sqlalchemy_engine('postgres://demo', module=FakeSqlAlchemy)


def test_create_sqlalchemy_session_factory_requires_orm():
    class FakeSqlAlchemy:
        orm = None

    with pytest.raises(AttributeError):
        create_sqlalchemy_session_factory('engine', module=FakeSqlAlchemy)


def test_create_sqlalchemy_session_factory_requires_sessionmaker():
    class FakeOrm:
        sessionmaker = None

    class FakeSqlAlchemy:
        orm = FakeOrm

    with pytest.raises(AttributeError):
        create_sqlalchemy_session_factory('engine', module=FakeSqlAlchemy)


def test_sqlalchemy_executor_requires_text():
    class FakeEngine:
        def begin(self):
            return None

    class FakeSqlAlchemy:
        text = None

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    with pytest.raises(AttributeError):
        executor.execute_sql(build_select_literal_sql('1'))


def test_sqlalchemy_executor_rejects_bad_params():
    class FakeEngine:
        def begin(self):
            return None

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql):
            return sql

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    with pytest.raises(TypeError):
        executor.execute_sql(build_select_literal_sql('1'), params=['bad'])


def test_sqlalchemy_executor_fetch_sql_uses_all():
    calls = []

    class FakeResult:
        def all(self):
            return [('row', 1)]

    class ConnectionContext:
        def __init__(self, conn):
            self._conn = conn

        def __enter__(self):
            return self._conn

        def __exit__(self, exc_type, exc, traceback):
            return False

    class FakeConnection:
        def execute(self, statement, params):
            calls.append((statement, params))
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql):
            return f'text:{sql}'

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    select_sql = build_select_literal_sql('1')
    rows = executor.fetch_sql(select_sql, {'x': 1})
    assert rows == [('row', 1)]
    assert calls == [('text:{0}'.format(select_sql), {'x': 1})]


def test_sqlalchemy_executor_fetch_sql_requires_fetch():
    class FakeResult:
        pass

    class ConnectionContext:
        def __init__(self, conn):
            self._conn = conn

        def __enter__(self):
            return self._conn

        def __exit__(self, exc_type, exc, traceback):
            return False

    class FakeConnection:
        def execute(self, statement, params):
            return FakeResult()

    class FakeEngine:
        def connect(self):
            return ConnectionContext(FakeConnection())

    class FakeSqlAlchemy:
        @staticmethod
        def text(sql):
            return sql

    executor = SqlAlchemyExecutor(engine=FakeEngine(), module=FakeSqlAlchemy)
    with pytest.raises(AttributeError):
        executor.fetch_sql(build_select_literal_sql('1'))


def test_create_sqlalchemy_executor_helper():
    executor = create_sqlalchemy_executor('engine')
    assert isinstance(executor, SqlAlchemyExecutor)


def test_sqlalchemy_di_providers(monkeypatch):
    calls = []

    class FakeEngine:
        pass

    class FakeOrm:
        @staticmethod
        def sessionmaker(**kwargs):
            return ('sessionmaker', kwargs)

    class FakeSqlAlchemy:
        orm = FakeOrm

        @staticmethod
        def create_engine(url, **kwargs):
            calls.append((url, kwargs))
            return FakeEngine()

    monkeypatch.setattr(_shared._SQLALCHEMY, 'require', lambda *_args, **_kwargs: FakeSqlAlchemy)

    config = SqlAlchemyEngineConfig(url='postgres://demo', engine_kwargs={'pool_size': 1})
    session_config = SqlAlchemySessionConfig(session_kwargs={'autoflush': False})

    from di_effect_core.injector import Injector

    injector = Injector()
    engine_result = injector.run(sqlalchemy_engine, configuration=config)
    engine = engine_result.unwrap()
    assert isinstance(engine, FakeEngine)

    executor_result = injector.run(sqlalchemy_executor, configuration=config)
    executor = executor_result.unwrap()
    assert isinstance(executor, SqlAlchemyExecutor)

    session_result = injector.run(
        sqlalchemy_session_factory,
        configuration=config,
        session_configuration=session_config,
    )
    session_factory = session_result.unwrap()
    assert session_factory[0] == 'sessionmaker'
    assert session_factory[1]['autoflush'] is False
    assert isinstance(session_factory[1]['bind'], FakeEngine)
