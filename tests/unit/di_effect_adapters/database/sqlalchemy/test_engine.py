"""Tests for SQLAlchemy engine surface."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sqlalchemy.engine import SqlAlchemyEngineConfig
from di_effect_adapters.database.sqlalchemy.engine import create_sqlalchemy_engine

# ============================================================================
# Tests
# ============================================================================


def test_sqlalchemy_engine_config_normalizes_url_and_create_kwargs() -> None:
    config = SqlAlchemyEngineConfig(
        url=' postgres://demo ',
        create_kwargs={'pool_size': 5},
    )

    assert config.url == 'postgres://demo'
    assert config.create_kwargs == {'pool_size': 5}


def test_create_sqlalchemy_engine_uses_create_engine() -> None:
    calls = []

    class FakeSqlAlchemy:
        @staticmethod
        def create_engine(url: object, **kwargs: object) -> str:
            calls.append((url, kwargs))
            return 'engine'

    result = create_sqlalchemy_engine(
        ' postgres://demo ',
        module=FakeSqlAlchemy,
        pool_size=5,
    )

    assert result == 'engine'
    assert calls == [('postgres://demo', {'pool_size': 5})]


def test_create_sqlalchemy_engine_requires_factory() -> None:
    class FakeSqlAlchemy:
        create_engine = None

    with pytest.raises(AttributeError):
        create_sqlalchemy_engine('postgres://demo', module=FakeSqlAlchemy)
