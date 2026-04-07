"""Tests for scripts.checks.check_py36_compat."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_py36_compat as module

# ============================================================================
# Tests
# ============================================================================


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding='utf-8')
    return path


def test_resolve_changed_paths_uses_shared_diff_base_when_policy_base_blank(
    tmp_path: Path,
    monkeypatch,
):
    captured = {}

    def _fake_resolve(root, base, **kwargs):  # noqa: ANN001
        captured['root'] = root
        captured['base'] = base
        captured['kwargs'] = kwargs
        return 'origin/trunk'

    monkeypatch.setattr(module, 'resolve_diff_base', _fake_resolve)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base=None, head=None: [f'{root}:{base}:{head}'],  # noqa: ARG005, E731, SLF001
    )

    changed = module._resolve_changed_paths(tmp_path, base=None, head='HEAD')  # noqa: SLF001

    assert changed == [f'{tmp_path}:origin/trunk:HEAD']
    assert captured == {
        'root': tmp_path,
        'base': None,
        'kwargs': {'use_upstream': True},
    }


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


def test_check_syntax_py36_flags_re_pattern_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        're_pattern.py',
        'import re\n\ndef f(pattern: re.Pattern[str]) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Pattern[...] is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_bare_re_pattern_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        're_pattern_bare.py',
        'import re\n\ndef f(pattern: re.Pattern) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Pattern is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_collections_abc_runtime_generics(tmp_path: Path):
    path = _write(
        tmp_path,
        'collections_abc_generics.py',
        (
            'from collections.abc import Iterable\n'
            'from collections.abc import Set\n'
            '\n'
            'def f(values: Iterable[str]) -> Set[str]:\n'
            '    return set(values)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert issue.startswith('collections.abc.')
    assert 'is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_contextvar_runtime_generics(tmp_path: Path):
    path = _write(
        tmp_path,
        'contextvar_runtime_generics.py',
        (
            'import contextvars\n'
            'from typing import Optional\n'
            '\n'
            'current: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar[Optional[str]](\n'
            '    "demo", default=None\n'
            ')\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'contextvars.ContextVar[...] is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_completed_process_annotations(tmp_path: Path):
    path = _write(
        tmp_path,
        'completed_process.py',
        (
            'import subprocess\n'
            '\n'
            'def f() -> subprocess.CompletedProcess[str]:\n'
            '    raise RuntimeError("demo")\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert (
        'subprocess.CompletedProcess[...] is unavailable on Python 3.6 runtime annotations' in issue
    )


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


def test_check_syntax_py36_parses_once_with_py36_feature_version(tmp_path: Path, monkeypatch):
    path = _write(
        tmp_path,
        'typing_ok.py',
        'from typing import Optional\n\ndef f(x: Optional[str]) -> None:\n    return None\n',
    )
    original_parse = module.ast.parse
    calls = []

    def _recording_parse(*args, **kwargs):  # noqa: ANN001
        calls.append(dict(kwargs))
        return original_parse(*args, **kwargs)

    monkeypatch.setattr(module.ast, 'parse', _recording_parse)  # noqa: SLF001

    issue = module._check_syntax_py36(path)  # noqa: SLF001

    assert issue is None
    assert len(calls) == 1
    if sys.version_info >= (3, 8):
        assert calls[0].get('feature_version') == 6
    else:
        assert 'feature_version' not in calls[0]


def test_collect_targets_includes_scripts_directory(tmp_path: Path, monkeypatch):
    (tmp_path / 'scripts').mkdir(parents=True)
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert tmp_path / 'scripts' in targets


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


def test_run_skips_when_no_python_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_python_files', lambda *args, **kwargs: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Python 3.6 compatibility skipped: no Python files to check.']


def test_run_emits_failure_report_for_incompatible_python_files(monkeypatch, tmp_path: Path):
    reports = []
    bad_file = tmp_path / 'scripts' / 'pep604.py'
    bad_file.parent.mkdir(parents=True, exist_ok=True)
    bad_file.write_text('', encoding='utf-8')
    issues = ['scripts/pep604.py: PEP 604 union annotations (X | Y) require Python 3.10+ (line 3)']
    hint = 'use Python 3.6-compatible syntax and typing-based annotations in governed paths'
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_python_files', lambda *args, **kwargs: [bad_file])  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_check_syntax_py36',
        lambda _path: 'PEP 604 union annotations (X | Y) require Python 3.10+ (line 3)',
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Python 3.6 compatibility',
        issues=issues,
        hint=hint,
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Python 3.6 compatibility'
    assert kwargs['report_sections'] == report_sections


def test_run_emits_success_when_python_files_are_compatible(monkeypatch, tmp_path: Path):
    messages = []
    good_file = tmp_path / 'scripts' / 'ok.py'
    good_file.parent.mkdir(parents=True, exist_ok=True)
    good_file.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_python_files', lambda *args, **kwargs: [good_file])  # noqa: SLF001
    monkeypatch.setattr(module, '_check_syntax_py36', lambda _path: None)  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Python 3.6 compatibility passed.']
