"""Tests for python portability authority policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.python_portability.capability_authority_policy as policy_module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    by_name = {
        authority.name: authority for authority in policy_module.PYTHON_PORTABILITY_AUTHORITIES
    }

    assert 'python_portability.attrs' in by_name
    assert 'python_portability.datetime' in by_name
    assert 'python_portability.metadata' in by_name
    assert 'python_portability.pathlib' in by_name
    assert 'python_portability.shlex' in by_name
    assert 'python_portability.strings' in by_name
    assert by_name['python_portability.attrs'].raw_external_dependencies == ('attrs',)
    assert by_name['python_portability.toml'].raw_external_dependencies == ('tomli',)
    assert by_name['python_portability.datetime'].canonical_symbols == (
        'date_fromisoformat',
        'datetime_fromisoformat',
        'parse_isoformat',
    )
    assert by_name['python_portability.pathlib'].canonical_symbols == (
        'is_relative_to',
        'relative_to_or_none',
        'unlink_missing_ok',
    )
    assert by_name['python_portability.strings'].canonical_symbols == ('removesuffix',)
    assert by_name['python_portability.shlex'].canonical_symbols == ('shell_join',)
    assert by_name['python_portability.shlex'].import_policy.disallowed_stdlib_module_symbols == (
        ('shlex', 'join'),
    )
    assert by_name['python_portability.attrs'].import_policy.disallowed_runtime_modules == (
        'attrs',
    )
    assert by_name['python_portability.attrs'].import_policy.disallowed_stdlib == ('dataclasses',)
    assert by_name['python_portability.cache'].import_policy.disallowed_stdlib_module_symbols == (
        ('functools', 'cache'),
        ('functools', 'cached_property'),
    )
    assert by_name['python_portability.toml'].import_policy.script_toml_modules == (
        'toml',
        'tomli',
        'tomllib',
    )
    assert policy_module.PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP['attrs'] == (
        'di-effect-foundation',
        'python_portability.attrs',
    )
    assert 'packages' in policy_module.PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
    assert 'tools' in policy_module.PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
    assert 'runtime.attrs' in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES
    assert 'stdlib.datetime' in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES
    assert 'stdlib.pathlib' in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES
    assert 'stdlib.shlex' in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES
    assert 'stdlib.strings' in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES
    assert (
        'packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py'
        in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS
    )
    assert (
        'packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py'
        in policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS
    )


def test_policy_can_load_external_toml_without_exception_channels(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'python_portability_authority.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': ['alpha/generated.py'],
            },
            'authority': [
                {
                    'name': 'python_portability.sample',
                    'authority_kind': 'python_portability',
                    'canonical_module': 'di_effect_foundation.sample',
                    'canonical_symbols': ['load'],
                    'raw_external_dependencies': ['demo-backport'],
                    'import_policy': {
                        'disallowed_runtime_modules': ['attrs'],
                        'disallowed_stdlib': ['dataclasses'],
                    },
                }
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS == ('alpha',)
        assert module.PYTHON_PORTABILITY_AUTHORITY_EXCLUDE_PATHS == ('alpha/generated.py',)
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES == ('sample',)
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS == (
            'packages/di-effect-foundation/src/di_effect_foundation/sample.py',
        )
        assert module.PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP == {
            'demo-backport': ('di-effect-foundation', 'python_portability.sample')
        }
        assert len(module.PYTHON_PORTABILITY_AUTHORITIES) == 1
        authority = module.PYTHON_PORTABILITY_AUTHORITIES[0]
        assert authority.name == 'python_portability.sample'
        assert authority.canonical_symbols == ('load',)
        assert authority.raw_external_dependencies == ('demo-backport',)
        assert authority.import_policy.disallowed_runtime_modules == ('attrs',)
        assert authority.import_policy.disallowed_stdlib == ('dataclasses',)
    finally:
        monkeypatch.delenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_obsolete_governance_section(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    del monkeypatch, tmp_path
    with pytest.raises(ValueError, match='governance.review_window_days is obsolete'):
        policy_module._reject_obsolete_payload_fields(  # noqa: SLF001
            {'governance': {'review_window_days': 30}}
        )


def test_policy_rejects_obsolete_authority_wrapper_field(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    del monkeypatch, tmp_path
    with pytest.raises(
        ValueError,
        match='authority.allowed_wrapper_functions is obsolete',
    ):
        policy_module._reject_obsolete_authority_fields(  # noqa: SLF001
            {'allowed_wrapper_functions': []}
        )


def test_policy_rejects_obsolete_owner_paths_field(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    del monkeypatch, tmp_path
    with pytest.raises(
        ValueError,
        match='authority.owner_paths is obsolete',
    ):
        policy_module._reject_obsolete_authority_fields(  # noqa: SLF001
            {
                'owner_paths': [
                    'packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py'
                ]
            }
        )


def test_policy_rejects_obsolete_module_exception_field(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    del monkeypatch, tmp_path
    with pytest.raises(ValueError, match='allowed_module_exceptions is obsolete'):
        policy_module._reject_obsolete_payload_fields(  # noqa: SLF001
            {'allowed_module_exceptions': []}
        )


def test_policy_rejects_duplicate_raw_external_dependency(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'python_portability_authority.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': [],
            },
            'authority': [
                {
                    'name': 'python_portability.first',
                    'authority_kind': 'python_portability',
                    'canonical_module': 'di_effect_foundation.first',
                    'canonical_symbols': ['load'],
                    'raw_external_dependencies': ['demo-backport'],
                },
                {
                    'name': 'python_portability.second',
                    'authority_kind': 'python_portability',
                    'canonical_module': 'di_effect_foundation.second',
                    'canonical_symbols': ['dump'],
                    'raw_external_dependencies': ['demo-backport'],
                },
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='duplicate raw external dependency'):
            module = importlib.reload(policy_module)
            module.PYTHON_PORTABILITY_AUTHORITIES
    finally:
        monkeypatch.delenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(policy_module)


def test_policy_accepts_dotted_python_portability_module_paths_without_exceptions(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'python_portability_authority.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': [],
            },
            'authority': [
                {
                    'name': 'python_portability.sample',
                    'authority_kind': 'python_portability',
                    'canonical_module': 'di_effect_foundation.runtime.sample',
                    'canonical_symbols': ['load'],
                    'raw_external_dependencies': [],
                }
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES == ('runtime.sample',)
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS == (
            'packages/di-effect-foundation/src/di_effect_foundation/runtime/sample.py',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_local_shim_authority_kind(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'python_portability_authority.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': [],
            },
            'authority': [
                {
                    'name': 'python_portability.sample',
                    'authority_kind': 'local_shim',
                    'canonical_module': 'di_effect_core.concurrency.asyncio',
                    'canonical_symbols': ['run_sync_callable'],
                    'raw_external_dependencies': [],
                }
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(
            ValueError,
            match='authority.authority_kind must be one of: python_portability, stdlib_same_name',
        ):
            module = importlib.reload(policy_module)
            module.PYTHON_PORTABILITY_AUTHORITIES
    finally:
        monkeypatch.delenv('DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
