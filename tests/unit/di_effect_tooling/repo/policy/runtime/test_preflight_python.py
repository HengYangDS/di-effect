"""Tests for Python policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.docstr_coverage as run_docstr_coverage
import di_effect_tooling.python.cli.mypy.cache as mypy_cache
import di_effect_tooling.python.cli.mypy.control as run_mypy
import di_effect_tooling.python.cli.pydoclint as run_pydoclint
import di_effect_tooling.repo.policy.runtime.preflight.python as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.workflow.caching.scoped_batch_cache import compute_target_cache_key
from tests._policy_preflight_cache_fixtures import write_preflight_cache_hit

# ============================================================================
# Private Helpers
# ============================================================================


def _write_python_target(root: Path, target: str, *, text: str = 'VALUE = 1\n') -> None:
    path = root / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def _write_pydoclint_config(root: Path) -> None:
    write_toml_mapping(
        root / 'pyproject.toml',
        {'tool': {'pydoclint': {'style': 'google', 'skip-checking-short-docstrings': True}}},
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_command_targets_treats_missing_targets_file_as_cache_miss(
    tmp_path: Path,
) -> None:
    targets = module._resolve_command_targets(
        tmp_path,
        ['--targets-file', 'var/cache/policy/scoped_targets/pydoclint.txt'],
    )

    assert targets == []


def test_resolve_command_targets_uses_default_targets_without_explicit_paths(
    tmp_path: Path,
) -> None:
    targets = module._resolve_command_targets(  # noqa: SLF001
        tmp_path,
        ['--no-daemon'],
        default_targets=['packages/demo/src/demo/__init__.py'],
        flag_options=module._MYPY_FLAG_OPTIONS,  # noqa: SLF001
        value_options=module._COMMON_VALUE_OPTIONS,  # noqa: SLF001
    )

    assert targets == ['packages/demo/src/demo/__init__.py']


def test_resolve_command_targets_keeps_targets_file_explicit_scope(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'packages/demo/src/demo/__init__.py'
    target.parent.mkdir(parents=True)
    target.write_text('', encoding='utf-8')
    targets_file = tmp_path / 'targets.txt'
    targets_file.write_text('packages/demo/src/demo/__init__.py\n', encoding='utf-8')

    targets = module._resolve_command_targets(  # noqa: SLF001
        tmp_path,
        ['--targets-file', 'targets.txt'],
        default_targets=['packages/other/src/other/__init__.py'],
        value_options=module._COMMON_VALUE_OPTIONS,  # noqa: SLF001
    )

    assert targets == ['packages/demo/src/demo/__init__.py']


def test_docstring_coverage_preflight_uses_config_paths(tmp_path: Path) -> None:
    config_file = tmp_path / '.config/lint/python/docstr-coverage.yaml'
    config_file.parent.mkdir(parents=True)
    package_file = tmp_path / 'packages/demo/src/demo/module.py'
    package_file.parent.mkdir(parents=True)
    package_file.write_text('def public():\n    return None\n', encoding='utf-8')
    config_file.write_text('paths:\n- packages\nexclude: tests\n', encoding='utf-8')
    output_file = tmp_path / run_docstr_coverage.DEFAULT_OUTPUT
    output_file.parent.mkdir(parents=True)
    output_file.write_text('cached\n', encoding='utf-8')
    cache_key = run_docstr_coverage._cache_key(  # noqa: SLF001
        config_file,
        [Path('packages')],
    )
    fingerprint = run_docstr_coverage._compute_fingerprint(  # noqa: SLF001
        config_file,
        [Path('packages')],
        tmp_path,
    )
    write_preflight_cache_hit(
        tmp_path / run_docstr_coverage.DEFAULT_CACHE_PATH,
        version=run_docstr_coverage.CACHE_VERSION,
        key=cache_key,
        fingerprint=fingerprint,
    )

    assert module.docstring_coverage_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.python.cli.docstr_coverage',
                '--docstr-config',
                str(config_file),
            ],
        },
        {run_docstr_coverage.CACHE_ENV: '1'},
    )


def test_pydoclint_preflight_expands_default_directory_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = 'packages/demo/src/di_effect_demo/api.py'
    _write_python_target(tmp_path, target)
    _write_pydoclint_config(tmp_path)
    monkeypatch.setattr(
        run_pydoclint,
        '_resolve_default_targets',
        lambda _root: ['packages/demo/src'],
    )
    fingerprint = run_pydoclint._compute_fingerprint(tmp_path, [target])  # noqa: SLF001
    write_preflight_cache_hit(
        tmp_path / run_pydoclint.DEFAULT_CACHE_PATH,
        version=run_pydoclint.CACHE_VERSION,
        key=compute_target_cache_key([target]),
        fingerprint=fingerprint,
    )

    assert module.pydoclint_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'quality', 'pydoclint']},
        {run_pydoclint.CACHE_ENV: '1'},
    )


def test_pydoclint_preflight_missing_targets_file_is_cache_miss(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    target = 'packages/demo/src/di_effect_demo/api.py'
    _write_python_target(tmp_path, target)
    _write_pydoclint_config(tmp_path)
    monkeypatch.setattr(
        run_pydoclint,
        '_resolve_default_targets',
        lambda _root: ['packages/demo/src'],
    )
    fingerprint = run_pydoclint._compute_fingerprint(tmp_path, [target])  # noqa: SLF001
    write_preflight_cache_hit(
        tmp_path / run_pydoclint.DEFAULT_CACHE_PATH,
        version=run_pydoclint.CACHE_VERSION,
        key=compute_target_cache_key([target]),
        fingerprint=fingerprint,
    )

    assert not module.pydoclint_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'pydoclint',
                '--targets-file',
                'missing.txt',
            ]
        },
        {run_pydoclint.CACHE_ENV: '1'},
    )


def test_mypy_preflight_uses_full_config_cache_without_explicit_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [])
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_can_cache_context', lambda _python_exe: True)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    write_preflight_cache_hit(
        tmp_path / run_mypy.DEFAULT_CACHE_PATH,
        version=run_mypy.CACHE_VERSION,
        key=mypy_cache.full_config_cache_key(),
        fingerprint='abc',
    )

    assert module.mypy_preflight_cache_hit(
        tmp_path,
        {'command': ['di-effect', 'repo', 'check', 'quality', 'mypy', '--no-daemon']},
        {run_mypy.CACHE_ENV: '1'},
    )


def test_mypy_preflight_missing_targets_file_does_not_use_full_config_cache(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    current_python = tmp_path / 'python.exe'
    current_python.write_text('', encoding='utf-8')
    monkeypatch.setattr(run_mypy, '_resolve_default_targets', lambda _root: [])
    monkeypatch.setattr(run_mypy, '_load_target', lambda _root: '3.12')
    monkeypatch.setattr(run_mypy, '_select_python_exe', lambda: current_python)
    monkeypatch.setattr(run_mypy, '_can_cache_context', lambda _python_exe: True)
    monkeypatch.setattr(run_mypy, 'apply_pythonpath', dict)
    monkeypatch.setattr(run_mypy, '_add_warning_filter', lambda _env, _filter_spec: None)
    monkeypatch.setattr(run_mypy, '_ensure_mypy_path', lambda _env: None)
    monkeypatch.setattr(run_mypy, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    write_preflight_cache_hit(
        tmp_path / run_mypy.DEFAULT_CACHE_PATH,
        version=run_mypy.CACHE_VERSION,
        key=mypy_cache.full_config_cache_key(),
        fingerprint='abc',
    )

    assert not module.mypy_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'di-effect',
                'repo',
                'check',
                'quality',
                'mypy',
                '--targets-file',
                'missing.txt',
            ]
        },
        {run_mypy.CACHE_ENV: '1'},
    )
