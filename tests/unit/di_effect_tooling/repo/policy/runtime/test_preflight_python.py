"""Tests for Python policy preflight probes."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.python.cli.docstr_coverage as run_docstr_coverage
import di_effect_tooling.repo.policy.runtime.preflight.python as module
import di_effect_tooling.repo.python_portability.py36_cache as py36_cache
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import preflight_cache_env
from tests.unit.di_effect_tooling.repo.policy.runtime.preflight_cache import (
    write_preflight_cache_hit,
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


def test_py36_compat_preflight_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / 'py36_compat.json'
    write_preflight_cache_hit(
        cache_path,
        version=py36_cache.CACHE_VERSION,
        key=py36_cache.CACHE_KEY,
    )
    monkeypatch.setattr(
        py36_cache,
        'compute_py36_compat_fingerprint',
        lambda _root: 'fresh',
    )

    assert module.py36_compat_preflight_cache_hit(
        tmp_path,
        {
            'command': [
                'python',
                '-m',
                'di_effect_tooling.repo.policy.checks.cli.portability.py36',
            ],
        },
        preflight_cache_env(
            cache_path,
            enabled_env=py36_cache.CACHE_ENV,
            path_env=py36_cache.CACHE_PATH_ENV,
        ),
    )
