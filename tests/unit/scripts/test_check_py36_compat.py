"""Tests for scripts.checks.check_py36_compat."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_tooling.repo.root import repo_root
from scripts.checks import check_py36_compat as module

# ============================================================================
# Tests
# ============================================================================


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding='utf-8')
    return path


def test_check_syntax_py36_flags_future_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'future_annotations.py',
        'from __future__ import annotations\nx: int = 1\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'from __future__ import annotations' in issue


def test_check_syntax_py36_flags_pep604_union_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'pep604.py',
        'from typing import Sequence\n\ndef f(x: Sequence[str] | None) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 604 union annotations' in issue


def test_check_syntax_py36_flags_pep585_builtin_generics(tmp_path: Path):
    path = _write(
        tmp_path,
        'pep585.py',
        'def f(x: list[str]) -> dict[str, int]:\n    return {"k": 1}\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 585 built-in generic annotation' in issue


def test_check_syntax_py36_flags_is_relative_to_runtime_method(tmp_path: Path):
    path = _write(
        tmp_path,
        'path_runtime.py',
        ('from pathlib import Path\n\nROOT = Path(".")\nVALUE = ROOT.is_relative_to(Path("."))\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'Path.is_relative_to() requires Python 3.9+' in issue


def test_check_syntax_py36_flags_removesuffix_runtime_method(tmp_path: Path):
    path = _write(
        tmp_path,
        'string_runtime.py',
        'VALUE = "demo.py".removesuffix(".py")\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'str.removesuffix() is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_fromisoformat_runtime_method(tmp_path: Path):
    path = _write(
        tmp_path,
        'datetime_runtime.py',
        'from datetime import datetime\n\nVALUE = datetime.fromisoformat("2026-03-26T12:34:56")\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'date/datetime.fromisoformat() requires Python 3.7+' in issue


def test_check_syntax_py36_flags_unlink_missing_ok_keyword(tmp_path: Path):
    path = _write(
        tmp_path,
        'unlink_runtime.py',
        'from pathlib import Path\n\nPath("demo.txt").unlink(missing_ok=True)\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'Path.unlink(missing_ok=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_subprocess_capture_output_keyword(tmp_path: Path):
    path = _write(
        tmp_path,
        'subprocess_capture_output.py',
        'import subprocess\n\nsubprocess.run(["git", "status"], capture_output=True, check=False)\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'subprocess.run(capture_output=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_subprocess_text_keyword_for_imported_run(tmp_path: Path):
    path = _write(
        tmp_path,
        'subprocess_text.py',
        (
            'from subprocess import run\n'
            '\n'
            'run(["git", "status"], stdout=-1, stderr=-1, text=True, check=False)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'subprocess.run(text=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_issue_inside_inline_python_command(tmp_path: Path):
    path = _write(
        tmp_path,
        'inline_subprocess_text.py',
        '\n'.join(
            [
                'from subprocess import run',
                '',
                "script = '\\n'.join([",
                "    'from subprocess import run',",
                '    \'run(["git", "status"], stdout=-1, stderr=-1, text=True, check=False)\',',
                '])',
                "run(['python', '-c', script], check=False)",
                '',
            ]
        ),
    )

    issue = module._check_syntax_py36(path)  # noqa: SLF001

    assert issue is not None
    assert 'inline python -c:' in issue
    assert 'subprocess.run(text=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_accepts_safe_inline_python_command(tmp_path: Path):
    path = _write(
        tmp_path,
        'inline_subprocess_ok.py',
        '\n'.join(
            [
                'from subprocess import run',
                '',
                "script = '\\n'.join([",
                "    'from subprocess import run',",
                '    \'run(["git", "status"], stdout=-1, stderr=-1, universal_newlines=True, check=False)\',',
                '])',
                "run(['python', '-c', script], check=False)",
                '',
            ]
        ),
    )

    issue = module._check_syntax_py36(path)  # noqa: SLF001

    assert issue is None


def test_check_syntax_py36_accepts_typing_based_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'typing_ok.py',
        (
            'from typing import Dict\n'
            'from typing import List\n'
            'from typing import Optional\n'
            '\n'
            'def f(x: Optional[List[str]]) -> Dict[str, int]:\n'
            '    return {"k": 1}\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is None


def test_collect_targets_includes_scripts_directory(tmp_path: Path, monkeypatch):
    (tmp_path / 'scripts').mkdir(parents=True)
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert tmp_path / 'scripts' in targets


def test_collect_targets_includes_githooks_directory(tmp_path: Path, monkeypatch):
    (tmp_path / '.githooks').mkdir(parents=True)
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert tmp_path / '.githooks' in targets


def test_collect_targets_includes_root_conftest_file(tmp_path: Path, monkeypatch):
    conftest_path = _write(
        tmp_path,
        'conftest.py',
        'def pytest_configure(config):\n    return None\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert conftest_path in targets


def test_collect_targets_includes_tools_directory(tmp_path: Path, monkeypatch):
    (tmp_path / 'tools').mkdir(parents=True)
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert tmp_path / 'tools' in targets


def test_iter_python_files_scans_scripts_by_default(tmp_path: Path, monkeypatch):
    (tmp_path / 'scripts').mkdir(parents=True)
    script_file = _write(
        tmp_path / 'scripts',
        'check_section_headers.py',
        'def run() -> int:\n    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert script_file in candidates


def test_iter_python_files_scans_githooks_by_default(tmp_path: Path, monkeypatch):
    (tmp_path / '.githooks').mkdir(parents=True)
    hook_file = _write(
        tmp_path / '.githooks',
        'pre_commit_helper.py',
        'def run() -> int:\n    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert hook_file in candidates


def test_iter_python_files_scans_root_conftest_by_default(tmp_path: Path, monkeypatch):
    conftest_path = _write(
        tmp_path,
        'conftest.py',
        'def pytest_configure(config):\n    return None\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert conftest_path in candidates


def test_iter_python_files_scans_tools_by_default(tmp_path: Path, monkeypatch):
    (tmp_path / 'tools').mkdir(parents=True)
    tool_file = _write(
        tmp_path / 'tools',
        'generate_snapshot.py',
        'def run() -> int:\n    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert tool_file in candidates


def test_iter_python_files_changed_only_respects_scope_and_excludes(tmp_path: Path, monkeypatch):
    (tmp_path / 'scripts').mkdir(parents=True)
    (tmp_path / 'docs').mkdir(parents=True)
    script_file = _write(
        tmp_path / 'scripts',
        'ok.py',
        'def run() -> int:\n    return 0\n',
    )
    _write(
        tmp_path / 'docs',
        'ignored.py',
        'def run() -> int:\n    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_resolve_changed_paths',
        lambda *_args, **_kwargs: ['scripts/ok.py', 'docs/ignored.py'],  # noqa: SLF001
    )

    candidates = module._iter_python_files(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
    )

    assert candidates == [script_file.resolve()]


def test_resolve_changed_paths_filters_blank_policy_default_base(tmp_path: Path, monkeypatch):
    captured = {}

    def _fake_resolve(root, base, **kwargs):  # noqa: ANN001
        captured['root'] = root
        captured['base'] = base
        captured['kwargs'] = kwargs
        return 'HEAD~1'

    monkeypatch.setattr(module, 'resolve_diff_base', _fake_resolve)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base=None, head=None: [f'{root}:{base}:{head}'],  # noqa: ARG005, E731, SLF001
    )

    changed = module._resolve_changed_paths(tmp_path, base=None, head='HEAD')  # noqa: SLF001

    assert changed == [f'{tmp_path}:HEAD~1:HEAD']
    assert captured['root'] == tmp_path
    assert captured['base'] is None
    assert '' not in captured['kwargs']['fallback']
    assert captured['kwargs']['use_upstream'] is True


def test_run_rejects_changed_only_with_paths(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    args = type(
        'Args',
        (),
        {
            'paths': [tmp_path / 'scripts' / 'x.py'],
            'changed_only': True,
            'base': None,
            'head': None,
        },
    )()

    code = module._run(args)  # noqa: SLF001

    assert code == 2


def test_default_py36_scan_covers_all_repo_python_except_docs_conf():
    root = repo_root()
    all_python = {path.resolve() for path in iter_repo_paths_by_suffix(root, suffixes=['.py'])}
    covered = {path.resolve() for path in module._iter_python_files(root)}  # noqa: SLF001

    uncovered = {path.relative_to(root).as_posix() for path in sorted(all_python - covered)}

    assert uncovered == {'docs/conf.py'}
