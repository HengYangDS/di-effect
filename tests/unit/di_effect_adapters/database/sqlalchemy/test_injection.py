"""Tests for SQLAlchemy injection surface."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.database.sqlalchemy.injection as providers_module
from di_effect_adapters.database.sqlalchemy.engine import SqlAlchemyEngineConfig
from di_effect_adapters.database.sqlalchemy.engine import create_sqlalchemy_engine
from di_effect_adapters.database.sqlalchemy.execution import SqlAlchemyExecutor
from di_effect_adapters.database.sqlalchemy.sessionmaker import SqlAlchemySessionmakerConfig
from di_effect_adapters.database.sqlalchemy.sessionmaker import create_sqlalchemy_sessionmaker

# ============================================================================
# Tests
# ============================================================================


def test_sqlalchemy_di_providers(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    class FakeEngine:
        pass

    class FakeOrm:
        @staticmethod
        def sessionmaker(**kwargs: object) -> object:
            return ("sessionmaker", kwargs)

    class FakeSqlAlchemy:
        orm = FakeOrm

        @staticmethod
        def create_engine(url: object, **kwargs: object) -> object:
            calls.append((url, kwargs))
            return FakeEngine()

    monkeypatch.setattr(
        providers_module,
        "create_sqlalchemy_engine",
        lambda url, **kwargs: create_sqlalchemy_engine(url, module=FakeSqlAlchemy, **kwargs),
    )
    monkeypatch.setattr(
        providers_module,
        "create_sqlalchemy_sessionmaker",
        lambda engine, **kwargs: create_sqlalchemy_sessionmaker(
            engine,
            module=FakeSqlAlchemy,
            **kwargs,
        ),
    )

    config = SqlAlchemyEngineConfig(url="postgres://demo", create_kwargs={"pool_size": 1})
    sessionmaker_config = SqlAlchemySessionmakerConfig(sessionmaker_kwargs={"autoflush": False})

    from di_effect_core.injector.variants.core import Injector

    injector = Injector()
    engine_result = injector.run(providers_module.sqlalchemy_engine, configuration=config)
    engine = engine_result.unwrap()
    assert isinstance(engine, FakeEngine)

    executor_result = injector.run(providers_module.sqlalchemy_executor, configuration=config)
    executor = executor_result.unwrap()
    assert isinstance(executor, SqlAlchemyExecutor)

    sessionmaker_result = injector.run(
        providers_module.sqlalchemy_sessionmaker,
        configuration=config,
        sessionmaker_configuration=sessionmaker_config,
    )
    sessionmaker = sessionmaker_result.unwrap()
    assert sessionmaker[0] == "sessionmaker"
    assert sessionmaker[1]["autoflush"] is False
    assert isinstance(sessionmaker[1]["bind"], FakeEngine)
