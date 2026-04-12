"""Tests for scripts.checks.check_json_rendering."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_json_rendering

# ============================================================================
# Tests
# ============================================================================


def test_parse_args_supports_changed_only_and_diff_window():
    parsed = check_json_rendering._parse_args(  # noqa: SLF001
        ['--changed-only', '--base', 'origin/main', '--head', 'HEAD', 'scripts/checks/demo.py']
    )
    assert parsed.changed_only is True
    assert parsed.base == 'origin/main'
    assert parsed.head == 'HEAD'
    assert parsed.paths == ['scripts/checks/demo.py']


def test_resolve_scan_paths_filters_to_policy_roots_and_suffixes(tmp_path: Path):
    py_file = tmp_path / 'scripts' / 'checks' / 'demo.py'
    txt_file = tmp_path / 'scripts' / 'checks' / 'notes.txt'
    other_py = tmp_path / 'docs' / 'demo.py'
    py_file.parent.mkdir(parents=True, exist_ok=True)
    other_py.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("print('ok')\n", encoding='utf-8')
    txt_file.write_text('skip\n', encoding='utf-8')
    other_py.write_text("print('skip')\n", encoding='utf-8')

    args = check_json_rendering._parse_args(  # noqa: SLF001
        [py_file.as_posix(), txt_file.as_posix(), other_py.as_posix()]
    )
    resolved = check_json_rendering._resolve_scan_paths(tmp_path, args)  # noqa: SLF001
    assert resolved == [py_file.resolve()]


def test_collect_path_issues_flags_explicit_ensure_ascii_false(tmp_path: Path):
    path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'payload = {"ok": True}\n'
        'text = json.dumps(payload, indent=2, ensure_ascii=False)\n',
        encoding='utf-8',
    )

    issues = check_json_rendering._collect_path_issues(path, tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/checks/demo.py:3: explicit ensure_ascii=False disables canonical JSON escaping'
    ]


def test_collect_path_issues_ignores_ensure_ascii_true(tmp_path: Path):
    path = tmp_path / 'packages' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'payload = {"ok": True}\n'
        'text = json.dumps(payload, indent=2, ensure_ascii=True)\n',
        encoding='utf-8',
    )

    assert check_json_rendering._collect_path_issues(path, tmp_path) == []  # noqa: SLF001


def test_collect_path_issues_flags_raw_newline_json_render(tmp_path: Path):
    path = tmp_path / 'scripts' / 'sync' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'payload = {"ok": True}\n'
        'text = json.dumps(payload, indent=2) + "\\n"\n',
        encoding='utf-8',
    )

    issues = check_json_rendering._collect_path_issues(path, tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/sync/demo.py:3: '
        'raw newline-terminated json.dumps render bypasses canonical JSON serializer'
    ]


def test_is_raw_newline_json_render_flags_fstring_newline_json_render():
    tree = ast.parse('import json\npayload = {"ok": True}\ntext = f"{json.dumps(payload)}\\n"\n')
    node = next(item for item in ast.walk(tree) if isinstance(item, ast.JoinedStr))

    assert check_json_rendering._is_raw_newline_json_render(node) is True  # noqa: SLF001


def test_collect_path_issues_ignores_jsonl_join_render(tmp_path: Path):
    path = tmp_path / 'scripts' / 'sync' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'rows = [{"ok": True}]\n'
        'text = "\\n".join(json.dumps(row) for row in rows) + "\\n"\n',
        encoding='utf-8',
    )

    assert check_json_rendering._collect_path_issues(path, tmp_path) == []  # noqa: SLF001


def test_main_emits_failure_report_for_json_rendering(monkeypatch, tmp_path: Path):
    reports = []
    path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')

    monkeypatch.setattr(
        check_json_rendering,
        '_parse_args',
        lambda _argv: check_json_rendering.SimpleNamespace(  # noqa: SLF001
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        ),
    )
    monkeypatch.setattr(check_json_rendering, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_json_rendering,
        '_resolve_scan_paths',
        lambda _root, _args: [path.resolve()],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_json_rendering,
        '_collect_path_issues',
        lambda _path, _root: [
            'scripts/checks/demo.py:1: explicit ensure_ascii=False disables canonical JSON escaping'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_json_rendering.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report_text, report_kwargs = reports[0]
    assert (
        'scripts/checks/demo.py:1: explicit ensure_ascii=False disables canonical JSON escaping'
        in report_text
    )
    assert 'use canonical JSON escaping and canonical JSON serializers' in report_text
    assert report_kwargs['level'] == 'error'
    assert report_kwargs['report_type'] == 'check_failure'


def test_main_emits_success_when_no_json_rendering_violations(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(
        check_json_rendering,
        '_parse_args',
        lambda _argv: check_json_rendering.SimpleNamespace(  # noqa: SLF001
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        ),
    )
    monkeypatch.setattr(check_json_rendering, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_json_rendering,
        '_resolve_scan_paths',
        lambda _root, _args: [],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_json_rendering.main([])

    assert exit_code == 0
    assert messages == ['JSON rendering passed.']
