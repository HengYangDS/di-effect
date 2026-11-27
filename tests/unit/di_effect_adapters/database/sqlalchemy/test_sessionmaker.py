"""Tests for SQLAlchemy sessionmaker surface."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sqlalchemy.sessionmaker import SqlAlchemySessionmakerConfig
from di_effect_adapters.database.sqlalchemy.sessionmaker import create_sqlalchemy_sessionmaker

# ============================================================================
# Tests
# ============================================================================


def test_sqlalchemy_sessionmaker_config_copies_sessionmaker_kwargs() -> None:
    config = SqlAlchemySessionmakerConfig(sessionmaker_kwargs={"autoflush": False})

    assert config.sessionmaker_kwargs == {"autoflush": False}


def test_create_sqlalchemy_sessionmaker_uses_sessionmaker() -> None:
    calls = []

    class FakeOrm:
        @staticmethod
        def sessionmaker(**kwargs: object) -> object:
            calls.append(kwargs)
            return ("sessionmaker", kwargs)

    class FakeSqlAlchemy:
        orm = FakeOrm

    factory = create_sqlalchemy_sessionmaker(
        "engine",
        module=FakeSqlAlchemy,
        autoflush=False,
    )

    assert factory == ("sessionmaker", {"bind": "engine", "autoflush": False})
    assert calls == [{"bind": "engine", "autoflush": False}]


def test_create_sqlalchemy_sessionmaker_requires_orm() -> None:
    class FakeSqlAlchemy:
        orm = None

    with pytest.raises(AttributeError):
        create_sqlalchemy_sessionmaker("engine", module=FakeSqlAlchemy)


def test_create_sqlalchemy_sessionmaker_requires_sessionmaker() -> None:
    class FakeOrm:
        sessionmaker = None

    class FakeSqlAlchemy:
        orm = FakeOrm

    with pytest.raises(AttributeError):
        create_sqlalchemy_sessionmaker("engine", module=FakeSqlAlchemy)
