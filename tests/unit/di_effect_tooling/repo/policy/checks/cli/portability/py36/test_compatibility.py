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
from tests._policy_check_cli_reporting_support import capture_lines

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


def test_check_syntax_py36_flags_bare_re_match_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        're_match.py',
        'import re\n\n\ndef f(match: re.Match) -> str:\n    return match.group(0)\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Match is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_nested_re_match_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        're_match_optional.py',
        (
            'import re\n'
            'from typing import Optional\n'
            '\n'
            'def f(match: Optional[re.Match]) -> object:\n'
            '    return match\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Match is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_bare_re_pattern_annotations_without_brackets(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        're_pattern_bare.py',
        'import re\n\n\ndef f() -> re.Pattern:\n    return re.compile("x")\n',
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 're.Pattern is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_repo_protocol_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'map_backend_annotation.py',
        (
            'from di_effect_compat.runtime.map_backend import MapBackend\n'
            '\n'
            'def f(value: MapBackend[str, object]) -> None:\n'
            '    return None\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'di_effect_compat.runtime.map_backend.MapBackend[...] is unavailable' in issue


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


def test_check_syntax_py36_flags_local_protocol_runtime_subscripts(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'protocol_runtime_subscript.py',
        (
            'from typing import TypeVar\n'
            'from typing_extensions import Protocol\n'
            '\n'
            'T = TypeVar("T")\n'
            '\n'
            'class Box(Protocol[T]):\n'
            '    pass\n'
            '\n'
            'def f() -> Box[T]:\n'
            '    raise RuntimeError("demo")\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert (
        'local Protocol annotation Box[...] is unavailable on Python 3.6 runtime annotations'
        in issue
    )


def test_check_syntax_py36_flags_quoted_local_protocol_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'protocol_quoted_annotation.py',
        (
            'from typing import TypeVar\n'
            'from typing_extensions import Protocol\n'
            '\n'
            'T = TypeVar("T")\n'
            '\n'
            'class Box(Protocol[T]):\n'
            '    pass\n'
            '\n'
            'def f() -> "Box[T]":\n'
            '    raise RuntimeError("demo")\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert (
        'local Protocol annotation Box[...] is unavailable on Python 3.6 runtime annotations'
        in issue
    )


def test_check_syntax_py36_flags_collections_abc_runtime_generics(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'collections_abc_annotation.py',
        (
            'from collections.abc import Iterable\n'
            'from typing import Optional\n'
            '\n'
            'def f(value: Optional[Iterable[str]]) -> None:\n'
            '    return None\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'collections.abc.Iterable[...] is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_collections_abc_runtime_type_aliases(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'collections_abc_alias.py',
        ('from collections.abc import Mapping\n\n_Metadata = Mapping[str, object]\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'collections.abc.Mapping[...] is unavailable on Python 3.6 runtime expressions' in issue


def test_check_syntax_py36_flags_collections_abc_cast_runtime_generics(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'collections_abc_cast.py',
        (
            'from collections.abc import Mapping\n'
            'from typing import cast\n'
            '\n'
            'def f(value: object) -> object:\n'
            '    return cast(Mapping[str, object], value)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'collections.abc.Mapping[...] is unavailable on Python 3.6 runtime expressions' in issue


def test_check_syntax_py36_flags_contextvars_contextvar_annotations(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'contextvar_annotation.py',
        (
            'import contextvars\n'
            'from typing import Optional\n'
            '\n'
            'value: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(\n'
            '    "value", default=None\n'
            ')\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'contextvars.ContextVar[...] is unavailable on Python 3.6 runtime annotations' in issue


def test_check_syntax_py36_flags_disallowed_runtime_method_calls(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'path_is_relative_to.py',
        (
            'from pathlib import Path\n'
            '\n'
            'def f(path: Path, root: Path) -> bool:\n'
            '    return path.is_relative_to(root)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'Path.is_relative_to() requires Python 3.9+' in issue


def test_check_syntax_py36_flags_str_removeprefix_runtime_calls(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'str_removeprefix.py',
        ('def f(value: str) -> str:\n    return value.removeprefix("task/")\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'str.removeprefix() requires Python 3.9+' in issue


def test_check_syntax_py36_flags_disallowed_runtime_method_keyword_calls(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'path_unlink_missing_ok.py',
        (
            'from pathlib import Path\n'
            '\n'
            'def f(path: Path) -> None:\n'
            '    path.unlink(missing_ok=True)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'Path.unlink(missing_ok=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_disallowed_runtime_function_keyword_calls(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'subprocess_run_capture_output.py',
        (
            'import subprocess\n'
            '\n'
            'def f() -> object:\n'
            '    return subprocess.run(["true"], capture_output=True)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'subprocess.run(capture_output=...) is unavailable on Python 3.6' in issue


def test_check_syntax_py36_flags_disallowed_runtime_function_calls(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'shlex_join.py',
        ('import shlex\n\ndef f(parts: object) -> str:\n    return shlex.join(parts)\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'shlex.join() requires Python 3.8+' in issue


def test_check_syntax_py36_flags_asyncio_get_running_loop(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'asyncio_get_running_loop.py',
        ('import asyncio\n\ndef f() -> object:\n    return asyncio.get_running_loop()\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'asyncio.get_running_loop() requires Python 3.7+' in issue


def test_check_syntax_py36_flags_asyncio_run(tmp_path: Path) -> None:
    path = _write(
        tmp_path,
        'asyncio_run.py',
        ('import asyncio\n\ndef f(coro: object) -> object:\n    return asyncio.run(coro)\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'asyncio.run() requires Python 3.7+' in issue


def test_check_syntax_py36_allows_configured_runtime_function_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = _write(
        tmp_path,
        'asyncio_loop_helper.py',
        (
            'import asyncio\n'
            '\n'
            'def get_event_loop_safe() -> object:\n'
            '    return asyncio.get_running_loop()\n'
        ),
    )
    monkeypatch.setattr(
        module,
        '_ALLOWED_FUNCTION_CALL_PATHS',
        {'asyncio.get_running_loop': {path.as_posix()}},
    )

    assert module._check_syntax_py36(path) is None  # noqa: SLF001


def test_check_syntax_py36_flags_module_annotation_for_global_names(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'annotated_global.py',
        (
            'VALUE: object = object()\n'
            '\n'
            'def configure(value: object) -> None:\n'
            '    global VALUE\n'
            '    VALUE = value\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert "module variable annotation for global name 'VALUE'" in issue


def test_check_syntax_py36_flags_result_outcome_runtime_cast_generics(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'result_outcome_cast.py',
        (
            'from typing import cast\n'
            'from di_effect_core.result.outcomes import Success\n'
            '\n'
            'def f(value: object) -> object:\n'
            '    return cast(Success[Exception, object], value)\n'
        ),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'di_effect_core.result.outcomes.Success[...] is unavailable' in issue


def test_check_syntax_py36_flags_typing_backport_symbols_from_stdlib_typing(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'typing_typed_dict.py',
        ('from typing import TypedDict\n\nclass Row(TypedDict):\n    value: str\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'typing.TypedDict must be imported from typing_extensions' in issue


def test_check_syntax_py36_flags_typing_backport_symbols_via_module_attribute(
    tmp_path: Path,
) -> None:
    path = _write(
        tmp_path,
        'typing_typed_dict_attribute.py',
        ('import typing as t\n\nclass Row(t.TypedDict):\n    value: str\n'),
    )
    issue = module._check_syntax_py36(path)  # noqa: SLF001
    assert issue is not None
    assert 'typing.TypedDict must be imported from typing_extensions' in issue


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
