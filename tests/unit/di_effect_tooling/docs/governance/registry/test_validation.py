"""Tests for registry-validation governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NoReturn

import pytest

import di_effect_tooling.docs.governance.registry.validation as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_calls
from tests.unit.di_effect_tooling.support.reporting import capture_issue_check_calls

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_validation_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'validate_registry', lambda *_args, **_kwargs: [])
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(root='docs', registry='docs/_meta/registry.toml', paths=[])
    )

    assert exit_code == 0
    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'REGISTRY validation'
    assert subject.root == 'docs'
    assert tuple(kwargs['collect_issues'](subject)) == ()


def test_run_emits_failure_report_when_validation_returns_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    issues = ['Invalid Doc ID format: BAD']

    monkeypatch.setattr(module, 'validate_registry', lambda *_args, **_kwargs: issues)
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(
            root='docs',
            registry='docs/_meta/registry.toml',
            paths=[Path('docs/guide.md')],
        )
    )

    assert exit_code == 1
    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'REGISTRY validation'
    assert subject.registry == 'docs/_meta/registry.toml'
    assert tuple(kwargs['collect_issues'](subject)) == tuple(issues)


def test_run_emits_usage_error_when_validation_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise(*_args: object, **_kwargs: object) -> NoReturn:
        raise module.RegistryValidationUsageError('registry not found: docs/_meta/registry.toml')

    monkeypatch.setattr(module, 'validate_registry', _raise)
    messages = capture_emit_calls(monkeypatch, module, attr='emit_check_error')

    exit_code = module.run(
        TestNamespace(root='docs', registry='docs/_meta/registry.toml', paths=[])
    )

    assert exit_code == 2
    assert messages == [
        (('REGISTRY validation',), {'reason': 'registry not found: docs/_meta/registry.toml'})
    ]
