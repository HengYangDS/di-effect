"""Tests for scripts.checks.check_format_selection."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_format_selection as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_on_violations(monkeypatch, tmp_path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_extension_violations_scoped',
        lambda _root, _scope=None: [('docs/notes.txt', '.txt')],
    )
    monkeypatch.setattr(
        module,
        'collect_json_violations_scoped',
        lambda _root, _scope=None: [('config/app.json', 'migrate to TOML')],
    )
    monkeypatch.setattr(
        module,
        'collect_json_allowlist_violations_scoped',
        lambda _root, _scope=None: ['docs/payload.json'],
    )
    monkeypatch.setattr(
        module,
        'build_format_exception_report',
        lambda _root: {
            'issues': ['format exception owner missing: docs/payload.json'],
            'expired': [],
        },
    )
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    result = module.main([])

    assert result == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                [('docs/notes.txt', '.txt')],
                [('config/app.json', 'migrate to TOML')],
                ['docs/payload.json'],
                ['format exception owner missing: docs/payload.json'],
                changed_only=False,
                scoped_paths=None,
            ),
            {
                'level': 'error',
                'report_type': 'format_selection',
                'report_title': 'Format selection',
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    [('docs/notes.txt', '.txt')],
                    [('config/app.json', 'migrate to TOML')],
                    ['docs/payload.json'],
                    ['format exception owner missing: docs/payload.json'],
                    changed_only=False,
                    scoped_paths=None,
                ),
            },
        )
    ]


def test_main_changed_only_uses_changed_scope_and_emits_success(monkeypatch, tmp_path):
    captured = {'scope': None}
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda _root, _base, _head: ['docs/todo.txt'])

    def _collect(_root, scope=None):  # noqa: ANN001
        captured['scope'] = list(scope or [])
        return []

    monkeypatch.setattr(module, 'collect_extension_violations_scoped', _collect)
    monkeypatch.setattr(module, 'collect_json_violations_scoped', lambda _root, _scope=None: [])
    monkeypatch.setattr(
        module,
        'collect_json_allowlist_violations_scoped',
        lambda _root, _scope=None: [],
    )
    monkeypatch.setattr(
        module,
        'build_format_exception_report',
        lambda _root: {'issues': [], 'expired': []},
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    result = module.main(['--changed-only'])

    assert result == 0
    assert captured['scope'] == ['docs/todo.txt']
    assert messages == ['Format selection passed: changed scope: 1 file(s).']


def test_main_changed_only_returns_usage_error_when_diff_unavailable(monkeypatch, tmp_path):
    messages = []

    def _capture(message, **kwargs):  # noqa: ARG001
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda _root, _base, _head: None)
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    result = module.main(['--changed-only'])

    assert result == 2
    assert messages == [
        'Format selection error: failed to resolve changed files for --changed-only scope.'
    ]
