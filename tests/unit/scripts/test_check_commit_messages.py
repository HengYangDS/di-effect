"""Tests for scripts.checks.check_commit_messages."""

# ============================================================================
# Imports
# ============================================================================

from unittest.mock import ANY

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_commit_messages as module

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_success_when_subjects_are_valid(monkeypatch, tmp_path) -> None:
    messages = []
    monkeypatch.delenv('CI_MERGE_REQUEST_TITLE', raising=False)
    monkeypatch.setattr(module, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_load_config', lambda root: (['feat', 'fix'], 72))
    monkeypatch.setattr(
        module,
        '_collect_subjects',
        lambda root, rev_range, max_count=0: [('abcdef1234567890', 'feat: add parser')],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run('HEAD~1..HEAD')  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Commit subjects passed: validated 1 commit subject(s).']


def test_run_emits_failure_report_when_subject_is_invalid(monkeypatch, tmp_path) -> None:
    reports = []
    monkeypatch.delenv('CI_MERGE_REQUEST_TITLE', raising=False)
    monkeypatch.setattr(module, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_load_config', lambda root: (['feat', 'fix'], 72))
    monkeypatch.setattr(
        module,
        '_collect_subjects',
        lambda root, rev_range, max_count=0: [('abcdef1234567890', 'bad subject')],
    )

    def _capture(report, **kwargs):
        reports.append((report, kwargs))

    monkeypatch.setattr(reporting_module, 'emit_report', _capture)

    exit_code = module._run('HEAD~1..HEAD')  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            reporting_module.render_check_failure_report(
                'Commit subjects',
                rows=[
                    ('Range', 'HEAD~1..HEAD'),
                    ('Allowed types', 'feat, fix'),
                    ('Subject max', 72),
                    ('Invalid subjects', 1),
                ],
                issues=['abcdef123456: bad subject (invalid format)'],
                hint='examples: feat(scope): task_id | summary; fix: summary',
                issue_title='Invalid commits',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_run_emits_error_when_git_history_cannot_be_read(monkeypatch, tmp_path) -> None:
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.delenv('CI_MERGE_REQUEST_TITLE', raising=False)
    monkeypatch.setattr(module, '_repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_load_config', lambda root: (['feat', 'fix'], 72))
    monkeypatch.setattr(
        module,
        '_collect_subjects',
        lambda root, rev_range, max_count=0: (_ for _ in ()).throw(RuntimeError('git log failed')),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run('HEAD~1..HEAD')  # noqa: SLF001

    assert exit_code == 2
    assert messages == ['Commit subjects error: git log failed.']
