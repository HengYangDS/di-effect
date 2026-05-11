"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.py36."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.portability.py36 as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _write(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_resolve_changed_paths_uses_shared_diff_base_when_policy_base_blank(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured = {}

    def _fake_resolve(root: object, base: object, **kwargs: object) -> str:  # noqa: ANN001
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


def test_check_syntax_py36_flags_future_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'future_annotations.py',
        'from __future__ import annotations\nx: int = 1\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'from __future__ import annotations' in issue


def test_check_syntax_py36_flags_pep604_union_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'pep604.py',
        'from typing import Sequence\n\ndef f(x: Sequence[str] | None) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 604 union annotations' in issue


def test_check_syntax_py36_flags_pep585_builtin_generics(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'pep585.py',
        'def f(x: list[str]) -> dict[str, int]:\n    return {"k": 1}\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'PEP 585 built-in generic annotation' in issue


def test_check_syntax_py36_flags_re_pattern_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        're_pattern.py',
        'import re\n\ndef f(pattern: re.Pattern[str]) -> None:\n    return None\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Pattern[...] is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_completed_process_annotations(tmp_path: Path) -> None:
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


def test_check_syntax_py36_accepts_typing_based_annotations(tmp_path: Path) -> None:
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


def test_check_syntax_py36_parses_once_with_py36_feature_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _write(
        tmp_path,
        'typing_ok.py',
        'from typing import Optional\n\ndef f(x: Optional[str]) -> None:\n    return None\n',
    )
    original_parse = module.ast.parse
    calls = []

    def _recording_parse(*args: object, **kwargs: object) -> object:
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


def test_collect_targets_includes_tools_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / 'tools').mkdir(parents=True)
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    targets = module._collect_targets(tmp_path)  # noqa: SLF001

    assert tmp_path / 'tools' in targets


def test_iter_python_files_scans_tools_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / 'tools' / 'checks' / 'governance').mkdir(parents=True)
    script_file = _write(
        tmp_path / 'tools' / 'checks' / 'governance',
        'root_sections.py',
        'def run() -> int:\n    return 0\n',
    )
    monkeypatch.setattr(module, 'package_src_paths', lambda _root: [])  # noqa: SLF001

    candidates = module._iter_python_files(tmp_path)  # noqa: SLF001

    assert script_file in candidates


def test_iter_python_files_changed_only_respects_scope_and_excludes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / 'tools').mkdir(parents=True)
    (tmp_path / 'docs').mkdir(parents=True)
    script_file = _write(
        tmp_path / 'tools',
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
        lambda *_args, **_kwargs: ['tools/ok.py', 'docs/ignored.py'],  # noqa: SLF001
    )

    candidates = module._iter_python_files(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        base=None,
        head=None,
    )

    assert candidates == [script_file.resolve()]


def test_run_rejects_changed_only_with_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    args = type(
        'Args',
        (),
        {
            'paths': [tmp_path / 'tools' / 'x.py'],
            'changed_only': True,
            'base': None,
            'head': None,
        },
    )()

    code = module._run_py36_compat_check(args)  # noqa: SLF001

    assert code == 2


def test_run_skips_when_no_python_files(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_lines(monkeypatch)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_python_files', lambda *args, **kwargs: [])  # noqa: SLF001

    code = module._run_py36_compat_check(  # noqa: SLF001
        TestNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Python 3.6 compatibility skipped: no Python files to check.']


def test_run_emits_failure_report_for_incompatible_python_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []
    bad_file = tmp_path / 'tools' / 'pep604.py'
    bad_file.parent.mkdir(parents=True, exist_ok=True)
    bad_file.write_text('', encoding='utf-8')
    issues = ['tools/pep604.py: PEP 604 union annotations (X | Y) require Python 3.10+ (line 3)']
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

    code = module._run_py36_compat_check(  # noqa: SLF001
        TestNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Python 3.6 compatibility',
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Python 3.6 compatibility',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_python_files_are_compatible(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    good_file = tmp_path / 'tools' / 'ok.py'
    good_file.parent.mkdir(parents=True, exist_ok=True)
    good_file.write_text('', encoding='utf-8')

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_iter_python_files', lambda *args, **kwargs: [good_file])  # noqa: SLF001
    monkeypatch.setattr(module, '_check_syntax_py36', lambda _path: None)  # noqa: SLF001

    code = module._run_py36_compat_check(  # noqa: SLF001
        TestNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Python 3.6 compatibility passed.']


def test_compute_py36_compat_fingerprint_tracks_full_scope_files(tmp_path: Path) -> None:
    target = tmp_path / 'tools' / 'ok.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('value = 1\n', encoding='utf-8')

    first = module.compute_py36_compat_fingerprint(tmp_path)
    second = module.compute_py36_compat_fingerprint(tmp_path)

    assert first
    assert first == second
    assert module.compute_py36_compat_fingerprint(tmp_path, changed_only=True) is None

    os.utime(target, (target.stat().st_atime + 10, target.stat().st_mtime + 10))

    assert module.compute_py36_compat_fingerprint(tmp_path) == first

    target.write_text('value = 2\n', encoding='utf-8')

    assert module.compute_py36_compat_fingerprint(tmp_path) != first


def test_run_skips_full_scope_py36_on_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    target = tmp_path / 'tools' / 'ok.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('value = 1\n', encoding='utf-8')
    fingerprint = module.compute_py36_compat_fingerprint(tmp_path)
    cache_path = tmp_path / module.DEFAULT_CACHE_PATH
    write_json_document(
        cache_path,
        {
            'version': module.CACHE_VERSION,
            'entries': {module.CACHE_KEY: {'fingerprint': fingerprint}},
        },
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        ensure_parent=True,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_check_syntax_py36',
        lambda _path: pytest.fail('cache hit should skip syntax scanning'),
    )  # noqa: SLF001
    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setenv(module.CACHE_PATH_ENV, str(cache_path))

    code = module._run_py36_compat_check(  # noqa: SLF001
        TestNamespace(paths=[], changed_only=False, base=None, head=None)
    )

    assert code == 0
    assert messages == ['Python 3.6 compatibility skipped: cache hit.']
