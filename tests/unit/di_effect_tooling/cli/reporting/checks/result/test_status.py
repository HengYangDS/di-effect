"""Tests for status check-result reporting adapters."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.cli.reporting.checks.result.status as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_status_check_result_skips(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_skip',
        lambda title, *, reason: emitted.append((title, reason)),
    )

    exit_code = module.emit_status_check_result(
        title='Demo',
        result=module.StatusCheckResult(status='skip', detail='not applicable'),
    )

    assert exit_code == 0
    assert emitted == [('Demo', 'not applicable')]


def test_status_check_result_emits_success(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_success',
        lambda title, *, detail=None: emitted.append((title, detail)),
    )

    exit_code = module.emit_status_check_result(
        title='Demo',
        result=module.StatusCheckResult(status='pass', detail='clean'),
    )

    assert exit_code == 0
    assert emitted == [('Demo', 'clean')]


def test_status_check_result_emits_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_status_check_result(
        title='Demo',
        result=module.StatusCheckResult(
            status='fail',
            rows=(('Files', 2),),
            issues=('demo.py:1: issue',),
        ),
        hint='fix it',
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Demo',
            {
                'rows': (('Files', 2),),
                'issues': ('demo.py:1: issue',),
                'hint': 'fix it',
                'issue_title': 'Issues',
            },
        )
    ]


def test_status_check_result_accepts_compatible_objects(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_status_check_result(
        title='Demo',
        result=TestNamespace(status='error', issues=['bad']),
        issue_title='Failures',
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Demo',
            {
                'rows': (),
                'issues': ('bad',),
                'hint': None,
                'issue_title': 'Failures',
            },
        )
    ]


def test_status_check_declaration_evaluates_and_emits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_success',
        lambda title, *, detail=None: emitted.append((title, detail)),
    )

    check = module.StatusCheck(
        title='Demo',
        evaluate=lambda *, root: module.StatusCheckResult(status='pass', detail=root),
    )

    assert check.run(root='repo') == 0
    assert emitted == [('Demo', 'repo')]


def test_run_status_check_uses_shared_declaration(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.run_status_check(
        'Demo',
        lambda value: module.StatusCheckResult(status='fail', issues=(value,)),
        'bad',
        hint='fix it',
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Demo',
            {
                'rows': (),
                'issues': ('bad',),
                'hint': 'fix it',
                'issue_title': 'Issues',
            },
        )
    ]
