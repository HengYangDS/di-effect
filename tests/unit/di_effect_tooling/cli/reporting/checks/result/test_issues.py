"""Tests for issue-sequence check-result reporting adapters."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.cli.reporting.checks.result.issues as module
from di_effect_core.diagnostics.checks import IssueCheckResult
from di_effect_core.diagnostics.validation import ValidationReport
from di_effect_core.diagnostics.validation import issue
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_scoped_issue_check_result_emits_notice_before_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_notice',
        lambda title, *, notice: emitted.append(('notice', title, notice)),
    )
    monkeypatch.setattr(
        module,
        'emit_check_success',
        lambda title, *, detail=None: emitted.append(('success', title, detail)),
    )

    exit_code = module.emit_scoped_issue_check_result(
        title='Demo',
        result=TestNamespace(scope_notice='fallback', issues=()),
        success_detail='clean',
    )

    assert exit_code == 0
    assert emitted == [
        ('notice', 'Demo', 'fallback'),
        ('success', 'Demo', 'clean'),
    ]


def test_scoped_issue_check_result_emits_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_scoped_issue_check_result(
        title='Demo',
        result=TestNamespace(issues=['bad']),
        rows=[('Files', 1)],
        hint='fix it',
        issue_title='Failures',
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Demo',
            {
                'rows': [('Files', 1)],
                'issues': ('bad',),
                'hint': 'fix it',
                'issue_title': 'Failures',
            },
        )
    ]


def test_issue_check_result_emits_success_title(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_success',
        lambda title, *, detail=None: emitted.append((title, detail)),
    )

    exit_code = module.emit_issue_check_result(
        IssueCheckResult(
            title='Registry validation',
            report=ValidationReport(()),
            success_title='Registry clean',
            success_detail='no drift',
        )
    )

    assert exit_code == 0
    assert emitted == [('Registry clean', 'no drift')]


def test_issue_check_evaluates_and_emits(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_issue_check(
        'Docs',
        'subject',
        collect_issues=lambda subject: [f'{subject}: drift'],
        rows=[('Subject', 'subject')],
        hint='repair docs',
        issue_title='Drift',
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Docs',
            {
                'rows': (('Subject', 'subject'),),
                'issues': ('subject: drift',),
                'hint': 'repair docs',
                'issue_title': 'Drift',
            },
        )
    ]


def test_issue_check_outcome_can_force_failure_without_visible_issues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_issue_check_outcome(
        'Portability',
        issues=(),
        rows=[('Files', 3)],
        hint='inspect machine-readable report',
        failed=True,
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Portability',
            {
                'rows': [('Files', 3)],
                'issues': (),
                'hint': 'inspect machine-readable report',
                'issue_title': 'Issues',
            },
        )
    ]


def test_issue_check_result_emits_failure_report(monkeypatch: pytest.MonkeyPatch) -> None:
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda title, **kwargs: emitted.append((title, kwargs)),
    )

    exit_code = module.emit_issue_check_result(
        IssueCheckResult(
            title='Registry validation',
            report=ValidationReport((issue('missing authority'),)),
            rows=(('Registry', 'docs/_meta/registry.toml'),),
            hint='fill required metadata',
            issue_title='Missing fields',
        )
    )

    assert exit_code == 1
    assert emitted == [
        (
            'Registry validation',
            {
                'rows': (('Registry', 'docs/_meta/registry.toml'),),
                'issues': ('missing authority',),
                'hint': 'fill required metadata',
                'issue_title': 'Missing fields',
            },
        )
    ]
