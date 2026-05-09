"""Tests for JSON-rendering inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.rendering.json as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scope_paths_filters_to_policy_roots_and_suffixes(tmp_path: Path) -> None:
    py_file = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'command_surfaces'
        / 'demo.py'
    )
    txt_file = py_file.with_name('notes.txt')
    other_py = tmp_path / 'docs' / 'demo.py'
    py_file.parent.mkdir(parents=True, exist_ok=True)
    other_py.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("print('ok')\n", encoding='utf-8')
    txt_file.write_text('skip\n', encoding='utf-8')
    other_py.write_text("print('skip')\n", encoding='utf-8')

    resolved, notice = module.resolve_json_rendering_scope_paths(
        tmp_path,
        explicit_paths=[
            py_file.as_posix(),
            txt_file.as_posix(),
            other_py.as_posix(),
        ],
        changed_only=False,
        base=None,
        head=None,
    )

    assert notice is None
    assert resolved == (py_file.resolve(),)


def test_resolve_scope_paths_falls_back_to_full_policy_scope_when_git_scope_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'command_surfaces'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')

    monkeypatch.setattr(module, 'git_changed_files', lambda *_args, **_kwargs: None)

    resolved, notice = module.resolve_json_rendering_scope_paths(
        tmp_path,
        explicit_paths=None,
        changed_only=True,
        base='origin/dev',
        head='HEAD',
    )

    assert resolved == (path.resolve(),)
    assert notice == 'unable to resolve git changed files; falling back to full policy scope'


def test_collect_path_issues_flags_explicit_ensure_ascii_false(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'command_surfaces'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'payload = {"ok": True}\n'
        'text = json.dumps(payload, indent=2, ensure_ascii=False)\n',
        encoding='utf-8',
    )

    issues = module._collect_path_issues(path, tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/demo.py:3: explicit ensure_ascii=False disables canonical JSON escaping'
    ]


def test_collect_path_issues_ignores_ensure_ascii_true(tmp_path: Path) -> None:
    path = tmp_path / 'packages' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'payload = {"ok": True}\n'
        'text = json.dumps(payload, indent=2, ensure_ascii=True)\n',
        encoding='utf-8',
    )

    assert module._collect_path_issues(path, tmp_path) == []  # noqa: SLF001


def test_collect_path_issues_flags_raw_newline_json_render(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'tool_stack'
        / 'sync'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\npayload = {"ok": True}\ntext = json.dumps(payload, indent=2) + "\\n"\n',
        encoding='utf-8',
    )

    issues = module._collect_path_issues(path, tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/sync/demo.py:3: '
        'raw newline-terminated json.dumps render bypasses canonical JSON serializer'
    ]


def test_is_raw_newline_json_render_flags_fstring_newline_json_render() -> None:
    tree = ast.parse('import json\npayload = {"ok": True}\ntext = f"{json.dumps(payload)}\\n"\n')
    node = next(item for item in ast.walk(tree) if isinstance(item, ast.JoinedStr))

    assert module._is_raw_newline_json_render(node) is True  # noqa: SLF001


def test_collect_path_issues_ignores_jsonl_join_render(tmp_path: Path) -> None:
    path = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'tool_stack'
        / 'sync'
        / 'demo.py'
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        'import json\n'
        'rows = [{"ok": True}]\n'
        'text = "\\n".join(json.dumps(row) for row in rows) + "\\n"\n',
        encoding='utf-8',
    )

    assert module._collect_path_issues(path, tmp_path) == []  # noqa: SLF001
