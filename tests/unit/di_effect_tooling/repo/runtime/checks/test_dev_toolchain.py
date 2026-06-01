"""Tests for interpreter-aware dev-toolchain readiness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.repo.runtime.checks.cli.dev_toolchain as dev_toolchain

# ============================================================================
# Tests
# ============================================================================


def test_required_modules_follow_interpreter_markers() -> None:
    assert dev_toolchain._required_modules_for_version((3, 6)) == (
        ('pytest', 'pytest'),
        ('mypy', 'mypy'),
    )
    assert dev_toolchain._required_modules_for_version((3, 9)) == (
        ('pytest', 'pytest'),
        ('mypy', 'mypy'),
        ('ruff', 'ruff'),
        ('build', 'build'),
    )
    assert dev_toolchain._required_modules_for_version((3, 10)) == (
        ('pytest', 'pytest'),
        ('mypy', 'mypy'),
        ('ruff', 'ruff'),
        ('build', 'build'),
        ('pre_commit', 'pre_commit'),
    )


def test_mdformat_probe_skips_legacy_interpreters(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_probe(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('mdformat probe should be skipped')

    monkeypatch.setattr(dev_toolchain, '_active_python_version', lambda: (3, 8))
    monkeypatch.setattr(dev_toolchain, 'ensure_mdformat_runtime', fail_probe)

    assert dev_toolchain._check_mdformat_runtime(Path('/repo')) is None


def test_mdformat_probe_reports_modern_runtime_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_probe(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError('missing mdformat')

    monkeypatch.setattr(dev_toolchain, '_active_python_version', lambda: (3, 9))
    monkeypatch.setattr(dev_toolchain, 'ensure_mdformat_runtime', fail_probe)

    assert dev_toolchain._check_mdformat_runtime(Path('/repo')) == (
        'mdformat runtime unavailable: missing mdformat'
    )


def test_collect_issues_reports_runtime_import_probe_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dev_toolchain, '_required_modules_for_version', lambda _version: ())
    monkeypatch.setattr(dev_toolchain, '_active_python_version', lambda: (3, 12))
    monkeypatch.setattr(dev_toolchain, '_check_mdformat_runtime', lambda _root: None)
    monkeypatch.setattr(
        dev_toolchain,
        'RUNTIME_IMPORT_PROBES',
        (('broken probe', ('missing_runtime_probe_module',)),),
    )

    assert dev_toolchain._collect_issues(Path('/repo')) == [
        'import failed for broken probe: missing_runtime_probe_module: '
        "No module named 'missing_runtime_probe_module'"
    ]


def test_pydoclint_runtime_import_probe_prepares_adapter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import docstring_parser.common as common

    monkeypatch.delattr(common, 'ATTR_KEYWORDS', raising=False)
    monkeypatch.delattr(common, 'DocstringAttr', raising=False)
    monkeypatch.delattr(common, 'DocstringYields', raising=False)

    issue = dev_toolchain._runtime_import_issue(
        dev_toolchain._PYDOCLINT_COMPAT_LABEL,
        ('pydoclint.utils.doc',),
    )

    assert issue is None
    assert hasattr(common, 'ATTR_KEYWORDS')
    assert hasattr(common, 'DocstringAttr')
    assert hasattr(common, 'DocstringYields')
