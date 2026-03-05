"""Tests for scripts.checks.check_format_selection."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_format_selection as module

# ============================================================================
# Tests
# ============================================================================


def test_main_warn_only_returns_zero_on_violations(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_extension_violations_scoped',
        lambda _root, _scope=None: [('docs/notes.txt', '.txt')],
    )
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
    monkeypatch.setattr(module, 'emit_line', lambda *args, **kwargs: None)

    result = module.main(['--warn-only'])
    assert result == 0


def test_main_changed_only_uses_changed_scope(monkeypatch, tmp_path):
    captured = {'scope': None}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda _root, _base, _head: ['docs/todo.txt'])

    def _collect(_root, scope=None):  # noqa: ANN001
        captured['scope'] = list(scope or [])
        return [('docs/todo.txt', '.txt')]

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
    monkeypatch.setattr(module, 'emit_line', lambda *args, **kwargs: None)

    result = module.main(['--changed-only', '--warn-only'])
    assert result == 0
    assert captured['scope'] == ['docs/todo.txt']


def test_main_changed_only_returns_usage_error_when_diff_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_changed_files', lambda _root, _base, _head: None)
    monkeypatch.setattr(module, 'emit_line', lambda *args, **kwargs: None)
    result = module.main(['--changed-only'])
    assert result == 2
