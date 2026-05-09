"""Tests for DocOS git-history runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from datetime import date
from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.docs.docos.runtime.history as doc_history
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_resolve_git_last_modified_date_returns_none_without_git(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doc_history.shutil, 'which', lambda _name: None)

    assert doc_history.resolve_git_last_modified_date('docs/README.md', Path()) is None


def test_resolve_git_last_modified_date_parses_git_iso_timestamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doc_history.shutil, 'which', lambda _name: '/usr/bin/git')
    monkeypatch.setattr(
        doc_history,
        'run_command',
        lambda *args, **kwargs: TestNamespace(
            returncode=0,
            stdout='2026-03-25T08:09:10+00:00\n',
            stderr='',
        ),
    )

    assert doc_history.resolve_git_last_modified_date('docs/README.md', Path()) == date(
        2026,
        3,
        25,
    )


def test_resolve_git_last_modified_date_returns_none_on_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(doc_history.shutil, 'which', lambda _name: '/usr/bin/git')

    def _raise_timeout(*args: object, **kwargs: object) -> NoReturn:  # noqa: ANN001
        raise subprocess.TimeoutExpired(cmd='git', timeout=10)

    monkeypatch.setattr(doc_history, 'run_command', _raise_timeout)

    assert doc_history.resolve_git_last_modified_date('docs/README.md', Path()) is None


def test_resolve_last_modified_resolver_uses_override() -> None:
    override = lambda _path, _root: date(2026, 4, 1)

    assert doc_history.resolve_last_modified_resolver(override) is override


def test_resolve_last_modified_resolver_defaults_to_git_runtime() -> None:
    assert (
        doc_history.resolve_last_modified_resolver(None)
        is doc_history.resolve_git_last_modified_date
    )
