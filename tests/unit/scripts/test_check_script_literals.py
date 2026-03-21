"""Tests for scripts.checks.check_script_literals."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_script_literals

# ============================================================================
# Tests
# ============================================================================


def test_parse_args_supports_changed_only_and_diff_window():
    parsed = check_script_literals._parse_args(  # noqa: SLF001
        ['--changed-only', '--base', 'origin/main', '--head', 'HEAD', 'scripts/checks/demo.py']
    )
    assert parsed.changed_only is True
    assert parsed.base == 'origin/main'
    assert parsed.head == 'HEAD'
    assert parsed.paths == ['scripts/checks/demo.py']


def test_resolve_scan_paths_filters_to_supported_suffixes(tmp_path: Path):
    py_file = tmp_path / 'scripts' / 'checks' / 'demo.py'
    txt_file = tmp_path / 'scripts' / 'checks' / 'notes.txt'
    py_file.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("print('ok')\n", encoding='utf-8')
    txt_file.write_text('not in scan suffixes\n', encoding='utf-8')

    args = check_script_literals._parse_args(  # noqa: SLF001
        [py_file.as_posix(), txt_file.as_posix()]
    )
    resolved = check_script_literals._resolve_scan_paths(tmp_path, args)  # noqa: SLF001
    assert resolved == [py_file.resolve()]


def test_resolve_scan_paths_uses_changed_only_git_scope(tmp_path: Path, monkeypatch):
    path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')

    monkeypatch.setattr(
        check_script_literals,
        'git_changed_files',
        lambda _root, _base, _head, include_untracked=False: ['scripts/checks/demo.py'],  # noqa: ARG005
    )
    args = check_script_literals._parse_args(['--changed-only'])  # noqa: SLF001
    resolved = check_script_literals._resolve_scan_paths(tmp_path, args)  # noqa: SLF001
    assert resolved == [path.resolve()]
