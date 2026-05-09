"""Tests for diagnostic issue-check primitives."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.diagnostics.checks import IssueCheck
from di_effect_core.diagnostics.checks import visible_issue_messages
from di_effect_core.diagnostics.validation import issue

# ============================================================================
# Tests
# ============================================================================


def test_issue_check_evaluates_string_messages() -> None:
    check = IssueCheck(
        'Demo check',
        collect_issues=lambda subject: [f'{subject}: failed'],
        hint='fix the subject',
    )

    result = check.evaluate('target')

    assert result.ok is False
    assert result.messages == ('target: failed',)
    assert result.hint == 'fix the subject'


def test_issue_check_preserves_validation_issues_and_rows() -> None:
    check = IssueCheck(
        'Demo check',
        collect_issues=lambda subject: [issue('bad', code='E1', path=[subject])],
        rows_provider=lambda subject: [('Subject', subject)],
        success_title='Demo',
        success_detail='clean',
    )

    result = check.evaluate('target')

    assert result.report.issues[0].code == 'E1'
    assert result.report.issues[0].path == ('target',)
    assert result.rows == (('Subject', 'target'),)
    assert result.success_title == 'Demo'
    assert result.success_detail == 'clean'


def test_issue_check_can_derive_hint_from_messages() -> None:
    check = IssueCheck(
        'Demo check',
        collect_issues=lambda subject: [f'{subject}: failed'],
        hint_provider=lambda subject, messages: 'fix {}: {}'.format(
            subject,
            ', '.join(messages),
        ),
    )

    result = check.evaluate('target')

    assert result.hint == 'fix target: target: failed'


def test_issue_check_does_not_derive_hint_for_clean_result() -> None:
    check = IssueCheck(
        'Demo check',
        collect_issues=lambda _subject: [],
        hint_provider=lambda _subject, _messages: (_ for _ in ()).throw(
            AssertionError('clean checks do not need failure hints')
        ),
    )

    result = check.evaluate('target')

    assert result.ok is True
    assert result.hint is None


def test_issue_check_ok_when_collector_is_clean() -> None:
    result = IssueCheck('Clean check', collect_issues=lambda _subject: ()).evaluate(object())

    assert result.ok is True
    assert result.messages == ()


def test_visible_issue_messages_caps_output_with_overflow_marker() -> None:
    messages = visible_issue_messages(['a', 'b', 'c', 'd'], limit=2)

    assert messages == ('a', 'b', '... and 2 more')
