"""Tests for database-session lifecycle helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sessions.hooks import close_session
from di_effect_adapters.database.sessions.hooks import close_session_async
from di_effect_adapters.database.sessions.hooks import commit_session
from di_effect_adapters.database.sessions.hooks import commit_session_async
from di_effect_adapters.database.sessions.hooks import rollback_session
from di_effect_adapters.database.sessions.hooks import rollback_session_async
from tests.unit.di_effect_adapters.database.sessions.support.stubs import AsyncSession
from tests.unit.di_effect_adapters.database.sessions.support.stubs import Session

# ============================================================================
# Tests
# ============================================================================


def test_close_session_uses_callback() -> None:
    calls = []
    session = Session()

    def close(value: object) -> None:
        calls.append(value)

    close_session(session, close)

    assert calls == [session]
    assert session.closed is False


def test_commit_session_falls_back_to_session_method() -> None:
    session = Session()

    commit_session(session, None)

    assert session.committed is True


def test_rollback_session_falls_back_to_session_method() -> None:
    session = Session()

    rollback_session(session, None)

    assert session.rolled_back is True


def test_close_session_is_noop_when_missing_method() -> None:
    close_session(object(), None)


@pytest.mark.asyncio
async def test_close_session_async_uses_callback() -> None:
    calls = []
    session = AsyncSession()

    async def close(value: object) -> None:
        calls.append(value)

    await close_session_async(session, close)

    assert calls == [session]
    assert session.closed is False


@pytest.mark.asyncio
async def test_commit_session_async_falls_back_to_async_method() -> None:
    session = AsyncSession()

    await commit_session_async(session, None)

    assert session.committed is True


@pytest.mark.asyncio
async def test_rollback_session_async_falls_back_to_async_method() -> None:
    session = AsyncSession()

    await rollback_session_async(session, None)

    assert session.rolled_back is True
