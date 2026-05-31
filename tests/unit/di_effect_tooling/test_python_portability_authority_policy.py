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
    assert policy_module.PYTHON_PORTABILITY_AUTHORITIES == ()
    assert policy_module.PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP == {}
    assert 'packages' in policy_module.PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
    assert 'tools' in policy_module.PYTHON_PORTABILITY_AUTHORITY_SCAN_ROOTS
    assert policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES == ()
    assert policy_module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS == ()
    assert policy_module.PYTHON_PORTABILITY_RUNTIME_FLOOR == '3.12'
    assert policy_module.PYTHON_PORTABILITY_RUNTIME_DEFAULT == '3.12'
    assert policy_module.PYTHON_PORTABILITY_RUNTIME_PORTABILITY_LANES == ('3.12', '3.13', '3.14')
    assert policy_module.PYTHON_PORTABILITY_RUNTIME_TOOL_TARGETS == ('ruff', 'mypy', 'ty')


def test_runtime_authority_loader_reads_defaults() -> None:
    runtime = policy_module.load_python_portability_runtime_policy()

    assert runtime.floor == '3.12'
    assert runtime.default == '3.12'
    assert runtime.portability_lanes == ('3.12', '3.13', '3.14')
    assert runtime.tool_targets == ('ruff', 'mypy', 'ty')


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
                    'canonical_module': 'di_effect_core.runtime.sample',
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
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_MODULES == ('runtime.sample',)
        assert module.PYTHON_PORTABILITY_AUTHORITY_CANONICAL_SOURCE_PATHS == (
            'packages/di-effect-core/src/di_effect_core/runtime/sample.py',
        )
        assert module.PYTHON_PORTABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP == {
            'demo-backport': ('di-effect-core', 'python_portability.sample')
        }
        assert module.PYTHON_PORTABILITY_RUNTIME_DEFAULT == '3.12'
        assert module.PYTHON_PORTABILITY_RUNTIME_PORTABILITY_LANES == ('3.12', '3.13', '3.14')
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


def test_policy_rejects_runtime_default_that_differs_from_floor() -> None:
    with pytest.raises(ValueError, match='runtime.default must match runtime.floor'):
        policy_module._parse_runtime_policy(  # noqa: SLF001
            {
                'floor': '3.12',
                'default': '3.13',
                'portability_lanes': ['3.12', '3.13', '3.14'],
                'tool_targets': ['ruff', 'mypy', 'ty'],
            }
        )


def test_policy_rejects_unsorted_runtime_portability_lanes() -> None:
    with pytest.raises(ValueError, match='runtime.portability_lanes must be sorted'):
        policy_module._parse_runtime_policy(  # noqa: SLF001
            {
                'floor': '3.12',
                'default': '3.12',
                'portability_lanes': ['3.12', '3.14', '3.13'],
                'tool_targets': ['ruff', 'mypy', 'ty'],
            }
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
            {'owner_paths': ['packages/di-effect-core/src/di_effect_core/runtime/cache.py']}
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
                    'canonical_module': 'di_effect_core.runtime.first',
                    'canonical_symbols': ['load'],
                    'raw_external_dependencies': ['demo-backport'],
                },
                {
                    'name': 'python_portability.second',
                    'authority_kind': 'python_portability',
                    'canonical_module': 'di_effect_core.runtime.second',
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
                    'canonical_module': 'di_effect_core.runtime.sample',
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
            'packages/di-effect-core/src/di_effect_core/runtime/sample.py',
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
