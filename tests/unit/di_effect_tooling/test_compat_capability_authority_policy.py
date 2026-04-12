"""Tests for compat capability authority policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

import di_effect_tooling.repo.compat_capability_authority_policy as policy_module
from di_effect_stdlib.config.loaders.files import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    by_name = {
        authority.name: authority for authority in policy_module.COMPAT_CAPABILITY_AUTHORITIES
    }

    assert 'compat.attrs' in by_name
    assert 'compat.metadata' in by_name
    assert by_name['core.asyncio.to_thread'].canonical_symbols == ('to_thread',)
    assert by_name['compat.attrs'].raw_external_dependencies == ('attrs',)
    assert by_name['compat.toml'].raw_external_dependencies == ('tomli',)
    assert by_name['compat.attrs'].import_policy.disallowed_runtime_modules == ('attrs',)
    assert by_name['compat.attrs'].import_policy.disallowed_stdlib == ('dataclasses',)
    assert by_name['compat.cache'].import_policy.disallowed_stdlib_module_symbols == (
        ('functools', 'cache'),
        ('functools', 'cached_property'),
    )
    assert by_name['compat.toml'].import_policy.script_toml_modules == (
        'toml',
        'tomli',
        'tomllib',
    )
    assert policy_module.COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST is True
    assert policy_module.COMPAT_CAPABILITY_AUTHORITY_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert policy_module.COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP['attrs'] == (
        'di-effect-compat',
        'compat.attrs',
    )
    assert 'packages' in policy_module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS
    assert 'tools' in policy_module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS
    assert (
        'packages/di-effect-core/src/di_effect_core/collections/pmap.py:pmap'
        in policy_module.COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS
    )
    assert (
        'packages/di-effect-core/src/di_effect_core/collections/pmap.py:to_pmap'
        in policy_module.COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS
    )
    assert by_name['compat.map_backend'].allowed_wrapper_exceptions[0].owner == (
        'architecture-committee'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_capability_authority.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=365)).isoformat()
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': ['alpha/generated.py'],
            },
            'governance': {'review_window_days': 30},
            'rules': {'fail_on_stale_allowlist': False},
            'authority': [
                {
                    'name': 'compat.sample',
                    'authority_kind': 'compat',
                    'canonical_module': 'di_effect_compat.sample',
                    'canonical_symbols': ['load'],
                    'owner_paths': ['packages/di-effect-sample/src/di_effect_sample.py'],
                    'raw_external_dependencies': ['demo-backport'],
                    'import_policy': {
                        'disallowed_runtime_modules': ['attrs'],
                        'disallowed_stdlib': ['dataclasses'],
                    },
                    'allowed_wrapper_functions': [
                        {
                            'wrapper': 'scripts/demo.py:load',
                            'owner': 'architecture-committee',
                            'reason': 'Legacy shared helper during migration.',
                            'expires_on': expires_on,
                        }
                    ],
                }
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.COMPAT_CAPABILITY_AUTHORITY_SCAN_ROOTS == ('alpha',)
        assert module.COMPAT_CAPABILITY_AUTHORITY_EXCLUDE_PATHS == ('alpha/generated.py',)
        assert module.COMPAT_CAPABILITY_AUTHORITY_FAIL_ON_STALE_ALLOWLIST is False
        assert module.COMPAT_CAPABILITY_AUTHORITY_EXTERNAL_DEPENDENCY_OWNERSHIP == {
            'demo-backport': ('di-effect-sample', 'compat.sample')
        }
        assert module.COMPAT_CAPABILITY_AUTHORITY_ALLOWED_WRAPPER_FUNCTIONS == (
            'scripts/demo.py:load',
        )
        assert len(module.COMPAT_CAPABILITY_AUTHORITIES) == 1
        authority = module.COMPAT_CAPABILITY_AUTHORITIES[0]
        assert authority.name == 'compat.sample'
        assert authority.canonical_symbols == ('load',)
        assert authority.raw_external_dependencies == ('demo-backport',)
        assert authority.import_policy.disallowed_runtime_modules == ('attrs',)
        assert authority.import_policy.disallowed_stdlib == ('dataclasses',)
        assert (
            authority.allowed_wrapper_exceptions[0].reason
            == 'Legacy shared helper during migration.'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_wrapper_exception_inside_review_window(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_capability_authority.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=10)).isoformat()
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': [],
            },
            'governance': {'review_window_days': 30},
            'rules': {'fail_on_stale_allowlist': False},
            'authority': [
                {
                    'name': 'compat.sample',
                    'authority_kind': 'compat',
                    'canonical_module': 'di_effect_compat.sample',
                    'canonical_symbols': ['load'],
                    'owner_paths': ['packages/di-effect-sample/src/di_effect_sample.py'],
                    'raw_external_dependencies': [],
                    'allowed_wrapper_functions': [
                        {
                            'wrapper': 'scripts/demo.py:load',
                            'owner': 'architecture-committee',
                            'reason': 'Legacy shared helper during migration.',
                            'expires_on': expires_on,
                        }
                    ],
                }
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='review window'):
            importlib.reload(policy_module)
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(policy_module)


def test_policy_rejects_duplicate_raw_external_dependency(monkeypatch, tmp_path):
    policy_path = tmp_path / 'compat_capability_authority.toml'
    write_toml_mapping(
        policy_path,
        {
            'scan': {
                'roots': ['alpha'],
                'suffixes': ['.py'],
                'exclude_paths': [],
            },
            'governance': {'review_window_days': 30},
            'rules': {'fail_on_stale_allowlist': False},
            'authority': [
                {
                    'name': 'compat.first',
                    'authority_kind': 'compat',
                    'canonical_module': 'di_effect_compat.first',
                    'canonical_symbols': ['load'],
                    'owner_paths': ['packages/di-effect-compat/src/di_effect_compat/first.py'],
                    'raw_external_dependencies': ['demo-backport'],
                    'allowed_wrapper_functions': [],
                },
                {
                    'name': 'compat.second',
                    'authority_kind': 'compat',
                    'canonical_module': 'di_effect_compat.second',
                    'canonical_symbols': ['dump'],
                    'owner_paths': ['packages/di-effect-compat/src/di_effect_compat/second.py'],
                    'raw_external_dependencies': ['demo-backport'],
                    'allowed_wrapper_functions': [],
                },
            ],
        },
    )
    monkeypatch.setenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='duplicate raw external dependency'):
            importlib.reload(policy_module)
    finally:
        monkeypatch.delenv('DI_EFFECT_COMPAT_CAPABILITY_AUTHORITY_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
